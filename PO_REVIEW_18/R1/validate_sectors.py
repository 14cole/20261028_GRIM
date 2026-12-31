"""Physical quarter-turn and independent direct substitution checks on a small artificial system."""
from pathlib import Path
from types import SimpleNamespace
import sys,time,resource
import numpy as np
from scipy.sparse import csr_matrix,block_diag
from scipy.linalg import lu_factor
from probe18 import Probe,points,library,band_block,end_block,incident,P

AZ=np.arange(0.,90.,5.)
EL=np.array([-60.,0.,60.])
TURN=np.array([[0.,1.,0.],[-1.,0.,0.],[0.,0.,1.]])
COLS=np.array([0,1,8,31,40,59,76,91,107])
K=2*np.pi*10/.299792458

def spin(z,n):
    return z@np.linalg.matrix_power(TURN,n%4)

def direct_wave(loc,k):
    # Construct the two incident directions by cross products in a
    # fixed Cartesian frame. Never rotate the incoming azimuth.
    v=[]
    for az in np.radians(AZ):
        hh=np.array([-np.sin(az),np.cos(az),0.])
        for el in np.radians(EL):
            ray=np.array([np.cos(el)*np.cos(az),np.cos(el)*np.sin(az),np.sin(el)])
            vv=np.cross(hh,ray)
            for e in [vv,hh]:v.append(np.exp(1j*k*(loc@ray))[:,None]*e)
    return np.stack(v,axis=-1)

def copies(loc):
    return np.vstack([spin(loc,n) for n in range(4)])

def local(E):
    # Bring each vector at each actual point back to its local axes.
    u=E.reshape(4,-1,3,E.shape[-1]).swapaxes(-1,-2)
    return np.stack([spin(v,-n) for n,v in enumerate(u)]).swapaxes(-1,-2).reshape(4,-1,E.shape[-1])

class End:
    def __init__(self,t,axis):
        self.k=K
        self.gen=SimpleNamespace(nodes=np.array(t,float))
        self.Nn=len(t)
        self.axis=axis%self.Nn

    def basis_transform(self,m):
        # Keep a complex, sign-dependent axis tie specifically at ±1.
        omit=self.Nn+self.axis
        q=np.delete(np.eye(2*self.Nn,dtype=complex),omit,axis=1)
        if abs(m)==1:q[omit,self.axis]=m*1j*(1 if self.axis==0 else -1)
        return csr_matrix(q)

