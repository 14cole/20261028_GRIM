"""Physical sector-zero interior equations after the two-way exterior solve."""
from pathlib import Path
import sys,time,resource
import numpy as np
from scipy.sparse import load_npz
from scipy.spatial.distance import cdist
from scipy.linalg import lu_factor,lu_solve
from probe17 import P,H,SITES,ORDERS,points,incident
R16=H/'PO_REVIEW_16'
sys.path.insert(0,str(R16/'R1'))
from spaces import basis,sectors
TAGS={'low':9.9999,'center':10.,'high':10.0001}
CONTROL={'low':'low','center':'mid','high':'high'}
SPACES=['T8','T8c','T12','L12','G12']
AZ=np.arange(0,90,5)
EL=np.array([-60,0,60])
ROT=np.array([[0,1,0],[-1,0,0],[0,0,1]])
TEST=np.repeat(AZ%10!=0,6)

def permutation(xyz):
    """Quarter-turn a consistently outward signed integrated edge current."""
    centers=xyz.mean(1)
    d=cdist(centers@ROT,centers)
    p=np.argmin(d,axis=1)
    assert len(set(p))==168 and d.min(axis=1).max()<1.e-11
    np.testing.assert_array_equal(p[p[p[p]]],np.arange(168))
    return p

def invariant(xyz,r):
    p=permutation(xyz)
    y=r.reshape(168,-1)
    return (y+y[p]+y[p[p]]+y[p[p[p]]])/4

def signature():
    """Leading left singular direction on the original alternating columns."""
    with np.load(R16/'R1/currents.npz') as a,np.load(R16/'R6/higher.npz') as b:
        np.testing.assert_array_equal(a['root_xyz'],b['root_xyz'])
        x=(b['T8_root']-a['T8_root']).reshape(168,108)[:,~TEST]
        u,s,v=np.linalg.svd(x,full_matrices=False)
        # Fix the arbitrary complex phase of the leading column.
        y=u[:,0]
        j=np.argmax(abs(y[:42]))
        y=y*np.exp(-1j*np.angle(y[j]))
        return y

def norm(x):return np.linalg.norm(x)
def error(x,y):return norm(x-y)/norm(y)

def reciprocal(work,b,U,R,h,D,z):
    """Drive the two-way system with the frozen Round 16 root functional.

    This calculation uses neither a singular vector of the new system
    nor any of its look-dependent solutions to define the source.
    """
    start,wall=time.process_time(),time.perf_counter()
    E,maps,_=basis(b,'T')
    Q=sectors([U],E,maps['8'])[0][0]
    n,d=Q.shape
    assert (n,d)==(4938,2760) and np.max(abs(Q.data.imag))<1.e-14
    Z=np.load(work/'Z0.npy',mmap_mode='r')
    W=np.empty((n,d),complex)
    for k in range(0,n,256):
        sl=slice(k,k+256)
        W[sl]=(Q.T@Z[sl].T).T
    del Z
    A=Q.T@W
    del W
    g=(R@Q).T@z['signature'].conj()
    lu=lu_factor(A,check_finite=False)
    a=lu_solve(lu,g)
    t=lu_solve(lu,g,trans=1)
    beta=1/(g@a)
    p=Q@(a*beta)
    r=R@p
    v=p@D
    z.update(beta=beta,p=p,Rp=r,Hp=(h@p).reshape(2,111),drive=v,
             dual_checks=[error(A@a,g),error(A.T@t,g),error(a,t),
                          abs(z['signature'].conj()@r-1),error(v,beta*z['T8_q'])],
             dual_cost=[time.process_time()-start,time.perf_counter()-wall,
                        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024])
    print('Root excitation',z['dual_checks'],z['dual_cost'],flush=True)

def launch(work,tag,dest):
    start,wall=time.process_time(),time.perf_counter()
    p=dict(np.load(work/'interior.npz'))
    q=np.load(work/'current0.npz')
    b=np.load(work/'operator.npz')
    U=load_npz(work/'U0.npz')
    z=dict(GHz=TAGS[tag],az=AZ,el=EL,names=SPACES,tag=tag,root_xyz=b['root_xyz'])
    for key in ['k','loc','sites','orders','incident','adjoint','cost']:z[key]=p[key]
    rot=permutation(b['root_xyz'])
    r=b['root']
    R=U[abs(r)-1].multiply(np.sign(r[:,None])).tocsr()
    assert norm((R[rot]-R).data)<1.e-12
    assert np.all(np.diff(R.indptr)==1)
    z.update(edge=R.indices,sign=R.data)
    assert np.all(np.diff(U.indptr)==1) and np.all(abs(U.data)==.5)
    assert np.all(U.data.imag==0.)
    z['carrier']=np.rint(2*U.data.real).astype(int)*(U.indices+1)
    assert p['band'].shape==(222,4938) and p['incident'].shape==(111,108)
    W=p['wave']
    # H(x) = H_main x + H_ends,drive + H_seam x − H_backreaction x
    h=p['band']+p['trace']-p['dep']
    rhs=np.tile(p['incident'],(2,1))-W
    D=b['drives'][0]
    assert b['GHz']==TAGS[tag]
    z['alone']=rhs.reshape(2,111,108)
    z['map_gap']=error(h[:111],h[111:])
    z['band_gap']=error(p['band'][:111],p['band'][111:])
    z['drive_gap']=error(W[:111],W[111:])
    z['seam_gap']=error(p['trace'][:111],p['trace'][111:])
    z['response_gap']=error(p['dep'][:111],p['dep'][111:])
    sig=signature()
    z['signature']=sig
    for k in SPACES:
        I=q[k]
        assert I.shape==(4938,108) and np.isfinite(I).all()
        x=R@I
        z[k+'_root']=x
        z[k+'_q']=sig.conj()@x
        z[k+'_E']=(rhs-h@I).reshape(2,111,108)
        z[k+'_band']=p['band'][111:]@I
        z[k+'_ends']=W[111:]+(p['trace'][111:]-p['dep'][111:])@I
        z[k+'_a0']=-np.sum(D*I,axis=0)/(4*np.pi)
        if k+'_sv' in q:
            v=q[k+'_sv']
            z[k+'_sv']=v
            z[k+'_Rv']=R@v
            z[k+'_Hv']=(h@v).reshape(2,111)
            z[k+'_drive']=D.T@v
    del I,p
    reciprocal(work,b,U,R,h,D,z)
    z['runtime']=[time.process_time()-start,time.perf_counter()-wall,
                  resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024]
    np.savez_compressed(dest,**z)
    print('Interior fields',tag,z['runtime'],max(z['adjoint']),flush=True)
if __name__=='__main__':
    launch(Path(sys.argv[1]),sys.argv[2],P/(sys.argv[2]+'.npz'))
