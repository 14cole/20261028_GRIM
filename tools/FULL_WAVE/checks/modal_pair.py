"""Same-mesh current checks for sharing opposite azimuthal orders under reflection."""
from time import perf_counter

import numpy as np
from scipy.fft import fft,ifft

from fullwave.assembly import waves
from fullwave.cyclic import matrix_modes
from fullwave.direct import contract,Stats
from fullwave.lowrank import Dense
from fullwave.symmetry import flux_action
from fullwave.dihedral import pairing


def mirror(mesh,modes,operator,rotation,cancel=None):
    maps = []
    for op in getattr(operator,'ops',[operator]):
        maps.append((op.map[:mesh.faces.size],False))
        if op.both:
            maps.append((op.map[mesh.faces.size:],True))
    action = flux_action(mesh,modes.profile,maps,getattr(operator,'load',None))
    return pairing(modes,*action(rotation),cancel=cancel)


def compute(op,mesh,j,u,modes,r,pol,tx,method,threads):
    """Common illumination and testing. Time each alternative in a fresh process."""
    b,w = waves(mesh,j,op.k0,r,pol,magnetic=u,share=op.share,threads=threads)
    if tx is not None:
        b,_ = waves(mesh,j,op.k0,*tx,magnetic=u,share=op.share,threads=threads)
    start = perf_counter()
    log = Stats()
    if method=='dense':
        z = op.submatrix(np.arange(op.size),threads=threads)
        build = perf_counter()
        factor = Dense(z,None)
        ready = perf_counter()
        x = factor.solve(b)
        done = perf_counter()
        residual = np.linalg.norm(z@x-b,axis=0)/np.linalg.norm(b,axis=0)
        logs = dict(factors=1,bytes=factor.bytes,defect=0.)
    else:
        z = matrix_modes(op,modes,threads,None,log)
        build = perf_counter()
        n,m = modes.index.shape
        reflector = None
        if method=='paired':
            reflector = mirror(mesh,modes,op,modes.profile.reflection())
        defect = 0.
        if reflector is not None:
            defect = max(reflector.defect(i,z) for i in range(1,(n+1)//2))
            if not defect<=1.e-9:
                raise ValueError(f'Modal reflection error of {defect:g}')
        factors = [Dense(a,None) for a in z[:n if reflector is None else n//2+1]]
        logs = dict(factors=len(factors),bytes=sum(f.bytes for f in factors),defect=defect)
        ready = perf_counter()
        rhs = ifft(b[modes.index]*modes.sign[:,:,None],axis=0,workers=threads)
        xx = np.empty_like(rhs)
        for i,incident in enumerate(rhs):
            if i<len(factors):
                xx[i] = factors[i].solve(incident)
            else:
                xx[i] = reflector.solve(n-i,factors[n-i],incident)
        x = np.empty_like(b)
        x[modes.index] = modes.sign[:,:,None]*fft(xx,axis=0,workers=threads)
        done = perf_counter()
        residual = np.linalg.norm(z@xx-rhs,axis=(0,1))/np.linalg.norm(rhs,axis=(0,1))
    if not residual.max()<=1.e-8:
        raise ValueError("The full coefficient residual failed")
    field = (-1j*op.k0/(4*np.pi))*contract(w,x,tx is None)
    logs.update(assembly_s=build-start,factor_s=ready-build,solve_s=done-ready,
                residual=float(residual.max()))
    return field.reshape(-1,4)[:,[0,3,1,2]],x,logs