def launch(work,dest):
    cpu,wall=time.process_time(),time.perf_counter()
    rng=np.random.default_rng(1818)
    def rnd(*shape):return rng.normal(size=shape)+1j*rng.normal(size=shape)
    loc=points()
    all_sites=copies(loc)
    ss=[End([[0.,2.125],[.058,2.12],[.080,2.118],[.081,2.114]],0),
        End([[.067,.004],[.064,.003],[.061,.002],[.038,.002],[0.,.002]],-1)]
    ends=np.array([ss[0].Nn-1,2*ss[0].Nn])
    # Four uncoupled copies of a small panel, with signed edge slots.
    plate=np.array([[.081,0.,.320],[.081,.006,.320],[.082,-.001,.326]])
    t=np.stack([spin(plate,n) for n in range(4)])
    ed=(np.arange(12).reshape(4,3)+1)*np.array([1,-1,1])
    U=[csr_matrix(np.vstack([np.eye(3)*(.5*1j**(n*j)) for n in range(4)])) for j in range(4)]
    upper=np.tile([True,False,True],4)
    center=(np.arange(4)[:,None]*np.pi/2+np.array([.17,.28,.51])).ravel()
    width=np.tile([.041,.039,.053],4)
    radius=np.where(upper,.081,.067)
    obs=Probe(work,ss,t,ed,U,upper,center,width,radius,ends,AZ,EL,loc)
    # Direct Cartesian operators on all four physical copies of every site.
    lib=library(work)
    band=band_block(lib,t,ed,12,all_sites,K,8,26)
    ends_all=np.concatenate([end_block(lib,s.gen.nodes,all_sites,K,7,256) for s in ss],axis=2)
    x=rnd(4,3,len(COLS))
    full=sum(u@v for u,v in zip(U,x))
    direct=direct_wave(all_sites,K)
    inc=local(direct)
    den=np.linalg.norm(inc)
    plane_gap=[]
    for f in (9.9999,10.,10.0001):
        k=2*np.pi*f/.299792458
        ref=local(direct_wave(all_sites,k))
        est=incident(loc,k,AZ,EL)
        plane_gap.append(np.linalg.norm(ref-np.fft.ifft(est,axis=0)*4)/den)
    y=direct[:,:,COLS].reshape(-1,len(COLS))-band@full
    seam=np.zeros_like(y)
    pole=np.zeros_like(y)
    # Direct angular integration of signed boundary flux over each seam.
    g,w=np.polynomial.legendre.leggauss(20)
    f=center[:,None]+width[:,None]*g/2
    bnd=np.vstack([-upper.astype(float),(~upper).astype(float)])/(2*np.pi*radius)
    for h in range(41):
        Q=block_diag([s.basis_transform(h) for s in ss],format='csr')
        k=Q.shape[1]
        A=np.eye(k)+.02*rnd(k,k)
        if h==0:A=(A+A.T)/2
        inp=[]
        for m in ([h,-h] if h else [0]):
            B=.02*rnd(k,3)
            V=rnd(k,6)
            phase=np.exp(-1j*m*np.radians(AZ))
            inp.append((V,B,phase))
            # Independent forward solve. Include the incident phase
            # according to the signed order, then insert both seam rows.
            rhs=V[:,COLS%6]*np.exp(-1j*m*np.radians(AZ[COLS//6]))-B@x[m%4]
            curr=np.linalg.solve(A if m>=0 else A.T,rhs)
            z=np.vstack([s.basis_transform(m).toarray()@v for s,v in
                         zip(ss,np.split(curr,[ss[0].basis_transform(m).shape[1]]))])
            if m==-1:pole+=ends_all[m+40]@(Q@curr-z)
            extra=bnd@((np.exp(-1j*m*f)@w/2)[:,None]*full)
            z[ends]+=extra
            seam+=ends_all[m+40][:,ends]@extra
            y-=ends_all[m+40]@z
        V,B,p=inp[0]
        Vt,Bt,pt=inp[-1]
        obs.add(h,Q,V,B,Vt,Bt,p,pt,lu_factor(A))
    obs.save(work/'eval.npz')
    with np.load(work/'eval.npz') as z:
        predicted=z['b'][:,:,COLS]+z['H']@x
        projected=z['incident'][:,:,COLS]
        test=z['adjoint']
        signed=z['modes']
    cost=[time.process_time()-cpu,time.perf_counter()-wall,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024]
    np.savez_compressed(dest,site=loc,cols=COLS,az=AZ,el=EL,adjoint=test,modes=signed,
                        predicted=predicted,actual=local(y),seam=local(seam),pole=local(pole),
                        inc=inc[:,:,COLS],projected=projected,plane=plane_gap,cost=cost)
    return audit(dest)

def audit(dest):
    z=np.load(dest)
    np.testing.assert_array_equal(z['cols'],COLS)
    np.testing.assert_array_equal(z['az'],AZ)
    np.testing.assert_array_equal(z['el'],EL)
    np.testing.assert_array_equal(z['site'],points())
    np.testing.assert_array_equal(np.sort(z['modes']),np.arange(-40,41))
    assert z['predicted'].shape==z['actual'].shape==(4,255,len(COLS))
    truth=np.fft.fft(z['actual'],axis=0)/4
    rel=np.linalg.norm(z['predicted']-truth,axis=(1,2))/np.linalg.norm(truth,axis=(1,2))
    scattered=np.fft.fft(z['actual']-z['inc'],axis=0)/4
    trial=z['predicted']-z['projected']
    sc=np.linalg.norm(trial-scattered,axis=(1,2))/np.linalg.norm(scattered,axis=(1,2))
    assert np.isfinite(sc).all() and max(sc)<1.e-10
    print('Scattered field only',sc)
    nm=np.linalg.norm(z['actual'])
    altered=[np.linalg.norm(z[key])/nm for key in ('seam','pole')]
    print('Sector errors',rel,'incident errors',z['plane'],'omission and pole errors',altered)
    assert max(z['adjoint'])<1.e-10 and max(rel)<1.e-10 and max(z['plane'])<1.e-10
    assert min(altered)>1.e-10
    return z['cost']
if __name__=='__main__':print(launch(Path(sys.argv[1]),P/'sectors.npz'))
