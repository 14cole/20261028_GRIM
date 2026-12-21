"""Regression on compiled variants, prefilled accumulators, fallback and boundary masks."""
import ctypes as ct,hashlib
from micro import *
def fill(a,dll):
    use(dll)
    tab,k,p,s,w,b,no,ns,mask,normal,S,K,T=a
    n,m,q,d=len(p),len(s),len(w),b.shape[1]
    rng=np.random.default_rng(n+q+d)
    out=[rng.standard_normal((d*d,n,m,2)) for _ in range(3)]
    def ptr(x):return np.ascontiguousarray(x).ctypes.data
    args=[np.ascontiguousarray(x) for x in (p,s,w,b,no,ns,mask.astype('u1'))]
    status=far.library()(n,m,q,d,*map(ptr,args),normal,S,K,T,k.real,k.imag,
        len(tab.bounds)-1,ptr(tab.bounds),tab.normalized_power.shape[1]-1,
        ptr(tab.normalized_power),*map(ptr,out))
    return status,b''.join(v.tobytes() for v in out)

def check(target):
    test=load(target)
    rng=np.random.default_rng(5603)
    total=raw=miss=flux=0
    for q in (3,5,6,7,8,9,16):
        for length in (.0002,.02,.3):
            for degree in (1,2,3):
                for kt in (True,False):
                    for normal in (True,False):
                        for real in (True,False):
                            a=make(q,4,1.5,length,kt,degree,normal,real)
                            if length==.02:
                                a[2]+=rng.normal(0,.0007,a[2].shape)
                                a[3]+=rng.normal(0,.0006,a[3].shape)
                            for S,K in [(True,True),(True,False),(False,True)]:
                                a[-3:-1]=[S,K]
                                for direct in ([False,True] if degree==1 else [False]):
                                    use(dll);ref=key(far.far_block(*a,direct_flux=direct))
                                    use(test);v=key(far.far_block(*a,direct_flux=direct))
                                    assert ref and v==ref,(target,q,degree,length,normal,S,K,kt,direct)
                                    flux+=direct
                                    total+=1
                                if S and K:
                                    assert fill(a,dll)==fill(a,test)
                                    raw+=1
    for q in (5,7):
        for real in (True,False):
            a=make(q,4,1.,.001,True,real=real)
            a[2][:]=0.
            for b in [a[0].bounds[0],*a[0].bounds[-6:]]:
                for r in (np.nextafter(b,0.),b,np.nextafter(b,np.inf)):
                    a[3][:]=[r,0.]
                    assert fill(a,dll)==fill(a,test)
                    raw+=1
            a[3][:]=[0.,0.]
            old=a[0].bounds.copy()
            if target in ('safe','count','portable'):
                a[0].bounds[0]=1.1e-12
                try:
                    use(dll);ref=far.far_block(*a)
                    use(test);v=far.far_block(*a)
                    assert ref is None and v is None
                    miss+=1
                finally:a[0].bounds[:]=old
            a[0].bounds[:]=old*10
            try:
                use(dll);ref=far.far_block(*a)
                use(test);v=far.far_block(*a)
                assert ref is None and v is None,(target,q,ref is None,v is None)
                miss+=1
            finally:a[0].bounds[:]=old
    print(target,total,flux,raw,miss,'OK',flush=True)

if __name__=='__main__':
    for target in sys.argv[1:]:check(target)
