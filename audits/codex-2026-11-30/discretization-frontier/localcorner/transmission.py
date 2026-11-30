"""Recursive corner compression of a coupled two-trace Helmholtz transmission system."""
import argparse
import json
import resource
import time
from pathlib import Path
import numpy as np
from scipy import linalg, special
from scipy.interpolate import BarycentricInterpolator
from experiment import (coarse_grid, sample, split, subdivide, ghost,
                        file_text, vertices, read_literal_pec)

EPS, MU = 3.1-0.17j, 1.2-0.055j


class Transmission:
    def __init__(self, q, ghz, near_order, eps, mu):
        g,w=np.polynomial.legendre.leggauss(q)
        self.nodes=(1+g)/2
        self.weights=w/2
        self.basis=BarycentricInterpolator(self.nodes,np.eye(q))
        g,w=np.polynomial.legendre.leggauss(near_order)
        self.qu=(1+g)/2;self.qw=w/2
        self.q=q
        self.k=2*np.pi*ghz*1e9/299792458.
        self.k1=self.k*np.sqrt(eps*mu)
        self.alphas=(mu,eps)
        Z=np.zeros((q,q))
        H=self.basis((1+self.nodes)/2);L=self.basis(self.nodes/2)
        self.P=np.kron(np.block([[H,Z],[Z,H],[L,Z],[Z,L]]),np.eye(2))

    def grid(self,panels):
        return sample(panels,self.nodes,self.weights)

    def kernels(self,r,ux,uy,nxy):
        # ux=(x-y).n_x/r and uy=(x-y).n_y/r. The physical hypersingular
        # principal part is identical at both wavenumbers and cancels exactly.
        k,t=self.k,self.k1
        G0=-.25j*special.hankel2(0,k*r)
        G1=-.25j*special.hankel2(0,t*r)
        b0=.25j*k*special.hankel2(1,k*r)/r
        b1=.25j*t*special.hankel2(1,t*r)/r
        db=b1-b0
        small=np.maximum(k,abs(t))*r<.02
        if np.any(small):
            # Asymptotic expansion of d_r(G1-G0)/r through O(r^2 log r).
            # Subtracting raw Hankel functions loses the finite difference
            # beneath their common -1/(2 pi r^2) term on deep dyadic levels.
            rr=r[small]
            def regular(k):
                h=np.log(k*rr/2)+np.euler_gamma
                return k*k*((h-.5)/(4*np.pi)+.125j) + k**4*rr**2*((2.5-2*h)/(64*np.pi)-1j/64)
            db[small]=regular(t)-regular(k)
        hyp=(t*t*G1-k*k*G0+2*db)*ux*uy-db*nxy
        return [-db*r*uy,G0,G1,hyp,b0*r*ux,b1*r*ux]

    def ops(self,panels):
        x,nx,_,_=self.grid(panels)
        q=self.q
        M=[np.empty((2*len(x),2*len(x)),complex) for _ in self.alphas]
        for j,(src,end,ny,_) in enumerate(panels):
            dx=end-src
            L=np.linalg.norm(dx)
            tan=dx/L
            pos=x-src
            along=pos@tan/L
            signed=pos@ny
            rows=np.arange(q*j,q*(j+1))
            along[rows]=self.nodes
            signed[rows]=0
            centre=np.clip(along,0,1)
            close=np.hypot((along-centre)*L,signed)<.9*L
            cols=np.arange(2*j*q,2*(j+1)*q,2)
            for rows,near in [(np.flatnonzero(close),True),(np.flatnonzero(~close),False)]:
                if not len(rows):continue
                if near:
                    c=centre[rows,None];frac=self.qu**4
                    s=np.concatenate([-c*frac,(1-c)*frac],axis=1)
                    B=self.basis((c+s).ravel()).reshape((*s.shape,q))
                    proj=(along[rows,None]-c-s)*L
                    w=L*np.concatenate((c*4*self.qu**3*self.qw,(1-c)*4*self.qu**3*self.qw),axis=1)
                else:
                    proj=(along[rows,None]-self.nodes)*L
                    w=L*self.weights
                sig=signed[rows,None]
                r=np.hypot(proj,sig)
                if near:r[w==0]=1.0
                nxy=(nx[rows]@ny)[:,None]
                ux=(proj*(nx[rows]@tan)[:,None]+sig*nxy)/r
                v=self.kernels(r,ux,sig/r,nxy)
                v=[np.einsum('ij,ijp->ip',w*item,B) if near else w*item for item in v]
                dd,s0,s1,hyp,kp0,kp1=v
                for mat,alpha in zip(M,self.alphas):
                    mat[np.ix_(2*rows,cols)]=dd
                    mat[np.ix_(2*rows,cols+1)]=self.k*(s0-alpha*s1)
                    mat[np.ix_(2*rows+1,cols)]=2*hyp/((1+alpha)*self.k)
                    mat[np.ix_(2*rows+1,cols+1)]=2*(kp0-alpha*kp1)/(1+alpha)
        return M

    def compress(self,patch,depth):
        q=self.q
        if depth==0:
            A=self.ops(patch)
            inv=[linalg.solve(np.eye(x.shape[0])+x,np.eye(x.shape[0]),check_finite=False) for x in A]
            return inv,inv
        outer,inner=split(patch)
        child,rec=self.compress(inner,depth-1)
        mats=self.ops(outer+inner)
        wf=self.grid(outer+inner)[2].repeat(2)
        wc=self.grid(patch)[2].repeat(2)
        Q=self.P.T*wf/wc[:,None]
        answer=[];maps=[]
        for M,R,T in zip(mats,child,rec):
            mid=4*q
            M[mid:,mid:]=0
            M[:,mid:]=M[:,mid:]@R
            A=linalg.solve(np.eye(8*q)+M,self.P,check_finite=False)
            answer.append(Q@np.vstack([A[:mid],R@A[mid:]]))
            maps.append(np.vstack([A[:mid],T@A[mid:]]))
        return answer,maps

    def solve(self,shapes,sub,depth,compressed):
        angles=np.arange(0,360,2)
        dirs=np.column_stack([np.cos(np.deg2rad(angles)),np.sin(np.deg2rad(angles))])
        patches,regular=coarse_grid(shapes,sub)
        coarse=[p for p2 in patches for p in p2]+regular
        fine=[p for p2 in patches for p in subdivide(p2,depth)]+regular
        global_panels=coarse if compressed else fine
        cg=self.grid(global_panels)
        fg=self.grid(fine)
        if compressed:
            locals_=[self.compress(p,depth) for p in patches]
        mats=self.ops(global_panels)
        out=[]
        k=self.k;q=self.q
        uin=np.exp(1j*k*(cg[0]@dirs.T))
        exp=np.exp(1j*k*(fg[0]@dirs.T))*fg[2][:,None]
        for idx,(A,a) in enumerate(zip(mats,self.alphas)):
            if compressed:
                for j,(R,T) in enumerate(locals_):
                    col=slice(4*q*j,4*q*(j+1))
                    A[col,col]=0;A[:,col]=A[:,col]@R[idx]
            A.flat[::A.shape[0]+1]+=1
            b=np.empty((len(A),len(angles)),complex)
            b[::2]=uin
            b[1::2]=2j*(cg[1]@dirs.T)*uin/(1+a)
            trace=linalg.solve(A,b,check_finite=False)
            if compressed:
                h=[T[idx]@trace[4*q*j:4*q*(j+1)] for j,(_,T) in enumerate(locals_)]
                trace=np.vstack(h+[trace[4*q*len(patches):]])
            out.append(k*np.sum(exp*(trace[1::2]-1j*(fg[1]@dirs.T)*trace[::2]),axis=0))
        return angles,out,dict(global_dofs_per_channel=2*len(cg[0]),reconstructed_nodes=len(fg[0]),
                     local_matrix_size=8*q if compressed and depth else 0)


