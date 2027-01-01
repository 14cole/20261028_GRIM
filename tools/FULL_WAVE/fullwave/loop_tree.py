"""A low-frequency electric equation on a loop and spanning forest basis.

All Helmholtz kernels retain the physical propagation constant. Separate
the vector and scalar coefficients before applying their disparate scales.
"""
from __future__ import annotations

from array import array
from collections import deque
from copy import copy
from time import perf_counter

import numpy as np
from scipy.sparse import csc_matrix,eye

from .assembly import quadrature
from .direct import contract,factor_and_solve
from .topology import check,norm


def select(options,electrical,bare):
    chosen = options.algorithm=='loop_tree'
    if not chosen and electrical>=1.e-3:
        return False
    if not bare or options.algorithm not in ('auto','loop_tree'):
        raise ValueError("Loop and tree stabilization requires bare PEC bodies or zero-ohm "
                         "sheets in air. The requested unscaled equations are unsafe at very small sizes")
    if not 1.e-10<=electrical<=.5:
        raise ValueError("The stabilized PEC solve covers k times the largest box side from 1e-10 "
                         "through 0.5. Check units or choose the ordinary surface solver at larger sizes")
    if (options.scratch_dir is not None or options.precision=='mixed' or options.chief_points or
            options.frequency_tolerance is not None or options.ring_extrapolate):
        raise ValueError("The stabilized loop and tree solve needs in-memory double precision and "
                         "direct frequencies without CHIEF or ring extrapolation")
    return True


def storage(n,looks,threads):
    # Includes both balanced matrices, projected work panels, sparse
    # cycles, LU copies, physical currents and the excitation and test
    # columns. Each fundamental cycle uses at most tree_edges+1 terms.
    return int(140.e6+16*(6*n*n+24*looks*n)+n*(4800+600*threads))


def cycles(mapping,cancel=None):
    """L has exactly zero integrated charge on every triangle.

    Use the graph of the face divergences, with one arc per current.
    A forest works on open or disconnected surfaces. It also includes
    the nonlocal cycles of multiply connected surfaces without needing
    a genus calculation.
    """
    div = sum(mapping[i::3] for i in range(3)).tocsc()
    div.eliminate_zeros()
    count,n = div.shape
    if (not np.all(np.diff(div.indptr)==2) or
            not np.all(div.data[::2]==-div.data[1::2]) or
            not np.all(abs(div.data)==1.)):
        raise ValueError("A loop basis requires an opposite pair of unit fluxes per current")
    links = [[] for _ in range(count)]
    for j,((a,b),s) in enumerate(zip(div.indices.reshape(-1,2),div.data[::2])):
        links[a].append((b,j,s))
        links[b].append((a,j,-s))
    seen = np.zeros(count,bool)
    parent = [None]*count
    level = np.zeros(count,int)
    tree = np.zeros(n,bool)
    for root in range(count):
        if seen[root]:
            continue
        check(cancel)
        q = deque([root])
        seen[root] = True
        while q:
            a = q.popleft()
            for b,j,s in links[a]:
                if seen[b]:
                    continue
                seen[b] = tree[j] = True
                parent[b] = a,j,s
                level[b] = level[a]+1
                q.append(b)
    rows,values = array('i'),array('d')
    indptr = [0]
    rest = np.flatnonzero(~tree)
    for i,j in enumerate(rest):
        if not i%128:
            check(cancel)
        a,b = div.indices[2*j:2*j+2]
        sign = div.data[2*j]
        rows.append(j)
        values.append(1.)
        while a!=b:
            if level[a]>=level[b]:
                a,p,s = parent[a]
                value = sign/s
            else:
                b,p,s = parent[b]
                value = -sign/s
            rows.append(p)
            values.append(value)
        indptr.append(len(rows))
    loops = csc_matrix((np.frombuffer(values,float),np.frombuffer(rows,np.int32),
                        np.asarray(indptr,np.int32)),shape=(n,len(rest)))
    if (div@loops).nnz:
        raise ValueError("A current loop failed its exact charge test")
    return loops,np.flatnonzero(tree)


def potentials(operator,h,threads,cancel):
    """Two balanced quadratures V+S and V−S with the same radiating kernel."""
    if operator.both or operator.share or operator.sheet is not None:
        raise ValueError("Only the unloaded electric operator has this potential split")
    trial = copy(operator)
    trial.par = operator.par.copy()
    # par[1:3] is the unchanged wave number. The other parameters
    # below affect only the multipliers of the two electric integrals.
    trial.par[0] = 1./h
    ids = np.arange(trial.size)
    z = trial.submatrix(ids,threads=threads,cancel=cancel)
    trial.par[3] = -1.
    v = trial.submatrix(ids,threads=threads,cancel=cancel)
    for first in range(0,len(v),256):
        check(cancel)
        part = slice(first,first+256)
        v[part] += z[part]
        v[part] *= .5
        z[part] -= v[part]
    return v,z


def transform(v,s,loops,tree,scale,cancel):
    """Congruence with [L, scale P] divided by scale, omitting exact zeros."""
    m = loops.shape[1]
    out = np.empty_like(v,order='F')
    left = loops.T
    for first in range(0,m,128):
        check(cancel)
        sl = slice(first,min(m,first+128))
        projected = left[sl]@v
        out[sl,:m] = (left@projected.T).T
        out[sl,m:] = scale*projected[:,tree]
    for first in range(0,len(tree),128):
        check(cancel)
        ids = tree[first:first+128]
        sl = slice(m+first,m+first+len(ids))
        out[sl,:m] = scale*(left@v[ids].T).T
        index = np.ix_(ids,tree)
        out[sl,m:] = s[index]+scale**2*v[index]
    return out


