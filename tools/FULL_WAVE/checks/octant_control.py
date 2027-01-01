"""Full padded Fourier kernel and pruned FFT at 1d99f87."""
import math
import numpy as np
from scipy.fft import fft,ifft,fftn,next_fast_len
from fullwave.native import multiply_spectrum
from fullwave.topology import check
from fullwave.volume import kernel


class Convolution:
    """Block Toeplitz dyad with a circulant embedding and no periodic images."""
    def __init__(self, shape, kd, active, magnetic, cancel=None):
        self.shape = tuple(next_fast_len(2*s-1) for s in shape)
        self.components = 6 if magnetic else 3
        self.index = tuple(np.asarray(active).T)
        self.cancel = cancel
        self.grid = tuple(shape)
        coords = [np.rint(np.fft.fftfreq(s)*s) for s in self.shape]
        n = math.prod(self.shape)
        self.spectrum = np.empty((9 if magnetic else 6,n),complex)
        for start in range(0, n, 50000):
            check(cancel)
            end = min(n, start+50000)
            indices = np.unravel_index(np.arange(start,end),self.shape)
            x = np.column_stack([c[index] for c,index in zip(coords,indices)])
            t,c = kernel(x,kd)
            if start==0:
                self.self_term = t[0,0,0]
            spec = self.spectrum[:,start:end]
            spec[:6] = t[:,(0,1,2,0,1,2),(0,1,2,1,2,0)].T
            if magnetic:
                spec[6:] = c.T
        a = self.spectrum.reshape((-1,*self.shape))
        self.spectrum = np.ascontiguousarray(fftn(a,axes=(1,2,3),overwrite_x=True))

    def apply(self, u):
        # Only the unpadded y and z ranges are occupied when transforming
        # x. After the y transform all z padding is still zero. Reverse
        # this order to avoid producing values outside the requested box.
        check(self.cancel)
        _,y,z = self.grid
        data = np.zeros((self.components,*self.shape),complex)
        data[(slice(None),*self.index)] = u.T
        for block,axis in ((data[:,:,:y,:z],1),(data[:,:,:,:z],2),(data,3)):
            check(self.cancel)
            block[:] = fft(block,axis=axis,overwrite_x=True)
        check(self.cancel)
        multiply_spectrum(self.spectrum,data)
        for block,axis in ((data,3),(data[:,:,:,:z],2),(data[:,:,:y,:z],1)):
            check(self.cancel)
            block[:] = ifft(block,axis=axis,overwrite_x=True)
        return data[(slice(None),*self.index)].T
