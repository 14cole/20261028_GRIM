"""Stress interval tensor quadrature and exact AVX dispatch. Saved results are summaries."""
import json,time,sys,hashlib,itertools
from pathlib import Path
from types import SimpleNamespace as NS
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
import numpy as np
sys.path.insert(0,'rc')
from scripts.check_twod_far_quadrature import table,op
from ghost_backend.twod.assembly import linear_panels as lp
from ghost_backend.twod.assembly.native import far as library
def select(root):
    directory=Path(root,'ghost_backend/twod/assembly/native').resolve()
    library.library_path=lambda name:directory/('ghost_'+name+'.dll' if sys.platform=='win32' else 'libghost_'+name+'.so')
    for f in (library.library,library.flux_library,library.tile_library,library.scatter_library,library._dll):f.cache_clear()
    assert library.library() is not None
    return library
def digest(a):
    if a is None:return 'none'
    return hashlib.sha256(b''.join(t.tobytes()for t in a if t is not None)).hexdigest()
def inputs(seed,n,q,width,k,mode,align=False,light=False):
    rng=np.random.default_rng(seed)
    t,w=op._get_quadrature(q)
    start=rng.uniform(0,2,(2,n,2))
    segment=rng.uniform(-.019,.019,(2,n,2))
    if align:
        start[0,:,0]=np.linspace(0,1,n)
        start[1]=start[0]
        segment[:]=[.012,-.01]
    start[1,:,1]+=2.5
    obs,src=start[:,:,None,:]+segment[:,:,None,:]*t[None,None,:,None]
    normal=segment[:,:,::-1]*[-1.,1.]/np.linalg.norm(segment,axis=-1)[:,:,None]
    mask=rng.random((n,n))>(.73 if light else .05)
    p=op._polynomial_values(t,width-1)
    args=(table(k),k,obs,src,w,p,*normal,mask,bool(seed%2),'s'in mode,'k'in mode,'t'in mode)
    return args,dict(direct_flux='f'in mode)
from scipy.special import hankel2
from scipy.special import roots_legendre
from functools import lru_cache

def elem(a,b):
    v=b-a
    return NS(p0=a,p1=b,length=np.linalg.norm(v),normal=v[::-1]*[-1.,1.]/np.linalg.norm(v),node_ids=(0,1))

