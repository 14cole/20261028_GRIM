"""Split-sphere check of the physical field using exact TE currents."""
from pathlib import Path
import sys,time,resource
import numpy as np
from scipy.special import spherical_jn,spherical_yn
from probe18 import P,library,band_block,end_block

COUNTS=[24,48,96,192]
K=2*np.pi*10/.299792458
A=.1016
MODES=list(range(-4,5))

def sphere(t,f):
    return np.stack([np.sin(t)*np.cos(f),np.sin(t)*np.sin(f),np.cos(t)+0*f],axis=-1)

def vector(t,f,m):
    """Surface curl of sin(theta)^|m| exp(i m phi) or cos(theta) at m=0."""
    if m==0:return 0j*(t+f),np.sin(t)+0j*f
    h=np.sin(t)**(abs(m)-1)*np.exp(1j*m*f)
    return h*(1j*m),-abs(m)*np.cos(t)*h

def sites():
    return np.ascontiguousarray(A*np.array([[.14,.31,.37],[-.60,-.20,-.10],[.29,-.35,.27],
             [.39,-.53,-.26],[-.18,.55,.11],[-.48,.11,.20],[.22,.35,-.42],[.19,.03,-.55],[0.,0.,.33]]))

def exact(loc):
    # Each Cartesian component of a surface curl has the original angular degree.
    r=np.linalg.norm(loc,axis=1)
    t,f=np.arccos(loc[:,2]/r),np.arctan2(loc[:,1],loc[:,0])
    T=sphere(t+np.pi/2,f)
    F=np.stack([-np.sin(f),np.cos(f),0*f],axis=1)

    fields=[]
    for m in MODES:
        l=max(abs(m),1)
        G=-1j*K*A*A*(spherical_jn(l,K*A)-1j*spherical_yn(l,K*A))
        a,b=vector(t,f,m)
        fields.append((G*spherical_jn(l,K*r)[:,None])*(a[:,None]*T+b[:,None]*F))
    return np.stack(fields)

def evaluate(lib,n,loc):
    # Points run from the nose to the tail, with a band between the
    # two parallels at 60 and 120 degrees. Orient every triangle outward.
    theta=np.linspace(0,np.pi,n+1)
    j=n//3
    t=theta[j:2*j+1,None]
    f=2*np.pi*np.arange(2*n)/(2*n)
    ds=2*np.pi/(2*n)
    v=A*sphere(t,f)
    ids=np.arange(v.size//3).reshape(v.shape[:2])
    x=ids[:-1];y=ids[1:]
    a,b=np.roll(x,-1,1),np.roll(y,-1,1)
    tri=np.stack([[x,y,b],[x,b,a]],axis=-1).reshape(3,-1).T
    xyz=v.reshape(-1,3)[tri]
    nt=len(tri)
    ed=np.arange(1,3*nt+1).reshape(nt,3)
    H=band_block(lib,xyz,ed,3*nt,loc,K,8,26)
    out=[]
    for m in MODES:
        # Integral of current flowing out of an oriented triangle edge.
        psi=A*(np.sin(t)**abs(m)*np.exp(1j*m*f) if m else np.cos(t)+0j*f)
        tr=psi.ravel()[tri]
        flux=np.roll(tr,1,1)-np.roll(tr,-1,1)
        assert abs(flux.sum(1)).max()<1.e-15
        rows=[(H@flux.ravel()).reshape(-1,3)]
        for upper,s in enumerate([theta[:j+1],theta[2*j:]]):
            edge=-1 if upper==0 else 0
            sign=-1 if upper==0 else 1
            pos=psi[0 if upper==0 else -1]
            val=sign*(np.roll(pos,-1)-pos)
            # Recover the outgoing boundary flux from the triangles themselves.
            which=(tri//(2*n))==(0 if upper==0 else j)
            cut=which.sum(1)==2
            match=flux[cut][~which[cut]]
            np.testing.assert_allclose(match,val,atol=2.e-15)
            # Transfer the signed, piecewise uniform seam flux to the round end.
            rho=A*np.sin(s)
            nodes=np.stack([rho,A*np.cos(s)],axis=1)
            F=end_block(lib,nodes,loc,K,7,256,[m])[0]
            T,V=vector(s,0.,m)
            phase=np.exp(-1j*m*(f+ds/2))*np.sinc(m*ds/(2*np.pi))
            T[edge]=sign*phase@val/(2*np.pi*rho[edge])
            np.testing.assert_allclose(T[edge],vector(s[edge],0.,m)[0]*np.sinc(m/(2*n))**2,
                                       atol=4.e-14)
            rows.append((F@np.r_[T,V]).reshape(-1,3))
        out.append(rows)
    return np.array(out)

def audit(dest):
    z=np.load(dest)
    np.testing.assert_array_equal(z['modes'],MODES)
    np.testing.assert_array_equal(z['orders'],COUNTS)
    loc=sites()
    np.testing.assert_allclose(z['loc'],loc)
    oracle=exact(loc)
    np.testing.assert_allclose(z['exact'],oracle)
    assert z['rows'].shape==(len(COUNTS),len(MODES),3,len(loc),3)
    def gap(X):
        den=np.linalg.norm(oracle,axis=(1,2))
        return np.linalg.norm(X-oracle,axis=(2,3))/den
    g=gap(z['rows'].sum(2))
    om=np.stack([gap(z['rows'].sum(2)-z['rows'][:,:,i])[-1] for i in range(3)])
    print('TE sphere max relative gaps',g.max(axis=1),'min omission errors',om.min(axis=1),flush=True)
    assert g[-1].max()<.025 and np.min(g[:-1]/g[1:])>2.5
    assert om.min()>5*g[-1].max()
    return z['cost']

def launch(work,dest):
    cpu,wall=time.process_time(),time.perf_counter()
    loc=sites()
    lib=library(work)
    rows=np.stack([evaluate(lib,n,loc) for n in COUNTS])
    cost=[time.process_time()-cpu,time.perf_counter()-wall,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024]
    np.savez_compressed(dest,loc=loc,orders=COUNTS,modes=MODES,rows=rows,exact=exact(loc),cost=cost)
    return audit(dest)
if __name__=='__main__':print(launch(Path(sys.argv[1]),P/'sphere.npz'))
