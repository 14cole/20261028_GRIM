"""Replay the same mesh with reflected disjoint-pair integrals and save mode sums."""
import ctypes
import sys
import numpy as np
from solve import whole,run,HERE

def start(path,n,rule):
    fft,solve,load=whole.fft,whole.solve,whole.library
    modes=[]
    rhs=[]
    def library(folder):
        load(folder)
        k=ctypes.CDLL(str(folder)+'/panels.so').mirrored
        k.argtypes=whole.kernel.argtypes
        k.restype=None
        whole.kernel=k
    def transform(x,axis,overwrite_x):
        v=fft(x,axis=axis,overwrite_x=overwrite_x)
        if axis==0:
            rhs.append(v)
        return v
    def decompose(z,b,diag):
        x=solve(z,b,diag)
        m=len(modes)
        assert len(rhs)==1 and np.array_equal(b,rhs[0][m])
        modes.append(-np.einsum('ij,ij->j',rhs[0][-m],x)/(96*4*np.pi))
        return x
    whole.fft=transform
    whole.solve=decompose
    whole.library=library
    run(path,n,rule,'mirror',modes)
if __name__=='__main__':
    start(sys.argv[1],int(sys.argv[2]),sys.argv[3])
