"""Linux loader, range, status, corruption, exceptional and multithreaded routing checks."""
import sys, json, ctypes, hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from types import SimpleNamespace
sys.path.insert(0,'built')
import numpy as np
from ghost_backend.twod import operators as op,_near_loader as ld,_near_radial as touch,_near_panels as box
assert box.native is not None and touch.radial is not None
tests=[]
for name,entry in [('libmoments.so','radial'),('libpanels.so','panel59')]:
    for exception in [FileNotFoundError,PermissionError]:
        with patch.object(Path,'read_bytes',side_effect=exception):
            assert ld.resolve(name,entry) is None
            tests.append(exception.__name__)
    with patch.object(Path,'read_bytes',return_value=b'wrong'),patch.object(ctypes,'CDLL',side_effect=AssertionError):
        assert ld.resolve(name,entry) is None
        tests.append('damaged')
    with patch.object(ctypes,'CDLL',side_effect=OSError):
        assert ld.resolve(name,entry) is None
        tests.append('loader')
    assert ld.resolve(name,'missing_entry') is None and ld.resolve('../'+name,entry) is None
    tests+=['missing_symbol','wrong_path']
def check(item):
    n,mod,fn,original,call=item
    ref=original(*call)
    value=fn(*call)
    relative=max(np.max(abs(x-y),initial=0)/max(np.max(abs(y),initial=0),1.e-30)for x,y in zip(value,ref))
    assert relative<5e-12,(n,relative)
    return float(relative),hashlib.sha256(np.ascontiguousarray(value).tobytes()).hexdigest()
def cases():
    e=[SimpleNamespace(node_ids=(0,1))]*2
    p=np.array([[0.,0.],[.025,.02]])
    u=np.array([[.013,.001],[.001,.015]])
    length=np.linalg.norm(u,axis=1)
    norms=u[:,::-1]*[-1,1]/length[:,None]
    pg=(p,p+u,u,length,norms)
    a=np.array([0,1]);b=1-a
    for k in [3.,23.-.04j,53.-.1j,100.,.1-2j]:
        for normal in [True,False]:
            for flags in [(True,True),(True,False),(False,True)]:
                yield 'native',box,op._integrate_linear_pairs_box_sk_batched,box.stock,(e,a,b,k,normal,16,*flags,pg)
                starts=np.zeros_like(u)
                geo=starts,u,starts,u[b],length,length[b],norms if normal else norms[b]
                args=None,np.ones((2,2),bool),k,normal,16,*flags,None,geo
                yield 'radial',touch,op._integrate_linear_touching_pairs_sk_batched,touch.base,args
batch=list(cases())
first=list(map(check,batch))
assert box.calls['accepted'] and touch.counter['eligible']
with ThreadPoolExecutor(4) as pool:
    assert list(pool.map(check,batch*8))==first*8
def poison(*args):
    ctypes.c_double.from_address(args[-2]).value=float('nan')
    return 0
for n,mod,fn,original,call in batch[:2]:
    ref=original(*call)
    for stub in [None,lambda *args:1,poison]:
        with patch.object(mod,n,stub):
            assert all(np.array_equal(x,y) for x,y in zip(fn(*call),ref))
            tests.append('safe_fallback')
    for err in [MemoryError,KeyboardInterrupt]:
        with patch.object(mod,n,side_effect=err):
            try:fn(*call)
            except err:tests.append(err.__name__)
            else:raise AssertionError
print(json.dumps(dict(loader_and_fault_checks=tests,serial=len(first),threaded=len(first)*8,worst=max(x[0]for x in first),
    panels=box.calls,touch=touch.counter,hashes=ld.PINNED),indent=2))
