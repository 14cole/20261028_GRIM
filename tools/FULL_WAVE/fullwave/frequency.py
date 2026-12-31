"""Opt-in, checked interpolation of short surface-integral frequency bands.

Only interpolate between actual requested frequencies. Keep every directly
evaluated sample. A resonance narrower than the sampling gaps could still
be missed. Direct evaluation remains the default.
"""
from __future__ import annotations
import numpy as np
from .materials import C0
from .topology import norm,check


def weights(x,y):
    """Small barycentric matrix, with no extrapolation."""
    diff = x[:,None]-x
    np.fill_diagonal(diff,1.)
    b = 1./np.prod(diff,axis=1)
    diff = y[:,None]-x
    j,k = np.nonzero(diff==0.)
    diff[j,k] = 1.
    a = b/diff
    if len(j):
        a[j] = 0.
        a[j,k] = 1.
    return a/a.sum(1)[:,None]


def nodes(f):
    """Nearest Chebyshev extrema, and a separate validation set."""
    if len(f)<28:
        return None
    x = 2*(f-f[0])/(f[-1]-f[0])-1.
    train = np.unique(np.argmin(abs(x[None,:]+np.cos(np.arange(11)*np.pi/10)[:,None]),axis=1))
    if len(train)!=11:
        return None
    hold = np.array([(i+j)//2 for i,j in zip(train,train[1:]) if i+1<j])
    if len(hold)<7:
        return None
    new = np.setdiff1d(np.arange(len(f)),np.r_[train,hold])
    lower = np.delete(np.arange(len(train)),[2,8])
    with np.errstate(divide='ignore',invalid='ignore',over='ignore',under='ignore'):
        high = weights(x[train],x[np.r_[hold,new]])
        low = weights(x[train[lower]],x[new])
    if any(not np.isfinite(a).all() or abs(a).sum(1).max()>10. for a in [high,low]):
        return None
    return train,hold,new,lower,high,low


def checked(data,band,f,dist,layout,tolerance,cancel):
    """Evaluate all held-out fields and second-degree-choice discrepancies."""
    train,hold,new,lower,high,low = layout
    samples = np.r_[hold,new]
    k = (2.e9*np.pi/C0)*f[band]
    field = data.reshape(len(dist),len(f),4)
    scale = max(max(float(np.max(abs(field[:,j]))) for j in band[np.r_[train,hold]]),1.e-100)
    # Do not allocate a second sweep for speculative answers. If a test
    # fails the caller directly overwrites every unvalidated slot.
    error = change = 0.
    step = max(1,131072//len(band))
    for start in range(0,len(dist),step):
        check(cancel)
        sl = slice(start,start+step)
        path = dist[sl]
        fit = field[sl][:,band[train]].transpose(1,0,2)
        fit *= np.exp(-1j*k[train,None]*path)[:,:,None]
        pred = (high@fit.reshape(len(train),-1)).reshape(len(samples),len(path),4)
        previous = (low@fit[lower].reshape(len(lower),-1)).reshape(len(new),len(path),4)
        if not np.isfinite(pred).all() or not np.isfinite(previous).all():
            return None
        truth = field[sl][:,band[hold]].transpose(1,0,2)
        truth *= np.exp(-1j*k[hold,None]*path)[:,:,None]
        future = pred[len(hold):]
        error = max(error,float(np.max(abs(pred[:len(hold)]-truth)/np.maximum(abs(truth),scale*1.e-4))))
        change = max(change,float(np.max(abs(future-previous)/np.maximum(abs(future),scale*1.e-4))))
        if error>tolerance or change>2*tolerance:
            break
        future *= np.exp(1j*k[new,None]*path)[:,:,None]
        field[sl][:,band[new]] = future.transpose(1,0,2)
    return dict(max_held_out_relative=error,max_order_change=change,
                accepted=error<=tolerance and change<=2*tolerance)


def bands(f,geometry,cancel=None,policy=None):
    """Partition in sorted frequency order, preserving original array indices."""
    lo,hi = geometry.min((0,1)),geometry.max((0,1))
    center = .5*(lo+hi)
    radius = norm(geometry-center).max()
    span = 2.4*C0/(2.e9*np.pi*max(radius,1.e-16))
    if policy is not None:
        if not policy.active:
            yield np.arange(len(f)),None
            return
        span /= policy.index
    order = np.argsort(f)
    sorted_f = f[order]
    start = 0
    while start<len(f):
        check(cancel)
        first = sorted_f[start]
        last = first+span
        if policy is not None:
            last = min(last,first*(1.+policy.fraction))
            j = np.searchsorted(policy.knots,first,side='right')
            # A requested knot is the endpoint (a direct evaluation).
            # No polynomial ever reaches across a change of slope.
            if j<len(policy.knots):
                last = min(last,policy.knots[j])
        end = min(len(f),start+512,int(np.searchsorted(sorted_f,last,side='right')))
        band = order[start:end]
        start = end
        yield band,nodes(f[band])


def mesh_plan(f,geometry,cancel=None,policy=None):
    """Return the highest frequency for each eligible common mesh."""
    target = f.copy()
    eligible = np.zeros(len(f),bool)
    for band,layout in bands(f,geometry,cancel,policy):
        if layout is not None:
            target[band] = f[band[-1]]
            eligible[band] = True
    return target,eligible


def schedule(f,data,records,geometry,r,tx,tolerance,cancel,progress,policy=None):
    """Yield the indices to solve directly and fill the rest on success."""
    from .refinement import COARSE_TARGET,THIN_WALL
    lo,hi = geometry.min((0,1)),geometry.max((0,1))
    center = .5*(lo+hi)
    dist = (r+(r if tx is None else tx[0]))@center
    for band,layout in bands(f,geometry,cancel,policy):
        if layout is None:
            yield from band
            continue
        train,hold,new = layout[:3]
        known = band[np.r_[train,hold]]
        yield from known
        details = dict(training=band[train].tolist(),held_out=band[hold].tolist(),tolerance=tolerance,
                       accepted=False)
        # A fixed, explicitly coarse discretization can still have a smooth
        # spectrum. Propagate its warning to every interpolated value.
        alerts = {msg for i in known for msg in records[i]['alerts']}
        # A fixed coarse crease is also a spatial warning. Propagate it
        # only when every direct sample has the identical geometry check.
        thin = records[known[0]].get('thin_wall_check')
        fixed_wall = (bool(thin) and all(THIN_WALL in records[i]['alerts'] and
                      records[i].get('thin_wall_check')==thin for i in known))
        permitted = {COARSE_TARGET,THIN_WALL} if fixed_wall else {COARSE_TARGET}
        if alerts-permitted:
            details['reason'] = "A directly solved frequency raised a diagnostic"
        elif (len({records[i]['dof'] for i in known})!=1 or
              any(not records[i].get('mesh_reused',True) for i in known[1:])):
            details['reason'] = "The solver mesh changes within the band"
        else:
            result = checked(data,band,f,dist,layout,tolerance,cancel)
            if result is not None:
                details.update(result)
            if not details['accepted']:
                details['reason'] = "The independent frequency or order check failed"
        if not details['accepted']:
            if progress:
                progress(f"{details['reason']}. Solving the remaining {len(new)} frequencies directly.")
            yield from band[new]
        else:
            if progress:
                progress(f"Checked {len(hold)} frequencies. Interpolating {len(new)} in "
                         f"{f[band[0]]:g} to {f[band[-1]]:g} GHz. Narrow resonances can be missed.")
            for i in band[new]:
                records[i] = dict(ghz=float(f[i]),algorithm='interpolated',dof=0,alerts=sorted(alerts),
                                  notes=["Interpolated in frequency. Unsampled narrow resonances can be missed"])
                if fixed_wall:
                    records[i]['thin_wall_check'] = thin.copy()
        for i in band:
            records[i]['frequency_check'] = details
