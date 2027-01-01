"""Static second variation of weak volume polarization in a uniform body.

The dyad of an exactly uniform source can be integrated on the original
boundary. Subtract the part already in the convolution and the laminate.
Use the difference as a low-rank term in the full wave equation.
"""
from __future__ import annotations

import ctypes as ct
from time import perf_counter

import numpy as np
from scipy.fft import irfftn,next_fast_len,rfftn

from .assembly import _parallel,_Rule,quadrature
from .materials import C0,bulk
from .native import I,mean_kernels
from .spatial import _constant
from .topology import check,signed_volume


CONTRAST = .01
FACE_LIMIT = 8192
AUTO_CELL_LIMIT = 80**3


def candidate(t,blocks,materials,root,opts,freq):
    """Can an automatic scalar bistatic job benefit from volume currents?"""
    if (not materials or len(materials)!=1 or not isinstance(blocks,dict) or
            not blocks or len(t)>FACE_LIMIT):
        return False
    # Only options with the same meaning for both methods, or explicit
    # volume controls. In particular preserve a user-specified air solve,
    # surface mesh, alignment or surface formulation.
    allowed = ('quality','threads','memory_gb','symmetry','angular_interpolation',
               'verify','strict','weld_m','power_check','volume_extrapolate','volume_iteration','volume_prediction')
    if opts!=type(opts)(**{k:getattr(opts,k) for k in allowed}):
        return False
    name,spec = next(iter(materials.items()))
    if (name in ('pec','air') or not isinstance(spec,dict) or 'table' in spec or
            any(s!={'minus':name,'plus':'air'} for s in blocks.values())):
        return False
    eps,mu = bulk(spec,freq[0],root)
    if not 0.<abs(eps-1)+abs(mu-1)<=CONTRAST:
        return False
    size = float(np.ptp(t.reshape(-1,3),axis=0).max())
    index = max(1.,np.sqrt(abs(eps)*abs(mu)))
    return bool(2*np.pi*freq.max()*1.e9/C0*size*index<=.5)


def feasible(records,budget):
    return bool(records) and all(
        r.get('static_mean',{}).get('enabled') and r['estimated_bytes']<=budget
        and int(np.prod(r['shape']))<=AUTO_CELL_LIMIT for r in records)


def strength(spec,ghz,root):
    """A single uniform medium is required for this correction."""
    if 'table' in spec:
        e,m = bulk(spec,ghz,root)
        return float(abs(e-1)+abs(m-1))
    total = 0.
    for key in ('eps','mu'):
        c = spec.get(key,1.)
        if callable(c) or (isinstance(c,dict) and ('axis' in c or 'grid' in c)):
            return None
        total += float(np.linalg.norm(_constant(c)-np.eye(3),ord=2))
    return total


def plan(spec,ghz,root,faces,quality):
    delta = strength(spec,ghz,root)
    if delta is None or not 0.<delta<=CONTRAST:
        return None
    enabled = faces<=FACE_LIMIT
    return dict(contrast=delta,faces=faces,face_limit=FACE_LIMIT,enabled=enabled,
                tolerance=max(1.e-14,2.e-7*delta),level=2 if quality=='fine' else 1)


def estimate(state,workers,padded):
    """Extra workspace and conservative first-use time, including FFTs."""
    if not state['enabled']:
        return 0,0.
    n = state['faces']
    cost = (2. if state['level']==2 else .65)*(n/1280)**2
    return int(n*900+40*padded),cost/min(4,workers)+padded*1.2e-7


def surface(t,level,threads,cancel):
    """Galerkin electrostatic energy matrix without trace normalization."""
    check(cancel)
    center = .5*(t.max(axis=(0,1))+t.min(axis=(0,1)))
    size = np.ptp(t.reshape(-1,3),axis=0).max()
    t = np.ascontiguousarray((t-center)/size,dtype=float)
    v = signed_volume(t)
    if not np.isfinite(v) or v<=0.:
        raise ValueError("Static surface integration needs a closed positive volume")
    n = len(t)
    prep,charge = mean_kernels()
    weights = [quadrature(q) for q in ('three','six','twelve',(4,6,9,14)[level])]
    rules = (_Rule*4)(*[_Rule(len(w),w.ctypes.data) for w in weights])
    data = np.empty((n,prep(0,None,None,None)),np.uint8)
    if prep(n,t.ctypes.data,data.ctypes.data,rules):
        raise ValueError("Degenerate triangle in the mean polarization integral")
    partial = np.empty((n,3,3))
    stop = I(0)
    workers = min(n,threads)
    def group(begin,end):
        for i in range(begin,end):
            if charge(i,workers,n,data.ctypes.data,rules,level,ct.byref(stop),partial.ctypes.data):
                raise InterruptedError("Static surface integration canceled")
    _parallel(workers,workers,group,stop,cancel,interruptible=True)
    total = partial.sum(0)
    return .5*(total+total.T)/(4*np.pi*v)


