"""Same-process block comparison including the wrapper, timed separately from solver runs."""
import sys,time,ctypes as ct,os
from pathlib import Path
import numpy as np
from run import emit
from statistics import median
root=Path(os.environ['G'])
sys.path.insert(0,str(root))
from scripts.check_twod_far_quadrature import table
from ghost_backend.twod import operators as op
from ghost_backend.twod.assembly.native import far
from ghost_backend.twod.basis import values
dll=far._dll()
def load(name):
    if name=='main':return dll
    return ct.CDLL(str(Path(os.environ['B0'])/(name+'.so')))
def use(lib):
    far._dll=lambda:lib
    far.library.cache_clear()
    far.flux_library.cache_clear()

def make(q,size,gap,span,kt,order=1,normal=True,real=False):
    t,w=op._get_quadrature(q)
    k=2.0 if real else 3.5-.1j
    m=size
    n=size+7
    u=np.linspace(0.2,0.3,m)
    v=np.linspace(0.22,0.32,n)
    p=np.array([np.cos(u),np.sin(u)]).T
    s=np.array([-np.sin(v),np.cos(v)]).T
    a=np.stack([u,-u*.3],axis=1)
    b=np.stack([v+gap,v*.15],axis=1)
    obs=a[:,None]+span*t[None,:,None]*p[:,None]
    src=b[:,None]+span*t[None,:,None]*s[:,None]
    mask=np.random.default_rng(312+q).random((m,n))>.09
    return [table(k),k,obs,src,w,values(t,order),p,s,mask,normal,True,True,kt]
def key(arr):return None if arr is None else tuple(None if a is None else a.tobytes() for a in arr)
def collect(names):
    libs=[load(a) for a in names]
    for q in (5,7):
        for length in (.001,.02,.12):
            for kt in (True,False):
                args=make(q,132,1.5,length,kt)
                times={k:[] for k in names}
                use(libs[0]);ref=key(far.far_block(*args))
                assert ref
                for rep in range(6):
                    for j in (range(len(names)) if rep%2==0 else reversed(range(len(names)))):
                        use(libs[j])
                        start=time.perf_counter()
                        got=far.far_block(*args)
                        elapsed=time.perf_counter()-start
                        assert key(got)==ref,(q,length,kt,names[j])
                        times[names[j]].append(elapsed)
                print(q,length,kt,*[round((median(t)/median(times['main'])-1)*100,1) for t in times.values()],flush=True)
                yield dict(q=q,length=length,kt=kt,times=times)
if __name__=='__main__':
    with open(sys.argv[1],'xb') as out:
        for row in collect(['main']+sys.argv[2:]):emit(out,row)
