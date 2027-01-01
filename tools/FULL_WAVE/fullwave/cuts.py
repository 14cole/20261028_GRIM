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
    surface: bool = False
    monostatic: bool = True
    aligned: bool = False

    @property
    def offset(self):
        # Include cardinal directions for exact look symmetries.
        return 0. if self.surface or self.aligned else .357897

    def samples(self):
        train = (np.arange(self.count)+self.offset)*(360./self.count)
        return self.grid(np.r_[train,self.variable[self.hold]])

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


def make(az,el,points,k,*,surface=False,monostatic=True,aligned=False):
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
        n = 2*bandwidth((2 if monostatic else 1)*k*radius)+1
        if surface or aligned:
            n = (n+3)//4*4
        if n+13>=.8*len(a):
            continue
        indices = np.argsort(a,kind='stable')
        if surface or aligned:
            # Choose off-grid holdouts, spread through the requested
            # interval. Reject degenerate sweeps that only repeat the
            # same few directions modulo 360 degrees.
            phases = a*n/360.
            sep = abs(phases-np.rint(phases))
            candidates = indices[sep[indices]>.01]
            if len(candidates)<13:
                continue
            hold = np.array([part[sep[part].argmax()] for part in np.array_split(candidates,13)])
            if len(np.unique(np.round(a[hold]%360.,10)))<13:
                continue
        else:
            hold = indices[np.linspace(0,len(a)-1,13,dtype=int)]
        plan = Plan(axis,a,b,n,hold,origin,k,surface,monostatic,aligned)
        if best is None or plan.cost<best.cost:
            best = plan
    return best


def sample(plan,evaluate,cancel,*,band_tolerance=None):
    """Evaluate training data, verify requested directions and restore grid order."""
    n,hold = plan.count,plan.hold
    offset = plan.offset
    d,e = plan.samples()
    check(cancel)
    y = plan.arrange(evaluate(d,e),n+len(hold))
    x,ref = y[:n],y[n:]
    k = (2 if plan.monostatic else 1)*plan.k
    phase = np.exp(-1j*k*(d@plan.origin))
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
        phase = np.exp(1j*k*(directions@plan.origin))
        values[s] = raw.reshape(len(angle),*x.shape[1:])*plan.arrange(phase,len(angle))
    error = abs(values[hold]-ref)
    peak = max(float(abs(y).max()),1.e-100)
    rel = float(np.max(error/np.maximum(abs(ref),1.e-4*peak)))
    full = float(error.max()/peak)
    tail = float(abs(coeff[abs(modes)>n//2-3]).sum(axis=0).max()/peak)
    failed = not (full<2.e-6 and rel<.001 and tail<2.e-6 and np.isfinite(values).all())
    if band_tolerance is not None:
        # The subsequent frequency fit has a relative denominator floor
        # of 1e-4 of its peak. Leave margin for barycentric amplification.
        limit = .05*1.e-4*band_tolerance
        failed |= not (full<limit and tail<limit)
    values[hold] = ref
    actual = plan.cost
    extra = 0
    if plan.surface:
        # Preserve exactly sampled angles and parity zeros. A surface
        # factor is discarded after each sector. Any failed check needs
        # a fresh, independently budgeted solve of the requested grid.
        grid = a*(n/360.)
        common = abs(grid-np.rint(grid))<2.e-13
        values[common] = y[np.rint(grid[common]%n).astype(int)%n]
        scale = abs(values).max(axis=0)
        floor = max(5.e-11,1000.*max(full,tail))
        near = np.any((abs(values)<floor*peak)&(scale>1.e-3*peak),axis=-1)
        near[hold] = False
        near[common] = False
        extra = int(np.count_nonzero(near))
        failed |= extra>0
    elif failed:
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
    if plan.surface:
        if band_tolerance is not None:
            info['band_absolute_limit_over_peak'] = limit
        info.update(monostatic=plan.monostatic,common_angles=int(common.sum()),
                    unchecked_nulls=extra,direct_nulls=0)
        if failed:
            return None,info
    return plan.flatten(values),info


def surface_plan(grid,mesh,sym,k,looks,mono):
    """Plan on mesh coordinates rotated into the world look frame.

    The translation phase is applied later to the requested directions.
    Compare the true number of independent directions after folding.
    """
    from .symmetry import fold_looks
    az,el,local = grid
    points = mesh.points if local is None else mesh.points@local.axes.T
    cut = make(az,el,points,k,surface=True,monostatic=mono)
    if cut is None:
        return None,None
    d,e = cut.samples()
    if mono:
        if local is not None:
            d,e = local.apply(d,e)
        d = fold_looks(sym,k,d,e)[0]
    if len(d)>=.72*looks:
        return None,None
    return cut,dict(requested=len(az)*len(el),independent_direct=looks,
                    estimated_looks=len(d),samples_per_cut=cut.count,
                    axis='azimuth' if cut.azimuth else 'elevation')
