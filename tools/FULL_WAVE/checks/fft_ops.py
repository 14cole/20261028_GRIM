"""Prune transforms along all-zero grid lines. Test fused and unfused spectra."""
import ctypes as ct
from functools import lru_cache
from pathlib import Path
from time import process_time

import numpy as np
from scipy.fft import fft,ifft,fftn,ifftn

from .fft_control import Convolution

MODES = ('whole','fused','x','z','xplain','zplain','copy')


@lru_cache(maxsize=1)
def product():
    lib = ct.CDLL(str(Path('scratch/fft_product.so').resolve()))
    kernel = lib.fw_spectrum
    kernel.argtypes = [ct.c_int,ct.c_int,ct.c_void_p,ct.c_void_p]
    kernel.restype = ct.c_int
    return kernel


def mixed(s,freq):
    components = freq.shape[0]
    out = np.empty_like(freq)
    for base in range(0,components,3):
        for i in range(3):
            j,k = (i+1)%3,(i+2)%3
            a = s[i]*freq[base+i]+s[3+i]*freq[base+j]+s[3+k]*freq[base+k]
            if components==6:
                a += (1 if base==0 else -1)*(s[6+j]*freq[3-base+k]-s[6+k]*freq[3-base+j])
            out[base+i] = a
    return out


def variant(mode,threads,times):
    if mode in TILES:
        return tile(mode,threads,times)
    if mode not in MODES:
        raise ValueError(mode)
    fused = mode not in ('whole','xplain','zplain')
    method = product() if fused else None
    times.update(product_cpu=0.,scatter_cpu=0.,gather_cpu=0.)
    class Trial(Convolution):
        def __init__(self,shape,kd,active,magnetic,cancel=None):
            super().__init__(shape,kd,active,magnetic,cancel)
            self.empty = shape
            self.strips = []
            self.order = (1,2,3) if mode.startswith('x') else (3,2,1)
            occupied = [slice(None)]+[slice(0,q) for q in shape]
            for axis in self.order:
                occupied[axis] = slice(None)
                self.strips.append((tuple(occupied),axis))
            self.spectrum = np.ascontiguousarray(self.spectrum)
            self.dst = (slice(None),*self.index)
            self.args = dict(overwrite_x=True,workers=threads)

        def apply(self,u):
            start = process_time()
            grow = mode=='copy'
            data = np.zeros((self.components,*(self.empty if grow else self.shape)),complex)
            data[self.dst] = u.T
            times['scatter_cpu'] += process_time()-start
            if mode in ('whole','fused'):
                data = fftn(data,axes=(1,2,3),**self.args)
            elif grow:
                for axis in self.order:
                    data = fft(data,n=self.shape[axis-1],axis=axis,**self.args)
            else:
                for sl,axis in self.strips:
                    section = data[sl]
                    tmp = fft(section,axis=axis,**self.args)
                    if not np.shares_memory(tmp,section):
                        section[:] = tmp
            start = process_time()
            if fused:
                assert data.flags.c_contiguous and data.dtype==self.spectrum.dtype==np.complex128
                if method(self.spectrum[0].size,self.components,self.spectrum.ctypes.data,data.ctypes.data):
                    raise ValueError('Frequency product failed')
            else:
                data = mixed(self.spectrum,data)
            times['product_cpu'] += process_time()-start
            if mode in ('whole','fused'):
                data = ifftn(data,axes=(1,2,3),**self.args)
            else:
                for sl,axis in reversed(self.strips):
                    section = data[sl]
                    tmp = ifft(section,axis=axis,**self.args)
                    if not np.shares_memory(tmp,section):
                        section[:] = tmp
            start = process_time()
            answer = data[self.dst].T
            times['gather_cpu'] += process_time()-start
            return answer

    return Trial


TILES = ('tile8','tile32','tile128','tile512','thin8','thin32','thin128')


@lru_cache(maxsize=1)
def kernel_strip():
    lib = ct.CDLL(str(Path('scratch/fft_strip.so').resolve()))
    f = lib.fw_spectrum_strip
    f.argtypes = [ct.c_int,ct.c_int,ct.c_int,ct.c_void_p,ct.c_void_p]
    f.restype = ct.c_int
    return f


def tile(mode,threads,times):
    method = kernel_strip()
    times.update(product_cpu=0.,scatter_cpu=0.,gather_cpu=0.)
    class Tiled(Convolution):
        def __init__(self,shape,kd,active,magnetic,cancel=None):
            super().__init__(shape,kd,active,magnetic,cancel)
            self.empty = shape
            self.spectrum = np.ascontiguousarray(self.spectrum)
            self.dst = (slice(None),*self.index)
            self.args = dict(overwrite_x=True,workers=threads)
            self.chunk = max(1,1024*int(mode[4:])//self.shape[2])
            self.copy = mode.startswith('thin')

        def apply(self,u):
            start = process_time()
            x,y,z = self.empty
            nx,ny,nz = self.shape
            c = self.components
            data = np.zeros((c,x if self.copy else nx,y if self.copy else ny,z),complex)
            data[self.dst] = u.T
            times['scatter_cpu'] += process_time()-start
            if self.copy:
                data = fft(data,n=nx,axis=1,**self.args)
                data = fft(data,n=ny,axis=2,**self.args)
            else:
                part = data[:,:,:y]
                part[:] = fft(part,axis=1,**self.args)
                del part
                data = fft(data,axis=2,**self.args)
            assert data.flags.c_contiguous
            grid = data.reshape(c,nx*ny,z)
            ptr = self.spectrum.ctypes.data
            for j in range(0,nx*ny,self.chunk):
                piece = grid[:,j:j+self.chunk]
                plane = fft(piece,n=nz,axis=2,**self.args)
                # The spectrum is contiguous in yz. Preserve its original
                # plane pitch and use a separate short pitch for these RHS.
                assert plane.flags.c_contiguous
                start = process_time()
                if method(plane[0].size,nx*ny*nz,c,ptr+j*nz*16,plane.ctypes.data):
                    raise ValueError('Strip multiplication failed')
                times['product_cpu'] += process_time()-start
                piece[:] = ifft(plane,axis=2,**self.args)[:,:,:z]
                del plane
            values = ifft(data,axis=2,**self.args)[:,:,:y]
            values = ifft(values,axis=1,**self.args)
            start = process_time()
            out = values[self.dst].T
            times['gather_cpu'] += process_time()-start
            return out
    return Tiled
