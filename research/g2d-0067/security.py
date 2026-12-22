"""Numerical integrity, aliasing, fallback and state-lifetime probes."""
from pathlib import Path
import sys,json,weakref,gc,types
import numpy as np
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from ghost_backend.compressed import sharing as s, hmatrix as h
from ghost_backend.execution.errors import OperatorIntegrityError
from unittest.mock import patch
rng=np.random.default_rng(611)
def arrays(n=122,m=201,ratio=.3):
    a=np.empty((n,m),complex)
    a.real=rng.standard_normal((n,m))
    a.imag=rng.standard_normal((n,m))
    b=a.copy()
    b[rng.random(b.shape)<ratio]*=1.05-.7j
    a[0,0]=0
    b[0,0]=complex(-0.,-0.)
    return a,b
def block(a):return h.BlockRow(0,0,len(a),[(0,a.shape[1])],a,None,0)
class Dummy(types.SimpleNamespace): pass
def pair():
    first,other=arrays()
    left,right=block(first),block(other)
    s.try_store(left,right)
    assert isinstance(right.u,s.Patch)
    dummy=Dummy(near=[right],_cold=True,checkpoint=lambda:None,verify_integrity=lambda stage:None)
    return left,right,dummy,other
def expect(kind,fn):
    try:fn()
    except kind:return
    raise AssertionError(kind)
def main():
    observed={}
    checks=0
    for n in [97,122,169,225]:
        for m in [151,233,246]:
            for ratio in [0,.03,.125,.25,.55,.76,.95,1]:
                a,b=arrays(n,m,ratio)
                raw=a.tobytes()
                rec=s.pack(a,b)
                if ratio>.8:
                    assert rec is None
                else:
                    assert rec is not None
                    assert rec.unpack().tobytes()==b.tobytes()
                    assert rec[2:17].tobytes()==b[2:17].tobytes()
                    assert a.tobytes()==raw and not np.shares_memory(rec.unpack(),a)
                checks+=1
    observed['bit_roundtrip_or_safe_skip']=checks
    a,b=arrays()
    for x,y in [(a,a),(a[:3],b[:3]),(a,b.T),(a.T,b.T),(a.view(),b),(a.real,b.real)]:
        assert s.pack(x,y) is None
    with patch.object(s,'CAP',1):
        assert s.pack(a,b) is None
    observed['skip']=7
    for target in ['changed','mask','source','shape']:
        l,r,d,other=pair()
        if target=='changed':r.u.changed[0]+=2.
        if target=='mask':r.u.mask[0]^=1
        if target=='source':
            i=np.flatnonzero(~np.unpackbits(r.u.mask,count=other.size).astype(bool))[0]
            l.u.ravel()[i]+=2.
        if target=='shape':r.u.shape=(1,1)
        with patch.object(s,'admit',return_value=None):
            expect(OperatorIntegrityError,lambda:s.restore(d))
    observed['corruption']=4
    for exc in [KeyboardInterrupt,MemoryError]:
        l,r,d,other=pair()
        old=r.u
        with patch.object(s,'admit',side_effect=exc):
            expect(exc,lambda:s.restore(d))
        assert r.u is old and d._cold
        with patch.object(s,'admit',return_value=None):
            s.restore(d)
            s.restore(d)
        assert not d._cold and r.u.tobytes()==other.tobytes()
    observed['restore_retry']=2
    l,r,d,other=pair()
    weak=weakref.ref(l.u)
    orig=l.u.tobytes()
    top=Dummy(_cold_partner=weakref.ref(d))
    with patch.object(s,'admit',return_value=None):
        s.before_rebuild(top)
    assert not d._cold and r.u.tobytes()==other.tobytes() and l.u.tobytes()==orig
    del l
    gc.collect()
    assert weak() is None
    observed['rebuild_and_release']=1
    l,r=block(a),block(b)
    with patch.object(s,'pack',side_effect=MemoryError):
        s.try_store(l,r)
    assert r.u is b
    with patch.object(s,'pack',side_effect=KeyboardInterrupt):
        expect(KeyboardInterrupt,lambda:s.try_store(l,r))
    observed['pack_faults']=2
    print(json.dumps(observed))
if __name__=='__main__':main()
