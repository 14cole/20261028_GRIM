"""Historical dense circulant application, for exact replay comparisons."""
import math
import numpy as np
from scipy.fft import fftn,ifftn,next_fast_len

from fullwave.volume import kernel
from fullwave.topology import check


class Convolution:
    """Block Toeplitz dyad with a circulant embedding and no periodic images."""
    def __init__(self, shape, kd, active, magnetic, cancel=None):
        self.shape = tuple(next_fast_len(2*s-1) for s in shape)
        self.components = 6 if magnetic else 3
        self.index = tuple(np.asarray(active).T)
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
        self.spectrum = fftn(a,axes=(1,2,3),overwrite_x=True)

    def apply(self, u):
        data = np.zeros((self.components,*self.shape),complex)
        data[(slice(None),*self.index)] = u.T
        freq = fftn(data,axes=(1,2,3),overwrite_x=True)
        out = np.empty_like(freq)
        s = self.spectrum
        for base in range(0,self.components,3):
            for i in range(3):
                j,k = (i+1)%3,(i+2)%3
                a = s[i]*freq[base+i]+s[3+i]*freq[base+j]+s[3+k]*freq[base+k]
                if self.components==6:
                    a += (1 if base==0 else -1)*(s[6+j]*freq[3-base+k]-s[6+k]*freq[3-base+j])
                out[base+i] = a
        out = ifftn(out,axes=(1,2,3),overwrite_x=True)
        return out[(slice(None),*self.index)].T
