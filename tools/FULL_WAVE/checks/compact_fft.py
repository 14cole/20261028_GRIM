"""Independent prototype for an octant of the nonperiodic volume propagator."""
import ctypes as ct
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.fft import dct,dst,fft,ifft,next_fast_len

from fullwave.octant import ODD,positive,reflect
from fullwave.topology import check
from fullwave.volume import kernel


@lru_cache(maxsize=1)
def library():
    lib = ct.CDLL(str(Path('scratch/compact_fft.so').resolve()))
    lib.fw_octant.argtypes = [ct.c_int]*4+[ct.c_void_p]*2
    lib.fw_octant.restype = ct.c_int
    return lib


def transform(a,shape,rule,cancel):
    for axis,p in enumerate(shape):
        check(cancel)
        h = p//2+1
        if p==1:
            continue
        for i,component in enumerate(a):
            x = component.swapaxes(axis,-1)
            odd = i in ODD[axis]
            if p%2==0 and rule=='trig':
                # The endpoints are zero for the odd components.
                if odd:
                    x[...,0] = x[...,-1] = 0.
                    if h>2:
                        x[...,1:-1] = -1j*dst(x[...,1:-1],type=1,overwrite_x=True)
                else:
                    x[:] = dct(x,type=1,overwrite_x=True)
                continue
            reflect(x,p,odd)
    return a


class Compact:
    rule = 'trig'
    workers = 1

    def __init__(self,shape,kd,active,magnetic,cancel=None):
        self.grid = tuple(shape)
        self.shape = tuple(next_fast_len(2*s-1) for s in shape)
        self.components = 6 if magnetic else 3
        self.index = tuple(np.asarray(active).T)
        self.cancel = cancel
        spec,self.self_term = positive(self.shape,self.grid,kd,magnetic,cancel,kernel)
        self.spectrum = transform(spec,self.shape,self.rule,cancel)

    def apply(self,u):
        _,y,z = self.grid
        data = np.zeros((self.components,*self.shape),complex)
        data[(slice(None),*self.index)] = u.T
        for block,axis in ((data[:,:,:y,:z],1),(data[:,:,:,:z],2),(data,3)):
            check(self.cancel)
            block[:] = fft(block,axis=axis,workers=self.workers,overwrite_x=True)
        check(self.cancel)
        if library().fw_octant(*self.shape,self.components,self.spectrum.ctypes.data,data.ctypes.data):
            raise ValueError('Reflected product failed')
        for block,axis in ((data,3),(data[:,:,:,:z],2),(data[:,:,:y,:z],1)):
            check(self.cancel)
            block[:] = ifft(block,axis=axis,workers=self.workers,overwrite_x=True)
        return data[(slice(None),*self.index)].T


class Expanded(Compact):
    rule = 'extend'