def projection(mesh,mapping,k,r,basis,loops,tree,h,cancel):
    """Remove the constant plane wave analytically before testing the loops."""
    center = .5*(mesh.points.min(0)+mesh.points.max(0))
    t = mesh.triangles-center
    rule = quadrature('twelve')
    sites = rule[:,:3]@t
    dc = .5*(t.mean(1)[:,None]-t)
    n = loops.shape[1]
    out = np.empty((mapping.shape[1],2*len(r)),complex,order='F')
    batch = max(1,min(32,80000//len(t)))
    for lo in range(0,len(r),batch):
        check(cancel)
        sl = slice(lo,lo+batch)
        dest = slice(2*lo,2*(lo+batch))
        p = basis[sl]
        phase = np.expm1(1j*k*(sites@r[sl].T))*rule[None,:,3:4]
        moment = np.einsum('tqi,tql->tli',sites,phase)
        local = .5*(moment[:,None]-phase.sum(1)[:,None,:,None]*t[:,:,None])
        delta = mapping.T@np.einsum('tali,lji->talj',local,p).reshape(3*len(t),-1)
        out[:n,dest] = (loops.T@delta)/(k*h)
        delta += mapping.T@np.einsum('tai,lji->talj',dc,p).reshape(3*len(t),-1)
        out[n:,dest] = delta[tree]
        out[:,dest] *= np.repeat(np.exp(1j*k*(r[sl]@center)),2)
    return out


def dipoles(mesh,mapping,loops,tree,h,k,x,scattered):
    """Two leading radiation moments, independent of exponential quadrature.

    Use only tree coefficients for the integrated current. The
    zero-divergence loop moment has an antisymmetric first spatial
    derivative. Its angular integral has the same normalization as
    the electric dipole. The cross term vanishes over the sphere.
    """
    from .power import _matrix
    t = mesh.triangles-.5*(mesh.points.min(0)+mesh.points.max(0))
    centroid = t.mean(axis=1)[:,None]
    integral = .5*(centroid-t)
    electric = (mapping.T@integral.reshape(-1,3))[tree].T@x[len(x)-len(tree):]
    moment = .5*np.cross(centroid,integral)
    magnetic = (mapping.T@moment.reshape(-1,3)).T@(loops@x[:loops.shape[1]])/h
    factor = k**2*(k*h)**2/(6.*np.pi)
    pe = factor*(electric.conj().T@electric)
    pm = factor*(magnetic.conj().T@magnetic)
    predicted = pe+pm
    denom = max(np.linalg.norm(scattered,2),np.linalg.norm(predicted,2),1.e-300)
    change = float(np.linalg.norm(predicted-scattered,2)/denom)
    if not np.isfinite(change):
        raise ValueError("Nonfinite small-body radiation moments")
    return dict(electric_m2=_matrix(pe),magnetic_m2=_matrix(pm),relative_change=change)


def solve(p,r,pol,transmitter,options,stats,probes,cancel):
    """Solve directly for all incident columns and restore the phase at the origin."""
    mono = transmitter is None
    inc = (r,pol) if mono else transmitter
    start = perf_counter()
    t = p.mesh.triangles
    h = float(np.sqrt(norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])).mean()))
    scale = p.k*h
    loops,tree = cycles(p.electric,cancel)
    info = p.diagnostics
    info['loop_tree'].update(loops=loops.shape[1],tree=len(tree),
                             cycle_entries=loops.nnz,reference_m=h,scale=scale)
    stats.record('current_basis',start)
    start = perf_counter()
    v,s = potentials(p.operator,h,options.threads,cancel)
    stats.record('assembly',start)
    start = perf_counter()
    z = transform(v,s,loops,tree,scale,cancel)
    del v,s
    stats.record('change_basis',start)

    def waves(d,e):
        return projection(p.mesh,p.electric,p.k,d,e,loops,tree,h,cancel)

    start = perf_counter()
    b = waves(*inc)
    stats.record('excitation',start)
    stats.incident_columns = b.shape[1]
    x = factor_and_solve(z,b,stats,cancel,'double')
    if not stats.residual<=1.e-8:
        raise ValueError("Loop and tree residual is too large. Check gaps and near-coincident surfaces")
    del z
    start = perf_counter()
    factor = -1j*p.k*scale/(4*np.pi)
    result = factor*contract(b if mono else waves(r,pol),x,mono)
    stats.record('far_field',start)
    if probes is not None:
        # Interior probes operate on the original fluxes. Form them
        # independently from the small far-field projection above.
        probes.incident(*inc)
        n = loops.shape[1]
        original = loops@x[:n]
        original[tree] += scale*x[n:]
        probes.observe(slice(0,len(inc[0])))(eye(len(x),format='csr'),original)
        probes.finish()
        del original
    if options.power_check:
        from .power import evaluate
        start = perf_counter()
        def radiate(d,e):
            return factor*contract(waves(d,e),x[:,:2],False)
        scattered = evaluate(info['power_plan'],p.k,inc[0][0],inc[1][0],radiate,info,cancel)
        moments = dipoles(p.mesh,p.electric,loops,tree,h,p.k,x[:,:2],scattered)
        info['dipole_check'] = moments
        if info['loop_tree']['electrical_size']<1.e-3:
            info['power_check']['extinction_uncertain'] = True
            p.alerts.append("At very low frequency optical extinction loses significant digits. "
                            "Check the radiated field against an independent reference")
            if moments['relative_change']>.01:
                p.alerts.append("Electric and magnetic dipole radiation differs from integrated power "
                                "by over 1%. Check resolution and higher multipoles")
        stats.record('power_check',start)
    return result
