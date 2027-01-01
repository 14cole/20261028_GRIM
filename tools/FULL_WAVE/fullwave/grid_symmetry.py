"""Signed Cartesian isometries of the discretized volume equation."""
from itertools import permutations,product

import numpy as np

from .topology import check


def subgroup(group):
    """Keep a subgroup of the individually accepted signed permutations.

    Approximate equality is not transitive. Reusing a ray transformed by
    R as one transformed by S actually needs the operation S.T @ R.
    Enforce closure before selecting canonical directions. A finite set
    of these invertible matrices closed under multiplication also
    contains all its inverses.
    """
    if len(group) in (1,48):
        return group
    # A permutation of a vector with three different positive
    # components, with arbitrary signs, uniquely identifies the action.
    action = group.astype(np.int32)
    images = action @ np.array([1,2,3])
    lookup = {tuple(x):i for i,x in enumerate(images)}
    table = np.array([[lookup.get(tuple(v),-1) for v in rays]
                      for rays in (action @ images.T).transpose(0,2,1)])
    if np.min(table)>=0:
        return group
    # Greedily extend the generated subgroup in detection order. The
    # first member is always identity. A failed extension leaves all
    # previously checked products intact.
    selected = np.zeros(len(group),bool)
    selected[0] = True
    for i in range(1,len(group)):
        if selected[i]:
            continue
        trial = selected.copy()
        trial[i] = True
        while True:
            products = table[np.ix_(trial,trial)]
            if np.min(products)<0:
                break
            if trial[products].all():
                selected = trial
                break
            trial[products] = True
    return group[selected]


def detect(shape,index,chi,cancel,*,mean_update=None):
    """Compare the occupancy and *both* local constitutive tensors at every cell.

    A polar vector transforms with R, an axial vector with det(R) R.
    The two determinant signs cancel in the magnetic constitutive law.
    The curl changes parity once in the coupling of each pair.
    """
    shape = np.array(shape)
    label = np.full(tuple(shape),-1,np.int64)
    label[tuple(index.T)] = np.arange(len(index))
    # Scale locally so a strong dielectric cannot hide asymmetry
    # in a weakly magnetic inclusion, even in a single partial cell.
    scale = np.maximum(np.max(np.abs(chi),axis=(2,3)),1.e-300)
    group = []
    worst = 0.
    for order in permutations(range(3)):
        if not np.array_equal(shape,shape[list(order)]):
            continue
        for sign in product((1,-1),repeat=3):
            check(cancel)
            rot = np.eye(3)[list(order)]*np.array(sign)[:,None]
            if np.array_equal(rot,np.eye(3)):
                group.append(rot)
                continue
            # A single outlier is enough to disallow this operation. In
            # particular, using the occupancy alone misses a graded law.
            error = 0.
            if mean_update is not None:
                # The exact boundary can be less symmetric than its
                # rasterization. The uniform-field term is 11^T ⊗ M.
                # Bound the induced operator change by its Frobenius
                # norm before testing the two local material tensors.
                change = rot@mean_update@rot.T-mean_update
                error = float(len(index)*np.linalg.norm(change))
                if not error<=2.e-13:
                    continue
            for start in range(0,len(index),8192):
                check(cancel)
                part = slice(start,start+8192)
                q = index[part,order]
                dest = label[tuple(np.where(np.array(sign)>0,q,shape-1-q).T)]
                if np.min(dest)<0:
                    break
                mapped = rot@chi[part]@rot.T
                diff = np.max(np.abs(chi[dest]-mapped),axis=(2,3))
                delta = float(np.max(diff/np.maximum(scale[part],scale[dest])))
                if not delta<=2.e-13:
                    break
                error = max(error,delta)
            else:
                group.append(rot)
                worst = max(worst,error)
    return subgroup(np.stack(group)),worst


def representatives(group,r,pol,cancel):
    """Identify an actual requested direction for each orbit, preserving order."""
    # Take the lexicographic maximum of each orbit after rounding. Keep
    # the transform itself for the tangent frame at a pole or a fixed axis.
    key = np.round(r,13)
    basis = pol.copy()
    for rot in group[1:]:
        check(cancel)
        x = np.round(r@rot.T,13)
        better = x[:,2]>key[:,2]
        for axis in (1,0):
            better = (x[:,axis]>key[:,axis])|((x[:,axis]==key[:,axis])&better)
        key[better] = x[better]
        basis[better] = pol[better]@rot.T
    _,take,inv = np.unique(key,axis=0,return_index=True,return_inverse=True)
    order = np.argsort(take)
    rank = np.empty_like(order)
    rank[order] = np.arange(len(order))
    take,inv = take[order],rank[inv.ravel()]
    turn = basis@basis[take[inv]].transpose(0,2,1)
    return take,inv,turn


def fields(group,center,k,r,pol,evaluate,tolerance,log,cancel):
    """Reconstruct a monostatic Jones matrix and test independent partners."""
    take,inv,turn = representatives(group,r,pol,cancel)
    reference = take[inv]
    distinct = np.flatnonzero(reference!=np.arange(len(r)))
    if not len(distinct):
        log.append(dict(looks=len(r),orbits=len(r),held=0,solved=len(r),fallback=False))
        return evaluate(r,pol)
    # Compare the most separated rays and a second pair selected for
    # mixing the two polarizations. Leave the first excitation in place
    # for the energy-balance audit.
    held = np.empty(0,int)
    if len(distinct)>=4:
        separation = np.linalg.norm(r[distinct]-r[reference[distinct]],axis=1)
        mixing = abs(turn[distinct,0,1])
        held = np.unique(distinct[[np.argmax(separation),np.argmax(mixing)]])
    subset = np.r_[take,held]
    f,steps,res = evaluate(r[subset],pol[subset])
    check(cancel)
    z = f[:len(take),[[0,2],[3,1]]]
    phase = np.exp(2j*k*((r-r[reference])@center))
    out = (turn@z[inv]@turn.transpose(0,2,1))*phase[:,None,None]
    out = out[:,[0,1,0,1],[0,1,1,0]]
    out[take] = f[:len(take)]
    stats = dict(looks=len(r),orbits=len(take),solved=len(subset),held=len(held),fallback=False)
    log.append(stats)
    if len(held):
        ref = f[len(take):]
        delta = abs(out[held]-ref)
        peak = max(float(abs(f).max()),1.e-100)
        relative = float(np.max(delta/np.maximum(abs(ref),1.e-4*peak)))
        full = float(delta.max()/peak)
        stats.update(relative_floor=relative,relative_peak=full)
        out[held] = ref
        if not (relative<.001 and full<10*tolerance):
            check(cancel)
            # Every representative and witness is an original ray. Keep
            # these exact samples and solve all remaining ones directly.
            todo = np.setdiff1d(distinct,held)
            x,it,err = evaluate(r[todo],pol[todo])
            out[todo] = x
            stats.update(solved=len(r),fallback=True)
            return out,max(it,steps),max(err,res)
    return out,steps,res
