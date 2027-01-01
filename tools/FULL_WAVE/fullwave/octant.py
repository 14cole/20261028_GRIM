"""Nonnegative Fourier coefficients for a cubically sampled Green tensor."""
import math

import numpy as np
from scipy.fft import fft

from .topology import check


# Entries are xx, yy, zz, xy, yz, zx and three curl components.
# Each tuple selects the components odd in that coordinate.
ODD = ((3,5,6),(3,4,7),(4,5,8))


def positive(shape,grid,kd,magnetic,cancel,kernel):
    """Discard all spatial separations unreachable in the physical box."""
    part = tuple(n//2+1 for n in shape)
    spec = np.zeros((9 if magnetic else 6,*part),complex)
    for start in range(0,math.prod(grid),50000):
        check(cancel)
        end = min(math.prod(grid),start+50000)
        index = np.unravel_index(np.arange(start,end),grid)
        x = np.column_stack(index).astype(float)
        d,c = kernel(x,kd)
        if start==0:
            term = d[0,0,0]
        y = d[:,(0,1,2,0,1,2),(0,1,2,1,2,0)]
        # Enforce exact zeros on fixed planes, including any tiny
        # remainder of an odd cubature sum at zero separation.
        for axis,(i,j,_) in enumerate(ODD):
            zero = x[:,axis]==0
            y[zero,i] = y[zero,j] = 0.
        spec[(slice(6),*index)] = y.T
        if magnetic:
            c[x==0] = 0.
            spec[(slice(6,None),*index)] = c.T
    return spec,term


def reflect(x,p,odd):
    """One in-place axis transform, with just that axis reflected in work space."""
    if p==1:
        return
    h = p//2+1
    extended = np.empty((*x.shape[:-1],p),complex)
    extended[...,:h] = x
    # For odd transform lengths the last nonnegative index has a
    # partner too. For even lengths it is the Nyquist index.
    extended[...,h:] = x[...,p-h:0:-1]
    if odd:
        extended[...,h:] *= -1.
    x[:] = fft(extended,axis=-1,overwrite_x=True)[...,:h]
    if odd:
        x[...,0] = 0.
        if p%2==0:
            x[...,-1] = 0.


def spectrum(shape,grid,kd,magnetic,cancel,kernel):
    """Retain one octant at every stage. No symmetry of the material is needed."""
    spec,term = positive(shape,grid,kd,magnetic,cancel,kernel)
    for axis,p in enumerate(shape):
        for i,a in enumerate(spec):
            check(cancel)
            reflect(a.swapaxes(axis,-1),p,i in ODD[axis])
    return spec,term
