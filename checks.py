"""Run with the pinned main and the built research libraries."""
from job import trial,D
import numpy as np,json,unittest,concurrent.futures
from numpy.polynomial.legendre import leggauss
from scipy.special import hankel2
import panels
def gen(seed,size,scale):
    r=np.random.default_rng(seed)
    phi=r.uniform(-np.pi,np.pi,(size,3))
    direction=np.stack([np.cos(phi),np.sin(phi)],axis=-1)
    p=r.normal(size=(size,2))*scale
    u=direction[:,0]*scale*r.uniform(.01,.45,(size,1))
    v=direction[:,1]*scale*r.uniform(.01,.45,(size,1))
    q=p+direction[:,2]*scale-.5*v+.5*u
    normal=lambda a:np.c_[-a[:,1],a[:,0]]/np.linalg.norm(a,axis=1)[:,None]
    s=np.linalg.norm(u,axis=1)*np.linalg.norm(v,axis=1)
    return p,u,q,v,normal(u),normal(v),s
def reference(k,obs,parts,n):
    p,u,q,v,normal,s=parts
    t,w=leggauss(n);t=.5*(1+t);w*=.5
    diff=p[:,None,None,:]+t[None,:,None,None]*u[:,None,None,:]-(q[:,None,None,:]+t[None,None,:,None]*v[:,None,None,:])
    rho=np.sqrt(np.sum(diff**2,axis=-1))
    dot=np.sum(diff*normal[:,None,None,:],axis=-1)
    wt=np.stack([1-t,t],axis=-1)*w[:,None]
    return [s[:,None,None]*(wt.T@z@wt) for z in (
        .25j*hankel2(0,k*rho),(.25j*k*(1-2*obs))*hankel2(1,k*rho)*dot/rho)]
def one(ix):
    ksize=[1.e-5,.15,1.,1.3][ix%4];scale=[1.e-5,1.,1.e4][ix//4%3]
    k=ksize*np.exp(-1j*[0.,.04,.77,1.54][ix//12%4])/scale
    p,u,q,v,no,ns,s=gen(7100+ix,16,scale)
    obs=ix//48%2
    parts=(p,u,q,v,no if obs else ns,s)
    t,w=panels.op._get_quadrature(16)
    arr=(np.array(t),np.array(w),*parts)
    res=panels.calc(k,obs,True,True,arr)
    assert res is not None
    errs=[]
    for n in [16,36]:
        truth=reference(k,obs,parts,n)
        for j in [0,1]:
            error=np.max(abs(res[j]-truth[j]),axis=(1,2))/np.max(abs(truth[j]),axis=(1,2))
            errs.append(float(max(error)))
    for mask in [0,1]:
        a=panels.calc(k,obs,mask==0,mask==1,arr)
        assert not a[1-mask].any() and np.array_equal(res[mask],a[mask])
    return errs
class Tests(unittest.TestCase):
    def test_blocks(self):
        with concurrent.futures.ThreadPoolExecutor(3) as pool:v=np.asarray(list(pool.map(one,range(96))))
        report=dict(directed_pairs=len(v)*16,maxima=v.max(axis=0).tolist(),median_batch_max=np.median(v,axis=0).tolist())
        print(report)
        (D/'results/kernel.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
        self.assertTrue(np.isfinite(v).all() and v.max()<1e-12)
    def test_boundary(self):
        x,w=panels.op._get_quadrature(16)
        p=np.zeros((1,2));s=np.ones(1)
        z=(np.array(x),np.array(w),p,p,p+np.array([1.,0.]),p,p,s)
        for k in [2,1.999999,.000001]:self.assertIsNotNone(panels.calc(k,0,True,True,z))
        for k in [2.000001,0,1.e-13,-1,1+.01j,np.nan,np.inf]:self.assertIsNone(panels.calc(k,0,True,True,z))
        for j in range(8):
            bad=list(z);bad[j]=bad[j][:0]
            self.assertIsNone(panels.calc(1.,1,1,1,bad))
        self.assertIsNone(panels.calc(1.,1,1,1,(*z[:4],p,*z[5:])))
    def test_fallback_and_inactive(self):
        from types import SimpleNamespace
        p,u,q,v,no,ns,s=gen(45,5,1)
        a=np.vstack([p,q]);b=np.vstack([u,v])
        g=(a,a+b,b,np.linalg.norm(b,axis=1),np.vstack([no,ns]))
        aa=np.arange(5); elems=[SimpleNamespace(node_ids=(0,1))]
        for k,order in [(1.,12),(9.,16),(3.-.1j,16)]:
            args=(elems,aa,aa+5,k,False,order,True,True,g)
            for x,y in zip(panels.adapter(*args),panels.stock(*args)):np.testing.assert_array_equal(x,y)
        fn=panels.native
        try:
            panels.native=None
            args=(elems,aa,aa+5,1.,False,16,True,True,g)
            for x,y in zip(panels.adapter(*args),panels.stock(*args)):np.testing.assert_array_equal(x,y)
        finally:panels.native=fn
if __name__=='__main__':unittest.main(verbosity=2)
