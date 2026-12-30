"""Check symmetric assembly on real end, taper, cylinder and tip panels."""
import ctypes
import sys
import numpy as np
import pandas as pd
from solve import HERE,whole

def graded(p):
    l=np.linalg.norm(p[:,0]-p[:,1],axis=-1)
    r=np.linalg.norm(p[:,3]-p[:,2],axis=-1)
    t=np.linalg.norm((p[:,2]+p[:,3]-p[:,0]-p[:,1])/2,axis=-1)
    return (np.minimum(l,r)<1.e-10)|(np.maximum(l,r)<.6*t)

def run(path):
    whole.library(path)
    k=ctypes.CDLL(str(path)+'/panels.so').mirrored
    k.argtypes=whole.kernel.argtypes
    k.restype=None
    original=whole.kernel
    data=[]
    for n in (20,32):
        x,i,*_=whole.make(n,96)
        L=len(x[0])
        # Reuse contiguous labels for a short test including end points, with
        # the same labels on each route. No sample current solve is attempted.
        take=[0,1,2,n//2,n//2+1,n,n+1,L//2,L//2+1,L-60,L-40,L-25,L-24,L-5,L-3,L-2,L-1]
        x=x[:,take]
        _,ix=whole.strip(np.ones((len(take)+1,2)),96,0.)
        active=graded(x[0])
        assert active[0] and active[-1] and not active[len(take)//2]
        def matrix(order,mirror=False,regular=False):
            whole.kernel=k if mirror else original
            IDs=ix.copy()
            if regular:IDs[:,active]=0
            return whole.matrix(x[0],IDs[0],x,IDs,2*np.pi*10/.299792458,(order,4,6))
        for f in [1,2,3,4,5]:
            if f==1:
                # Far order 3 only if either panel is graded.
                a=matrix(3)
                change=matrix(2,regular=True)-matrix(3,regular=True)
                a[:change.shape[0],:change.shape[1]]+=change
            else:a=matrix(f)
            b=matrix(f,mirror=True)
            err=whole.relative(a,b)
            assert err<1.e-11
            data.append(dict(n=n,trial=f,rows=len(take),graded=active.sum(),relative=err,maximum=abs(a-b).max()))
    pd.DataFrame(data).to_csv(HERE/'audit.csv',index=False)

if __name__=='__main__':run(sys.argv[1])
