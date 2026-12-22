"""Isolate the workspace of a C-order batch product on real retained operators."""
import sys, json, time, tracemalloc,types
from pathlib import Path
import numpy as np
sys.path.insert(0,'base')
import run,radial,panels
run.h.secrets=types.SimpleNamespace(randbits=lambda bits:4100500)
class Done(Exception):pass
k=sys.argv[2]
sys.argv[3:] = ["both","0",".","timeprobe","1","compressed"]
prior=run.h.HMatrixOperator._validate
def measured(self):
    prior(self)
    x=np.random.default_rng(2026).normal(size=(self.n,256,2)).view(np.complex128).reshape(self.n,256)
    x.setflags(write=False)
    def original():
        raw=self._forward(x,self.order)
        y=np.empty_like(raw)
        y[self.order]=raw
        return y
    ref=original()
    assert np.array_equal(self.matmul(x),ref)
    for tag,fn in [('prior',original),('scatter',lambda:self.matmul(x))]:
        tracemalloc.start()
        y=fn()
        _,peak=tracemalloc.get_traced_memory()
        tracemalloc.stop()
        assert np.array_equal(y,ref)
        print(json.dumps(dict(key=k,method=tag,n=self.n,peak=peak,batch=x.nbytes,digest=run.sha(y))),flush=True)
        del y
    raise Done()
run.h.HMatrixOperator._validate=measured
try:
    run.entry(k,'both',0,Path('.'),'timeprobe',1)
except Done: pass
else:raise AssertionError('no operator measured')
