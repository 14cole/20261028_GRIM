"""Whole-body triangular reference. No modal current or GHOST matrices in this solve."""
from fixtures import *
sys.path.insert(0,sys.argv[1])
import independent as fw

def solve(key,n,f,flip=False,other=False,quality=0):
    start=time.perf_counter()
    t,ed,P,r=matrices(key,n,True,flip,other)
    print('forming',key,n,f,len(t),P.shape,r,flush=True)
    Z,B=system(fw,t,ed,P,f,quality)
    formed=time.perf_counter()-start
    fac,cond=factor(Z)
    X=lu_solve(fac,B)
    amp=field(B,X)
    residual=np.linalg.norm(Z@X-B)/np.linalg.norm(B)
    # Unit normal flux *from* the fin, in EFIE current units.
    root=X[-r:].reshape(r,len(AZ),len(EL),2)
    stamp=time.perf_counter()-start
    print('done',key,n,f,cond,stamp,residual,flush=True)
    assert residual<1.e-8 and np.isfinite(amp).all()
    return dict(amp=amp,root=root,triangles=len(t),n_z=n*6,n_phi=12*n,count=P.shape[1],roots=r,
          condition=cond,relative_residual=residual,formed_s=formed,wall_s=stamp,
          peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,flip=flip,other=other,quality=quality)
if __name__=='__main__':
    for job in sys.argv[2:]:
        key,n,f,*variant=job.split('/')
        result=solve(key,int(n),int(f),'flip' in variant,'other' in variant,int('fine' in variant))
        np.savez(HERE/('direct_'+job.replace('/','_')+'.npz'),**result)
