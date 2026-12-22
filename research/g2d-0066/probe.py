"""Small deterministic ownership, fallback and QR workspace trials. Run once per implementation."""
import hashlib,sys,json,tracemalloc
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from ghost_backend.linalg import sweep

class Identity:
    tolerance=1e-12
    def __len__(self):return self.n
    def __matmul__(self,b):return b.copy()
class Factor:
    def __init__(self,n):
        self.a=Identity()
        self.a.n=n
        self.event=dict(max_backward_error=0.,max_relative_residual=0.)
        self.diagnostics=None
    def solve(self,b):return b.copy()
    def checkpoint(self):pass
    def physical_errors(self,x,b,r):
        return np.max(np.abs(r),axis=0)/np.maximum(np.max(abs(b),axis=0),1e-300)
def trial(label,n,rank,cols,order,capacity=256):
    rng=np.random.default_rng(162)
    def array(shape):
        return rng.normal(size=shape)+1j*rng.normal(size=shape)
    u=array((n,rank))
    if label=='support':u[:-11]=0
    f=Factor(n)
    span=sweep.SweepBasis(capacity)
    if label=='forced':
        # Emulate a rejected reconstruction by an operator with sampled rows.
        f.reconstruction_errors=lambda x,b,r:(np.full(b.shape[1],1e-8),np.zeros(b.shape[1]))
    dig=hashlib.sha256()
    clean=hashlib.sha256()
    peak=0
    for i,m in enumerate(cols):
        if i and label=='restart':u=array((n,rank))
        b=np.array(u@array((rank,m)),order=order)
        b[:,0]=0.
        b.setflags(write=False)
        before=b.tobytes()
        tracemalloc.start()
        y=sweep.solve(f,b,span,'on')
        peak=max(peak,tracemalloc.get_traced_memory()[1])
        tracemalloc.stop()
        assert before==b.tobytes() and np.isfinite(y).all()
        assert abs(y-b).max()/max(1.,abs(b).max())<1e-12
        dig.update(y.tobytes())
        z=np.ascontiguousarray(y).copy().view(float)
        z[z==0]=0.
        clean.update(z.tobytes())
    r=f.event['sweep_compression']
    if label=='forced':assert r['fallback_columns']==sum(cols)
    if label=='restart':assert r.get('basis_restarts',0)>0
    return dict(label=label,order=order,peak=peak,normalized=clean.hexdigest(),event=r,digest=dig.hexdigest())
cases=[('low',4096,10,[256,105]),('support',640,6,[256,105]),('restart',576,8,[96,96,96],12),
       ('forced',576,7,[96,96]),('zeros',588,0,[256,105]),('rank',544,112,[96]),('wide',128,6,[256])]
res=[trial(k,n,r,cols,o,*rest) for k,n,r,cols,*rest in cases for o in ('C','F')]
for kind in [MemoryError,KeyboardInterrupt]:
    def fail(*a,**kw):raise kind
    original=sweep._sweep_qr
    try:
        sweep._sweep_qr=fail
        a=np.ones((600,80),complex)
        a.setflags(write=False)
        try:sweep.solve(Factor(600),a,sweep.SweepBasis(80),'on')
        except kind:assert np.all(a==1)
        else:raise AssertionError(kind)
    finally:sweep._sweep_qr=original
print(json.dumps(res,allow_nan=False))
