"""Power conservation and passivity of a single solved incident direction.

Compare the Hermitian extinction and radiation forms on the two-dimensional
complex space of incident polarizations. The off-diagonal entries matter
even if the two basis illuminations separately pass.
"""
from __future__ import annotations

import math
from time import perf_counter
import numpy as np
from scipy.special import roots_legendre

from .topology import check


def plan(k,extent,law,n,*,volume=False,fit=0):
    """Two spherical quadratures. Count the separate forward ray only once."""
    radius = .5*float(np.linalg.norm(extent))
    a = radius*k
    order = max(7,math.ceil(a+2.6*a**(1./3.)+2.))
    degrees = (order,order+max(3,math.ceil(.15*order)))
    samples = 1+sum(2*m*(m+1) for m in degrees)
    chunk = 32 if volume else min(128,max(1,524288//max(n,1)))
    # A captured pair of currents, modal copies, optional fit corrections
    # and the extra radiation slab. Volume waves use the existing slab.
    extra = 16*n*(12 if volume else 2*chunk+8+3*fit)
    extra += 256*max(degrees)+2048*chunk
    return dict(law=law,orders=list(degrees),samples=samples,chunk=chunk,
                diameter_m=2.*radius,workspace_bytes=int(extra))


def sphere(order,chunk):
    """Product of Gauss in cos(theta) and the periodic trapezoid in phi."""
    z,weight = roots_legendre(order)
    azimuths = 2*order+2
    for start in range(0,order*azimuths,chunk):
        ids = np.arange(start,min(start+chunk,order*azimuths))
        ring,phi = divmod(ids,azimuths)
        phi = phi*(2.*np.pi/azimuths)
        h = np.column_stack([-np.sin(phi),np.cos(phi),np.zeros(len(ids))])
        xy = np.sqrt(1.-z[ring]**2)
        r = np.column_stack([np.cos(phi)*xy,np.sin(phi)*xy,z[ring]])
        pol = np.stack([np.cross(h,r),h],axis=1)
        yield r,pol,weight[ring]*(2.*np.pi/azimuths)


def _matrix(a):
    return dict(diagonal=a.diagonal().real.tolist(),
                cross=[float(a[0,1].real),float(a[0,1].imag)])


def assess(fwd,powers,k,direction,basis,law):
    """Cross sections for arbitrary coherent excitation weights in this basis."""
    if not np.isfinite(fwd).all() or not np.isfinite(powers).all():
        raise ValueError("Nonfinite fields in power integration")
    extinction = (2j*np.pi/k)*(fwd-fwd.T.conj())
    scattered = (powers[1]+powers[1].T.conj())*.5
    deficit = extinction-scattered
    eigen,v = np.linalg.eigh(deficit)
    scale = max(np.linalg.norm(extinction,ord=2),np.linalg.norm(scattered,ord=2),1.e-100)
    discrepancy = np.linalg.norm(powers[0]-scattered,ord=2)/scale
    index = int(np.argmax(abs(eigen))) if law=='lossless' else 0
    error = abs(eigen[index]) if law=='lossless' else max(0.,-eigen[0])
    state = v[:,index]
    violation = float(error/scale)
    return dict(law=law,direction=direction.tolist(),basis=basis.tolist(),
                extinction_m2=_matrix(extinction),scattered_m2=_matrix(scattered),
                absorbed_m2=_matrix(deficit),absorption_eigenvalues_m2=eigen.tolist(),
                worst_state=[[float(z.real),float(z.imag)] for z in state],
                scale_m2=float(scale),relative_violation=violation,
                quadrature_change=float(discrepancy))


def evaluate(plan,k,direction,basis,radiate,info,cancel):
    """radiate(r,pol) returns F in meters, ordered as (sample,receive,transmit)."""
    start = perf_counter()
    check(cancel)
    # At the antipode choose exactly the incident basis, even at a pole.
    fwd = radiate(-direction[None,:],basis[None])[0]
    powers = []
    for order in plan['orders']:
        total = np.zeros((2,2),complex)
        for r,pol,w in sphere(order,plan['chunk']):
            check(cancel)
            f = radiate(r,pol)
            total += np.einsum('nri,nrj,n->ij',f.conj(),f,w)
        powers.append(total)
    result = assess(fwd,powers,k,direction,basis,plan['law'])
    result['seconds'] = perf_counter()-start
    info['power_check'] = result
    if result['quadrature_change']>1.e-4:
        info['alerts'].append("Far-field power quadratures disagree. Check the angular integral")
    if result['relative_violation']>.01:
        text = "Lossless power imbalance" if plan['law']=='lossless' else "Negative apparent absorption"
        info['alerts'].append(f"{text} exceeds 1% for an incident polarization. "
                              "Check materials, geometry, resolution and resonances")
    return powers[1]


class SurfacePower:
    """Extend an optional interior observer with one physical current pair.

    Symmetry folding and angular interpolation may change the direction
    actually solved. Save its direction and transverse vectors explicitly.
    """
    def __init__(self,p,interior,threads,stats,cancel):
        self.p,self.interior,self.threads,self.stats,self.cancel = p,interior,threads,stats,cancel
        self.direction = self.basis = self.modal = self.orbits = None
        self.current = np.zeros((p.operator.size,2),complex)
        self.update = None
        self.done = False

    def incident(self,r,pol):
        if self.direction is None:
            self.direction,self.basis = r[0].copy(),pol[0].copy()
        if self.interior is not None:
            self.interior.incident(r,pol)

    def observe(self,sl):
        prior = None if self.interior is None else self.interior.observe(sl)
        if sl.start:
            return prior
        def accumulate(lift,x):
            self.current += lift@x[:,:2]
            if prior is not None:
                prior(lift,x)
        return accumulate

    def constraints(self,lift,v):
        if self.update is None:
            self.update = np.zeros((len(self.current),v.shape[1]),complex)
        for first in range(0,v.shape[1],4):
            check(self.cancel)
            block = slice(first,first+4)
            self.update[:,block] += lift@v[:,block]

    def correct(self,a):
        self.current -= self.update@a[:,:2]
        self.update = None

    def modes(self,modes):
        self.orbits = modes
        self.modal = np.zeros((*modes.index.shape,2),complex)
        if self.interior is not None:
            self.interior.modes(modes)

    def add_mode(self,i,x):
        if not self.done:
            self.modal[i] = x[:,:2]
        if self.interior is not None:
            self.interior.add_mode(i,x)

    def finish(self):
        if not self.done and self.modal is not None:
            from scipy.fft import fft
            modes = self.orbits
            self.current[modes.index] = fft(self.modal,axis=0,overwrite_x=True)*modes.sign[:,:,None]
            self.modal = None
        self.done = True
        if self.interior is not None:
            self.interior.finish()

    def report(self):
        from .assembly import waves
        from .direct import contract
        p = self.p
        def radiate(r,pol):
            w = waves(p.mesh,p.electric,p.k,r,pol,magnetic=p.magnetic,
                      threads=self.threads,cancel=self.cancel)[1]
            return (-1j*p.k/(4*np.pi))*contract(w,self.current,False)
        start = perf_counter()
        evaluate(p.diagnostics['power_plan'],p.k,self.direction,self.basis,
                 radiate,p.diagnostics,self.cancel)
        self.stats.record('power_check',start)