def correlate(f,normal,active,cancel=None):
    """Use the autocorrelation of the clipped indicator as a pair count."""
    from .volume import _static
    check(cancel)
    part = f[tuple(active.T)]
    b = (normal.T*(part*(1.-part)))@normal
    shape = tuple(next_fast_len(2*n-1) for n in f.shape)
    # tiny fractions outside the set of unknowns have no polarization
    g = rfftn(np.where(f>1.e-10,f,0.),s=shape)
    check(cancel)
    g[:] = g.real*g.real+g.imag*g.imag
    c = irfftn(g,s=shape,overwrite_x=True)
    del g
    check(cancel)
    # The dyad is even under full inversion. Retain x>=0 and
    # count a second copy of every strictly positive x plane.
    nx,ny,nz = f.shape
    y = np.arange(1-ny,ny)
    z = np.arange(1-nz,nz)
    r2 = y[:,None].astype(float)**2+z.astype(float)**2
    near = (abs(y[:,None])<=3)&(abs(z)<=3)
    for i in range(nx):
        check(cancel)
        plane = c[i][np.ix_(y,z)]
        if i>0:
            plane *= 2.
        rr = r2+i*i
        if i<=3:
            a,u = np.nonzero(near)
            offsets = np.column_stack([np.full(len(a),i),y[a],z[u]])
            b -= np.einsum('nij,n->ij',_static(offsets),plane[near])
            plane[near] = 0.
            rr[near] = 1.
        w = plane/(rr*rr*np.sqrt(rr)*(4*np.pi))
        trace = float(np.sum(w*rr))
        sy,sz = np.sum(w,axis=1),np.sum(w,axis=0)
        b[0,0] += trace-3*i*i*sy.sum()
        b[1,1] += trace-3*(sy@(y*y))
        b[2,2] += trace-3*(sz@(z*z))
        b[0,1] -= 3*i*(sy@y)
        b[0,2] -= 3*i*(sz@z)
        b[1,2] -= 3*np.einsum('i,ij,j->',y,w,z)
    return (np.triu(b)+np.triu(b,1).T)/part.sum()


def _valid(h,tolerance):
    return (np.isfinite(h).all() and abs(h.trace()-1.)<=tolerance and
            np.linalg.eigvalsh(h)[0]>0.)


def measure(info,t,fill,active,normal,cache,threads,cancel):
    """Cache only the frequency-independent surface tensor for this mesh."""
    state = info['static_mean']
    start = perf_counter()
    level = state['level']
    if 'dyad' not in cache:
        h = surface(t,level,threads,cancel)
        if level<2 and not _valid(h,1.e-5):
            level = 2
            h = surface(t,level,threads,cancel)
        cache.update(dyad=h,level=level)
        state['reused'] = False
    else:
        state['reused'] = True
    h = cache['dyad']
    state.update(level=cache['level'],surface_seconds=perf_counter()-start,applied=False)
    if not _valid(h,1.e-4):
        info['alerts'].append("Static surface integral failed its trace or positivity check. "
                              "Skipped the mean correction. Check the input triangles and weak returns")
        return
    start = perf_counter()
    b = correlate(fill,normal,active,cancel)
    if not np.isfinite(b).all():
        raise ValueError("Nonfinite average electrostatic field on the volume grid")
    update = b-h/h.trace()
    mass = float(fill[tuple(active.T)].sum())
    state.update(surface=h.tolist(),grid=b.tolist(),applied=True,
                 grid_seconds=perf_counter()-start,trace_error=float(abs(h.trace()-1.)),
                 per_cell=(update/mass).tolist(),relative_shift=float(np.linalg.norm(update,ord=2)))
    info['notes'].append("Matched the mean static response of a weak uniform material")
    if state['relative_shift']>.1:
        info['alerts'].append("Large difference between surface and cell polarization. "
                              "Refine the material grid and inspect weak returns")