def sample(seed):
    rng=np.random.default_rng(41421+seed)
    scale=10**rng.uniform(-4,2)
    angle=rng.uniform(-np.pi,np.pi)
    delta=rng.uniform(-.6,.6) if seed%4 else 0.
    ux=np.array([np.cos(angle),np.sin(angle)])
    uy=ux[::-1]*[-1.,1.]
    origin=rng.uniform(-.05,.05,2)
    x=elem(origin,origin+scale*ux)
    p=origin+scale*(.22*ux+uy*(1.e-7 if seed%4==0 else .8))
    y=elem(p,p+scale*(.75*ux+delta*uy))
    obs=bool(seed%2)
    k=rng.uniform(.005,1.)/scale*(1-1j*[0,.01,.3,1.][seed%4])
    t=rng.uniform(.1,.95,2)
    degree=[3,5,7,8,12,16,24,32]
    s,d=[(True,True),(True,False),(False,True)][seed%3]
    geo=(x.p0,x.p1-x.p0,x.length,y.p0,y.p1-y.p0,y.length,(x if obs else y).normal)
    if seed%5 and d:geo=op._adaptive_derivative_frame(geo,obs)
    else:geo=None
    return (x,y,k,obs,(0.,t[0]),(t[1],1.),degree[seed%8],degree[(seed//8)%8],s,d,geo)

def relative(pairs):
    return max(float(np.max(abs(v-r))/max(np.max(abs(r)),1e-300)) for v,r in pairs)
# Reference with the original physical coordinates and high-order Hankel quadrature.
@lru_cache(None)
def high(n):
    q,w=roots_legendre(n)
    return (1.+q)/2,w/2
def independent(args,n):
    a,b,k,obs,(oa,ob),(sa,sb)=args[:6]
    t,w=high(n)
    u=oa+(ob-oa)*t
    v=sa+(sb-sa)*t
    x=a.p0+u[:,None]*(a.p1-a.p0)
    y=b.p0+v[:,None]*(b.p1-b.p0)
    diff=x[:,None,:]-y[None,:,:]
    r=np.linalg.norm(diff,axis=-1)
    omega=np.outer(w,w)*(ob-oa)*(sb-sa)*a.length*b.length
    green=.25j*hankel2(0,k*r)
    derivative=.25j*k*hankel2(1,k*r)*(diff@(a if obs else b).normal)/r*(-1 if obs else 1)
    return tuple(np.stack([1-u,u])@(q*omega)@np.stack([1-v,v]).T for q in (green,derivative))

def near():
    batch=[sample(i)for i in range(768)]
    block=op._integrate_linear_pair_box_sk_vectorized
    assert lp.near.panel_functions()
    with patch.object(lp.near,'ENABLED',False):
        reference=[block(*x) for x in batch]
    def calc(i):
        v=block(*batch[i])
        return relative(zip(v,reference[i])),digest(v)
    fallback=sum(lp.interval(*x) is None for x in batch)
    assert fallback < len(batch)
    report=dict(probes=len(batch),fallbacks=fallback)
    ref=list(map(calc,range(len(batch))))
    report['stock_relative']=max(e for e,h in ref)
    with ThreadPoolExecutor(4)as pool:
        assert list(pool.map(calc,range(len(batch))))==ref
    report['threaded']=len(ref)
    tests=[]
    for i in range(80):
        if i%4==0:continue
        v=list(sample(i));v[6:10]=[32,32,True,True];v[-1]=None
        check48=independent(v,48)
        check64=independent(v,64)
        tests.append((relative(zip(block(*v),check64)),relative(zip(check48,check64))))
    report.update(independent=len(tests),series64=max(s for s,t in tests),series48vs64=max(t for s,t in tests))
    # Bypass the bounded approximation for unsupported domains and rejected calls.
    one=list(sample(1))
    for idx,value in [(2,0.),(2,1.+.1j),(2,1e15),(6,65),(7,1)]:
        z=one.copy();z[idx]=value
        assert lp.interval(*z) is None
    funcs=lp.near.panel_functions()
    for reason in [None,(*funcs[:2],lambda *args:1)]:
        with patch.object(lp.near,'panel_functions',return_value=reason):
            assert digest(block(*one))==digest(reference[1])
    for exc in [MemoryError,KeyboardInterrupt]:
        with patch.object(lp.near,'panel_functions',side_effect=exc):
            try:block(*one)
            except exc:pass
            else:raise AssertionError
    report['faults_and_routes']=9
    return report

def far():
    cases=[]
    for i,(order,degree,k,mode,orientation) in enumerate(itertools.product(
        [4,5,6,7,8,9,16],[2,3,4],[5.,4-.4j,1.-1.j],['s','sk','skt','kt','skft'],range(2))):
        cases.append(inputs(i+17,7,order,degree,k,mode,align=(orientation==0),light=i%3==0))
    lib=select('stock')
    ref=[digest(lib.far_block(*a,**kw))for a,kw in cases]
    assert 'none' not in ref
    lib=select('rc')
    def run(x):
        args,kwargs=x
        value=lib.far_block(*args,**kwargs)
        assert all(v is None or not v[:,~args[8]].any()for v in value)
        return digest(value)
    assert list(map(run,cases))==ref
    with ThreadPoolExecutor(4)as pool:assert list(pool.map(run,cases))==ref
    return dict(cases=len(cases),threaded=len(cases),digest=hashlib.sha256(''.join(ref).encode()).hexdigest())

if __name__=='__main__':
    tests={'interval':near(),'far':far()}
    print(tests,flush=True)
    assert tests['interval']['stock_relative']<2e-12 and tests['interval']['series64']<2e-12
    Path('q/results/checks.json').write_text(json.dumps(tests,indent=2)+'\n')
