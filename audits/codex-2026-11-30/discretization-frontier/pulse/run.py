"""Closed PEC physical trace equations with one constant unknown per straight panel and midpoint tests."""
import argparse
import json
from pathlib import Path
import resource
import time
import numpy as np
from numpy.polynomial.legendre import leggauss
from scipy import linalg,special
from scipy.linalg.lapack import zgecon


def read_edges(file):
    edges=[]
    for line in file.read_text().splitlines():
        tokens=line.strip().split()
        if len(tokens)==4:
            try:
                row=np.array([float(x) for x in tokens])
            except ValueError:
                continue
            edges.append(row.reshape(2,2))
    edges=np.array(edges)
    assert np.array_equal(edges[:,1],np.roll(edges[:,0],-1,axis=0))
    verts=edges[:,0]
    if np.sum(verts[:,0]*np.roll(verts[:,1],-1)-verts[:,1]*np.roll(verts[:,0],-1))<0:
        verts=verts[::-1]
    return verts


def panels(verts,n,graded):
    u=np.arange(n+1)/n
    if graded:
        u=np.where(u<=.5,2*u**2,1-2*(1-u)**2)
    coords=verts[:,None,:]+(np.roll(verts,-1,axis=0)-verts)[:,None,:]*u[None,:,None]
    start,end=coords[:,:-1].reshape(-1,2),coords[:,1:].reshape(-1,2)
    d=end-start
    length=np.linalg.norm(d,axis=1)
    return (start+end)/2,d,length,np.column_stack([d[:,1],-d[:,0]])/length[:,None]


def layer_sum(r,w,h,k):
    kr=k*r
    H0=special.j0(kr)-1j*special.y0(kr)
    H1=special.j1(kr)-1j*special.y1(kr)
    return -.25j*np.sum(H0*w,axis=-1),-.25j*k*h*np.sum(H1*w/r,axis=-1)


def build(z,d,length,normal,k,farq,nearq):
    size=len(length)
    S=np.empty((size,size),complex)
    K=np.empty_like(S)
    u,wu=leggauss(farq)
    u,wu=u*.5,wu*.5
    v,wv=leggauss(nearq)
    v,wv=(1+v)*.5,wv*.5
    for j in range(size):
        diff=z-z[j]
        own=length[j]
        along=diff@d[j]/own**2
        height=diff@normal[j]
        along[j]=height[j]=0.
        base=along.clip(-.5,.5)
        near=np.hypot(own*(along-base),height)<=1.1*own
        far=~near
        rr=np.hypot(own*(along[far,None]-u),height[far,None])
        S[far,j],K[far,j]=layer_sum(rr,wu*own,height[far],k)
        base=base[near,None]
        left=base+.5
        right=.5-base
        offset=np.concatenate([-left*v**4,right*v**4],axis=1)
        w=own*np.concatenate([left*(4*v**3*wv),right*(4*v**3*wv)],axis=1)
        rr=np.hypot(own*((along[near,None]-base)-offset),height[near,None])
        rr[w==0]=1.
        S[near,j],K[near,j]=layer_sum(rr,w,height[near],k)
    return S,K


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('case',choices=['square','L'])
    p.add_argument('freq')
    p.add_argument('n',type=int,help='panels per literal edge')
    p.add_argument('rule',choices=['uniform','graded'])
    p.add_argument('--quad',type=int,default=6,help='far Gauss order, near uses four times this')
    p.add_argument('--suffix',default='')
    a=p.parse_args(); root=Path(__file__).resolve().parent
    out=root/'runs'/f'{a.case}-{a.freq}-{a.rule}-{a.n}{a.suffix}'
    t=time.perf_counter()
    verts=read_edges(root/'fixtures'/(a.case+'.geo'))
    scales={'mode':1., 'mode-up1pc':1.01, 'mode-up01pc':1.001, 'mode-down01pc':.999}
    f=299792458/2/.1*np.sqrt(2)*scales[a.freq] if a.freq in scales else float(a.freq)*1e9
    k=2*np.pi*f/299792458.
    angle=np.arange(0,360,2)
    directions=np.array([np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))])
    z,d,L,normal=panels(verts,a.n,a.rule=='graded')
    inc=np.exp(1j*k*(z@directions))
    projection=L[:,None]*np.sinc((k/(2*np.pi))*d@directions)*inc
    S,K=build(z,d,L,normal,k,a.quad,4*a.quad)
    assembly=time.perf_counter()-t
    data={'angles':angle}
    diagnostics={}
    for pol in ('TE','TM'):
        A=.5*np.eye(len(K))-K if pol=='TE' else k*S
        LU=linalg.lu_factor(A,check_finite=False)
        cond,info=zgecon(LU[0],np.linalg.norm(A,1))
        assert info==0
        sol=linalg.lu_solve(LU,inc,check_finite=False)
        rel=np.max(np.linalg.norm(A@sol-inc,axis=0)/np.linalg.norm(inc,axis=0))
        aux=-1j*k*(normal@directions)*sol if pol=='TE' else k*sol
        data[pol]=np.sum(projection*aux,axis=0)
        diagnostics[pol]={'cond_1_est':1/cond,'residual_max':rel,'max_abs_trace_scaled':float(np.abs(sol).max())}
    np.savez_compressed(out.with_suffix('.npz'),**data)
    rec={'case':a.case,'frequency_ghz':f*1e-9,'rule':a.rule,'panels_per_edge':a.n,
         'unknowns_per_polarization':len(z),'far_gauss_order':a.quad,'near_gauss_order':4*a.quad,
         'diagnostics':diagnostics,'assembly_including_read_s':assembly,'file_to_output_s':time.perf_counter()-t,
         'peak_process_mib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024}
    out.with_suffix('.json').write_text(json.dumps(rec,indent=2)+'\n')
    print(out.name,len(z),round(rec['file_to_output_s'],3),flush=True)


if __name__=='__main__':
    main()
