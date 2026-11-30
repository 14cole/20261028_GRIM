"""Closed PEC rectangle, scalar Dirichlet, moderate-frequency transfer check."""
import json,sys,time,resource
from pathlib import Path
import numpy as np
from scipy import linalg,special
from scipy.fft import idct
from numpy.polynomial.chebyshev import chebvander
from methods import nodes

def physical(tau,grading):
    z=tau/np.pi
    denom=z**grading+(1-z)**grading
    t=np.pi*(z**grading/denom)
    jac=grading*(z*(1-z))**(grading-1)/denom**2
    return t,jac

def self_block(k,ct,st,g):
    tc,jc=physical(ct,g);ts,js=physical(st,g)
    dx=2*np.abs(np.sin((tc[:,None]+ts)/2)*np.sin((tc[:,None]-ts)/2))
    delta=2*np.abs(np.sin((ct[:,None]+st)/2)*np.sin((ct[:,None]-st)/2))
    zero=dx==0
    arg=k*np.where(zero,1,dx)
    j0=special.j0(arg)
    smooth=.25j*j0-.25*special.y0(arg)+j0*np.log(np.where(zero,1,delta))/(2*np.pi)
    if np.any(zero):
        ratio=np.sin(tc)*jc/np.sin(ct)
        smooth[zero]=(.25j-(np.euler_gamma+np.log(k*ratio/2))/(2*np.pi))[np.where(zero)[0]]
        j0[zero]=1.0
    n=len(st)
    m=np.arange(n)
    c=np.cos(ct[:,None]*m)
    c[:,0]=-np.log(2)
    c[:,1:]/=-m[None,1:]
    w=2*np.pi*idct(c,type=2,axis=1)
    return np.pi/n*smooth - w*j0/(2*np.pi)

def solve(cfg, out):
    start=time.perf_counter()
    s=json.loads(Path(cfg).read_text())
    k=s['k'];g=s['grade']
    corners=np.asarray(s['vertices'])
    edges=np.roll(corners,-1,axis=0)-corners
    half=np.linalg.norm(edges,axis=1)/2
    tangent=edges/(2*half[:,None])
    norm=np.column_stack((tangent[:,1],-tangent[:,0])) # counterclockwise
    middle=corners+edges/2
    # Here local coordinate runs backwards along each directed edge, preserving the geometry.
    def points(j,tau):return middle[j]+half[j]*np.cos(physical(tau,g)[0])[:,None]*tangent[j]
    angles=np.deg2rad(np.arange(180.))
    d=np.stack((np.cos(angles),np.sin(angles)))
    ti=[nodes(int(np.ceil(s['qfactor']*k*h))+s['margin']) for h in half]
    degree=s.get('degree',15)
    tc=[nodes(6*(degree+1))]*4 if s['method']=='hna' else ti
    inc=lambda j,tt:np.exp(1j*k*(points(j,tt)@d))
    mat=[]
    for i in range(4):
        row=[]
        for j in range(4):
            if i==j:
                block=self_block(k*half[j],tc[i],ti[j],g)
            else:
                delta=points(i,tc[i])[:,None,:]-points(j,ti[j])[None,:,:]
                arg=k*np.linalg.norm(delta,axis=2)
                block=np.pi/len(ti[j])*(-.25*special.y0(arg)+.25j*special.j0(arg))
            row.append(half[j]*block)
        mat.append(row)
    a=np.block(mat);del mat
    rhs=-np.vstack([inc(j,tc[j]) for j in range(4)])
    if s['method']=='hna':
        generators=[];po=[]
        for j in range(4):
            t,jac=physical(ti[j],g)
            x=np.cos(t)
            bases=[]
            for sign in (1,-1):
                u=(1+sign*x)/2
                expo=1/6 # exterior wedge angle 3pi/2, normal density exponent -1/3
                pol=chebvander(2*np.log1p(k*half[j]*u)/np.log1p(k*half[j])-1,degree)
                bases.append((jac * u**expo * (1-u)**0.5 * np.exp(1j*sign*k*half[j]*x))[:,None]*pol)
            generators.append(np.hstack(bases))
            po.append(2j*k*np.maximum(0,-norm[j]@d)*(jac*np.sin(t))[:,None]*inc(j,ti[j]))
        b=linalg.block_diag(*generators)
        po=np.vstack(po)
        reduced=a@b
        coeff,_,rank,sv=linalg.lstsq(reduced,rhs-a@po,cond=1e-12,lapack_driver='gelsd')
        den=po+b@coeff
        size=reduced.shape[1];cond=sv[0]/sv[-1]
    else:
        den=linalg.solve(a,rhs)
        size=a.shape[1];rank=size;cond=None
    f=np.zeros(180,complex)
    parts=np.split(den,np.cumsum(list(map(len,ti)))[:-1])
    for j,sig in enumerate(parts):
        f+=half[j]*np.pi/len(ti[j])*np.sum(sig*inc(j,ti[j]),axis=0)
    np.savez_compressed(out.with_suffix('.npz'),field=f,angles_rad=angles)
    elapsed=time.perf_counter()-start
    data={**s,'dofs':size,'rank':int(rank),'condition':cond,'geometry_read_to_field_export_s':elapsed,
          'peak_rss_MiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024}
    out.with_suffix('.json').write_text(json.dumps(data,indent=2)+'\n')
if __name__=='__main__':solve(sys.argv[1],Path(sys.argv[2]))
