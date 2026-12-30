"""Independent Nyström magnetic-field equation on a smooth PEC body of revolution."""
from pathlib import Path
import ctypes as ct
import sys,time,resource
import numpy as np
from scipy.linalg.lapack import zgetrf,zgetrs,zgecon
HERE=Path(__file__).resolve().parent
EL=np.array([-60.,0.,60.])
C0=.299792458

def profile(shape,h,grading):
    rows=[]
    def add(r,z,v,c,L,start=False,end=False):
        n=max(2,int(np.ceil(L/h)))
        x=np.linspace(0,L,n+1)
        more=x[1]*2.**(-np.arange(1,grading+1))
        if start:x=np.r_[x,more]
        if end:x=np.r_[x,L-more]
        x.sort()
        s=x[:-1]
        a=s*c/2
        l=s*np.sinc(a/np.pi)
        rows.append(np.stack([r+l*np.sin(v+a),z+l*np.cos(v+a),v+2*a,np.full(len(s),c),np.diff(x)],axis=-1))
    if shape=='hull':
        R=.1016
        add(0,0,np.pi/2,0,2*R/3,end=True)
        add(2*R/3,0,np.arctan2(R/3,.254),0,np.hypot(R/3,.254),True,True)
        add(R,.254,0.,0.,1.5748,True)
        rho=(R**2+.6096**2)/(2*R)
        add(R,1.8288,0,-1/rho,rho*np.arcsin(.6096/rho),end=True)
    else:
        R=float(shape)
        add(0.,.083-R,np.pi/2,-1./R,np.pi*R,True,True)
    return np.ascontiguousarray(np.vstack(rows))

def gl(n):
    u,w=np.polynomial.legendre.leggauss(n)
    return np.r_[(u+1)/2,w/2]

def operators(lib,panels,k,m,p,q,ang,fold):
    n=len(panels)*p
    mat=np.empty((n,n,2,2,m+1),np.complex128)
    ptr=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS')
    fn=ct.CDLL(str(Path(lib).resolve())).assemble
    fn.argtypes=[ct.c_double,ct.c_int,ct.c_int,ct.c_int,ptr,ct.c_int,ptr,
        ct.c_int,ptr,ct.c_int,ptr,np.ctypeslib.ndpointer(np.complex128,flags='C_CONTIGUOUS')]
    if fn(k,m,fold,len(panels),panels,p,gl(p),q,gl(q),ang,gl(ang),mat)!=0:
        raise ValueError("Ring integration parameters exceed compiled limits.")
    return mat.transpose(4,0,2,1,3)

def waves(panels,p,m,k,nt=160):
    r,z,v,c,h=panels.T[:,:,None]
    t,w=np.split(gl(p),2)
    s=h*t
    r,z,v,w=[x.ravel() for x in (r+s*np.sinc(c*s/(2*np.pi))*np.sin(v+c*s/2),
        z+s*np.sinc(c*s/(2*np.pi))*np.cos(v+c*s/2),v+c*s,h*w)]
    assert min(r)>0
    a,b=np.sin(v)[:,None],np.cos(v)[:,None]
    phi=np.arange(nt)*2*np.pi/nt
    u,y=np.cos(phi),np.sin(phi)
    # H = -d cross E, meridian tangent (a,0,b), outward normal (b,0,-a).
    # n cross H has (H_phi, -H_t) in the meridian and phi directions.
    def components(x,y0,z0):
        return np.stack([a*(u*x+y*y0)+b*z0, np.broadcast_to(u*y0-y*x,a.shape[:1]+u.shape)],axis=1)
    rhs=[];obs=[]
    for el in np.radians(EL):
        d=np.array([np.cos(el),0.,np.sin(el)])
        phase=np.exp(1j*k*(d[0]*r[:,None]*u+d[2]*z[:,None]))
        for e in (np.array([-d[2],0.,d[0]]),np.array([0.,1.,0.])):
            j=components(*(-np.cross(d,e)))[:,::-1].copy()
            j[:,1]*=-1
            rhs.append((np.fft.fft(j*phase[:,None],axis=2)[:,:,:m+1]/nt).reshape(-1,m+1))
            q=components(*e)*phase[:,None]*(2*np.pi*r*w)[:,None,None]
            obs.append(np.fft.ifft(q,axis=2)[:,:,:m+1].reshape(-1,m+1))
    return tuple(np.stack(t,axis=1).transpose(2,0,1) for t in (rhs,obs))

def solve(lib,shape,f,p,length,grading,m=36,q=15,ang=11,fold=54,nt=160):
    t,u=time.process_time(),time.perf_counter()
    k=2*np.pi*f/C0
    panels=profile(shape,length*C0/f,grading)
    n=len(panels)*p
    print('nodes, MiB',n,round(n*n*(m+1)*64/2**20),flush=True)
    rhs,obs=waves(panels,p,m,k,nt)
    Z=operators(lib,panels,k,m,p,q,ang,fold)
    stamp=time.process_time()
    print('assembly',stamp-t,flush=True)
    rows=[];terms=[]
    for j in range(m+1):
        A=np.ascontiguousarray(Z[j]).reshape(n*2,n*2)
        b=rhs[j]
        lu,piv,info=zgetrf(A)
        assert info==0
        sol,info=zgetrs(lu,piv,b)
        assert info==0
        rc,info=zgecon(lu,np.linalg.norm(A,1))
        assert info==0
        er=np.linalg.norm(A@sol-b)/np.linalg.norm(b)
        rows.append((1/rc,er,np.linalg.norm(sol)))
        # Reflection in the look plane makes the negative order equally bright
        # in each co-polarized receive channel. The transpose is unconjugated.
        terms.append((-1j*k/(4*np.pi))*(1+(j>0))*np.sum(obs[j]*sol,axis=0))
        del lu,A
    terms=np.array(terms).reshape(m+1,3,2)
    out=dict(modes=terms,amp=terms.sum(0),diag=np.array(rows),GHz=f,el=EL,panels=panels,
        shape=shape,order=p,wavelengths=length,grading=grading,rule=[q,ang,fold,nt],n=n,
        cpu_s=time.process_time()-t,assembly_s=stamp-t,wall_s=time.perf_counter()-u,
        peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    print('CPU, wall, MiB',out['cpu_s'],out['wall_s'],out['peak_MiB'],'max cond/residual',np.max(out['diag'],0),flush=True)
    return out

if __name__=='__main__':
    path,lib,shape,f,p,length,g,m,*quad=sys.argv[1:]
    z=solve(lib,shape,float(f),int(p),float(length),int(g),int(m),*map(int,quad))
    np.savez_compressed(path,**z)
    print(10*np.log10(4*np.pi*abs(z['amp'])**2),np.angle(z['amp'],deg=True))