def read_material(path):
    # Same restricted closed line reader, with TYPE 3 exterior, material 1 interior.
    text=path.read_text(); regular=[]
    import re
    from tempfile import TemporaryDirectory
    lines=text.splitlines()
    for line in lines:
        if line.lower().startswith('properties:'):
            if not re.fullmatch(r'properties: 3 \d+ 0 1 0',line):
                raise ValueError(line)
        if line=='Dielectrics:': break
        regular.append(re.sub(r'properties: 3 (\d+) 0 1 0',r'properties: 2 \1 0 0 0',line))
    with TemporaryDirectory() as d:
        geom=Path(d)/'shape.geo';geom.write_text('\n'.join(regular))
        shapes=read_literal_pec(geom)
    mat=lines[lines.index('Dielectrics:')+1].split()
    if len(mat)!=5 or mat[0]!='1':raise ValueError(mat)
    return shapes,complex(float(mat[1]),float(mat[2])),complex(float(mat[3]),float(mat[4]))


def main():
    p=argparse.ArgumentParser()
    p.add_argument('method',choices=['rcip','full','ghost','stock']);p.add_argument('sub',type=int)
    p.add_argument('depth',type=int);p.add_argument('order',type=int);p.add_argument('out',type=Path)
    p.add_argument('--checkout');p.add_argument('--near',type=int,default=12);p.add_argument('--transparent',action='store_true')
    a=p.parse_args();a.ghz=5.;a.case='L';a.out.parent.mkdir(exist_ok=True,parents=True);a.geo=a.out.with_suffix('.geo')
    import re
    geo=file_text('L',a.sub)
    geo=re.sub(r'properties: 2 (\d+) 0 0 0',r'properties: 3 \1 0 1 0' if a.method=='ghost' else 'properties: 3 0 0 1 0',geo)
    eps,mu=(1+0j,1+0j) if a.transparent else (EPS,MU)
    a.geo.write_text(geo+f'1 {eps.real} {eps.imag} {mu.real} {mu.imag}\n')
    t0=time.perf_counter()
    if a.method in ('rcip','full'):
        shapes,eps,mu=read_material(a.geo)
        engine=Transmission(a.order,a.ghz,a.near,eps,mu)
        angles,fields,data=engine.solve(shapes,a.sub,a.depth,a.method=='rcip')
    else:
        angles,fields,data=ghost(a)
    np.savez_compressed(a.out.with_suffix('.npz'),angles=angles,TM=fields[0],TE=fields[1])
    data.update(method=a.method,sub=a.sub,depth=a.depth,order=a.order,near=a.near,
         seconds=time.perf_counter()-t0,process_peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    a.out.with_suffix('.json').write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps(data),flush=True)

if __name__=='__main__':
    main()
