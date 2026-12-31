"""Checked Fourier interpolation along azimuth or elevation on a tensor grid.

The scatterer and material tensors can be completely asymmetric. Only
the incident and reception vectors rotate. No symmetry of the angular
cuts is assumed beyond 2 pi periodicity in the V,H convention.
"""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np
from scipy.fft import fft,fftfreq

from .angular import bandwidth
from .files import frame
from .topology import check


@dataclass
class Plan:
    azimuth: bool
    variable: np.ndarray
    fixed: np.ndarray
    count: int
    hold: np.ndarray
    origin: np.ndarray
    k: float

    @property
    def cost(self):
        return (self.count+len(self.hold))*len(self.fixed)

    def grid(self,angles):
        if self.azimuth:
            return frame(np.repeat(angles,len(self.fixed)),np.tile(self.fixed,len(angles)))
        return frame(np.repeat(self.fixed,len(angles)),np.tile(angles,len(self.fixed)))

    def arrange(self,values,n):
        if self.azimuth:
            return values.reshape(n,len(self.fixed),-1)
        return values.reshape(len(self.fixed),n,-1).swapaxes(0,1)

    def flatten(self,values):
        if not self.azimuth:
            values = values.swapaxes(0,1)
        return values.reshape(-1,values.shape[-1])


def make(az,el,points,k):
    """Choose a periodic direction only when it saves whole solves."""
    az,el = np.asarray(az,float),np.asarray(el,float)
    length = max(len(az),len(el))
    if length<72:
        return None
    origin = .5*(points.min(axis=0)+points.max(axis=0))
    p = points-origin
    best = None
    for axis,a,b in [(True,az,el),(False,el,az)]:
        if len(a)<72:
            continue
        # For an elevation cut a full radius is conservative. For azimuth
        # only the horizontal projection of the scatterer matters.
        if axis:
            radius = np.max(np.linalg.norm(p[:,:2],axis=1))*np.max(abs(np.cos(np.deg2rad(b))))
        else:
            radius = np.max(np.linalg.norm(p,axis=1))
        n = 2*bandwidth(2*k*radius)+1
        if n+13>=.8*len(a):
            continue
        indices = np.argsort(a,kind='stable')
        hold = indices[np.linspace(0,len(a)-1,13,dtype=int)]
        plan = Plan(axis,a,b,n,hold,origin,k)
        if best is None or plan.cost<best.cost:
            best = plan
    return best


def sample(plan,evaluate,cancel):
    """Evaluate training data, verify requested directions and restore grid order."""
    n,hold = plan.count,plan.hold
    # Offset the uniform grid to avoid sharing principal angles with
    # the holdout set. The phase shift is included in the reconstruction.
    offset = .357897
    training = (np.arange(n)+offset)*(360./n)
    test = plan.variable[hold]
    d,e = plan.grid(np.r_[training,test])
    check(cancel)
    y = plan.arrange(evaluate(d,e),n+len(hold))
    x,ref = y[:n],y[n:]
    phase = np.exp(-2j*plan.k*(d@plan.origin))
    x = x*plan.arrange(phase,n+len(hold))[:n]
    coeff = fft(x,axis=0,norm='forward')
    modes = fftfreq(n,1./n)
    w = coeff.reshape(n,-1)
    a = plan.variable
    values = np.empty((len(a),*x.shape[1:]),complex)
    for start in range(0,len(a),256):
        check(cancel)
        s = slice(start,start+256)
        angle = np.deg2rad(a[s])-offset*2*np.pi/n
        raw = np.exp(1j*angle[:,None]*modes)@w
        directions = plan.grid(a[s])[0]
        phase = np.exp(2j*plan.k*(directions@plan.origin))
        values[s] = raw.reshape(len(angle),*x.shape[1:])*plan.arrange(phase,len(angle))
    error = abs(values[hold]-ref)
    peak = max(float(abs(y).max()),1.e-100)
    rel = float(np.max(error/np.maximum(abs(ref),1.e-4*peak)))
    full = float(error.max()/peak)
    tail = float(abs(coeff[abs(modes)>n//2-3]).sum(axis=0).max()/peak)
    failed = not (full<2.e-6 and rel<.001 and tail<2.e-6 and np.isfinite(values).all())
    values[hold] = ref
    actual = plan.cost
    extra = 0
    if failed:
        todo = np.setdiff1d(np.arange(len(a)),hold)
        check(cancel)
        values[todo] = plan.arrange(evaluate(*plan.grid(a[todo])),len(todo))
        actual += len(todo)*len(plan.fixed)
    else:
        # A tiny absolute interpolation error can fill an isolated
        # polarization null. At the entire channel's noise floor the
        # dB quotient is undefined, so only test channels with signal
        # elsewhere on the same cut. Reuse the direct holdout values.
        scale = abs(values).max(axis=0)
        near = np.any((abs(values)<1.e-4*peak)&(scale>1.e-3*peak),axis=-1)
        near[hold] = False
        i,j = np.nonzero(near)
        if len(i):
            check(cancel)
            angles = a[i],plan.fixed[j]
            values[i,j] = evaluate(*frame(*angles if plan.azimuth else angles[::-1]))
            extra = len(i)
            actual += extra
    info = dict(axis='azimuth' if plan.azimuth else 'elevation',cuts=len(plan.fixed),
                samples_per_cut=n,held_indices=hold.tolist(),estimated_looks=plan.cost,
                evaluated_looks=actual,direct_nulls=extra,relative_peak=full,relative_floor=rel,
                relative_tail=tail,fallback=failed)
    return plan.flatten(values),info
