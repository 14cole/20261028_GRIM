"""P1 Galerkin scalar-layer rank screen for 2D high-frequency butterfly research.

Rank indices minimize the discarded Frobenius tail at a fixed tolerance. The
observer segments and source segments form two disjoint non-straight chains.
This diagnoses compressibility. It neither forms a butterfly nor solves.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from scipy.special import j0, y0
from scipy.linalg import svdvals
from numpy.polynomial.legendre import leggauss

def curves(n,rotated=False):
    t=np.linspace(-1,1,n+1)
    o=np.column_stack([.8*t,.03*t*t+.05*np.sin(2*np.pi*t)])
    s=np.column_stack([.75*t,.035*np.sin(3*np.pi*t+.3)])
    if rotated:
        s=np.column_stack([-s[:,1],s[:,0]])
        return o,s+np.array([2.15,1.15])
    return o,s+np.array([.14,2.15])

def moment_matrix(o,s,f,order):
    # Matrix from continuous piecewise-linear nodal functions, assembled from
    # each of the 2x2 local Galerkin contributions of every separated pair.
    n,m=len(o)-1,len(s)-1
    k=2*np.pi*f*1e9/299792458
    t,w=leggauss(order); t,w=(t+1)/2,w/2
    shape=np.column_stack([1-t,t])
    do,ds=np.diff(o,axis=0),np.diff(s,axis=0)
    lo,ls=np.linalg.norm(do,axis=1),np.linalg.norm(ds,axis=1)
    area=lo[:,None]*ls
    mat=np.zeros((n+1,m+1),complex)
    for i,x in enumerate(t):
        p=o[:-1]+x*do
        for j,y in enumerate(t):
            q=s[:-1]+y*ds
            r=np.hypot(p[:,0,None]-q[None,:,0],p[:,1,None]-q[None,:,1])
            kr=k*r
            Green=.25*(y0(kr)+1j*j0(kr))
            part=area*w[i]*w[j]*Green
            for a in range(2):
                for b in range(2):
                    mat[a:a+n,b:b+m]+=part*(shape[i,a]*shape[j,b])
    return mat

def rank(m,tol):
    s=svdvals(m,check_finite=False)
    tail=np.r_[np.cumsum(s[::-1]**2)[::-1],0]
    return int(np.flatnonzero(tail <= (tol*np.linalg.norm(s))**2)[0])

def run(n,order=6,tol=1e-12):
    data={}
    for label,rot in [('parallel_curves',False),('quarter_turn',True)]:
        o,s=curves(n,rot)
        for f in (2.,5.,10.,15.):
            m=moment_matrix(o,s,f,order)
            # One nodal unknown counted once; dropping a single end node yields
            # powers-of-two partitions and has negligible effect on the diagnosis.
            m=m[:-1,:-1]
            records=[]; depth=int(np.log2(n//16))
            for level in range(depth+1):
                rp,cp=2**level,2**(depth-level)
                r=[rank(m[i*n//rp:(i+1)*n//rp, j*n//cp:(j+1)*n//cp],tol)
                   for i in range(rp) for j in range(cp)]
                records.append(dict(row_parts=rp,col_parts=cp,minimum=min(r),median=float(np.median(r)),maximum=max(r)))
            case=dict(frequency_GHz=f,whole_rank=rank(m,tol),levels=records)
            if f==15:
                chk=moment_matrix(o,s,f,order+2)[:-1,:-1]
                case["quadrature_relative_Frobenius"]=float(np.linalg.norm(m-chk)/np.linalg.norm(chk))
                case["rank_higher_rule"]=rank(chk,tol)
            data[f'{label}_{f:g}']=case
    return data

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--panels',type=int,default=512)
    p.add_argument('--out',type=Path,default=Path('butterfly.json'))
    a=p.parse_args()
    data=run(a.panels)
    a.out.write_text(json.dumps(data,indent=2)+'\n')
    for case,d in data.items():
        print(case,d['whole_rank'],[r['maximum'] for r in d['levels']],d.get('quadrature_relative_Frobenius'))
