"""Dense Galerkin audit on short surfaces with and without a cylinder."""
import sys
import numpy as np
import pandas as pd
from field import HERE,whole,stream,matrix

def direct(p,i,k,r):
    L=p.shape[1]
    h=2*L-1
    b=whole.matrix(p[0],i[0],p,i,k,(r,4,6))
    a=b[:h].reshape(h,96,h).copy()
    a[:len(b)-h]+=np.roll(b[h:].reshape(-1,96,h),-1,axis=1)
    z=np.fft.fft(a,axis=1)[:,-6]
    z[:L]*=1j*np.exp(1j*np.pi*6/96)
    z[:,:L]*=-1j*np.exp(-1j*np.pi*6/96)
    return z

def run(lib,path):
    whole.library(path)
    rows=[]
    for base in ['compact','tube']:
        if base=='compact':
            p,i=stream.make(2,2,2,True)[:2]
            lo=hi=0
        else:
            z=np.linspace(.254,.282,9)
            line=np.column_stack([np.r_[0.,.075,np.full(9,.1016),.101,.099,0.],
                                  np.r_[0.,0.,z,.286,.29,.30]])
            p,i=stream.mesh.strip(line,96,10.125)
            lo,hi=2,10
        p=np.ascontiguousarray(p)
        for n in range(2,6):
            k=2*np.pi*10/.299792458
            v=matrix(lib,p,lo,hi,k,[n,4,6])
            b=direct(p,i,k,n)
            rows.append(dict(shape=base,L=len(p[0]),far=n,relative=whole.relative(v,b),
                         entry_max=abs(v-b).max(),symmetry=whole.relative(v,v.T)))
    out=pd.DataFrame(rows)
    out.to_csv(HERE/'audit.csv',index=False)
    print(out.to_string(index=False))
    assert max(out.relative)<2.e-11
if __name__=='__main__':run(*sys.argv[1:])
