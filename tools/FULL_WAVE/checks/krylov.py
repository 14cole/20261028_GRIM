"""Short-recurrence tests on volume polarizations with independent residual checks."""
from time import perf_counter,process_time

import numpy as np
from scipy.sparse.linalg import bicgstab,gmres

from fullwave.files import frame
from fullwave.volume import _GMRES_RELATIVE,_apply


def reaction(p,q):
    """Symmetric bilinear form between fields and induced polarization."""
    a = np.einsum('ij,ij->',p[:,:3],q[:,:3])
    if p.shape[1]==6:
        a -= np.einsum('ij,ij->',p[:,3:],q[:,3:])
    return a


def incident(job,column):
    # This trial has only a single transmitter and no conductor.
    r,p = frame(*job['tx'])
    e = p[0,column]
    kd = job['kd']
    phase = np.exp(1j*(kd/job['d'])*(job['points']@r[0]))*np.prod(np.sinc(kd*r[0]/(2*np.pi)))
    return phase[:,None]*np.r_[e,np.cross(e,r[0])][:3*job['chi'].shape[1]]


def solve(method,a,b,m,kw,log,job,column):
    rtol = kw[_GMRES_RELATIVE]
    step = kw['callback']
    if method.startswith('gm'):
        restart = int(method[2:])
        return gmres(a,b,M=m,**dict(kw,restart=restart,maxiter=300//restart))
    if method=='bicgstab':
        return bicgstab(a,b,M=m,maxiter=150,callback=lambda x:step(0.),atol=0.,
                        **{_GMRES_RELATIVE:rtol})
    if method not in ('cocg','cocr'):
        raise ValueError('Unknown method')
    field = incident(job,column)
    chi,conv = job['chi'],job['conv']
    if not np.allclose(_apply(chi,field).ravel(),b,rtol=1.e-13,atol=1.e-15):
        raise ValueError('This probe requires pure bistatic volume excitation')
    # Split K = sI + K' and solve (I - K'H) u = E for H=(I-s chi)^-1 chi.
    # The polarization is H u. This works even if H is singular.
    if 'response' not in job:
        job['response'] = np.linalg.solve(np.eye(3)-conv.self_term*chi,chi)
    response = job['response']
    def local(r):
        start,cpu = perf_counter(),process_time()
        z = _apply(response,r)
        m.cpu += process_time()-cpu
        m.duration += perf_counter()-start
        m.calls += 1
        return z
    def action(r,z):
        start,cpu = perf_counter(),process_time()
        v = conv.apply(z)
        v *= -1.
        v += conv.self_term*z
        v += r
        a.cpu += process_time()-cpu
        a.duration += perf_counter()-start
        a.calls += 1
        return v
    def update(value):
        rel = float(np.linalg.norm(_apply(chi,value))/norm)
        log['last'] = rel
        log['largest'] = max(log.get('largest',0.),rel)
        step(rel)
        return rel
    norm = max(np.linalg.norm(b),1.e-100)
    r = field
    x = np.zeros_like(field)
    p = local(r)
    if method=='cocg':
        q = r.copy()
        rho = reaction(r,p)
    else:
        z = p.copy()
        v = action(r,z)
        rho = reaction(v,z)
    for i in range(300):
        if method=='cocg':
            v = action(q,p)
            denom = reaction(v,p)
        else:
            w = local(v)
            denom = reaction(v,w)
        if abs(denom)<1.e-100 or abs(rho)<1.e-100:
            return x.ravel(),-1
        alpha = rho/denom
        x += alpha*p
        r -= alpha*v
        rel = update(r)
        if rel<=rtol:
            return x.ravel(),0
        if not rel<1.e6:
            return x.ravel(),-2
        if method=='cocg':
            z = local(r)
            new = reaction(r,z)
        else:
            z -= alpha*w
            t = action(r,z)
            new = reaction(t,z)
        beta = new/rho
        rho = new
        p *= beta
        p += z
        if method=='cocg':
            q *= beta
            q += r
        else:
            v *= beta
            v += t
    return x.ravel(),1
