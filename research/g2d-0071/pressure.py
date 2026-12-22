"""Acceptance and refusal semantics on a synthetic identity. No live threshold changes."""
import sys, json
from types import SimpleNamespace as NS
import numpy as np
sys.path.insert(0,'stable')
from ghost_backend.compressed.factor import CompressedFactor as CF, HierarchicalRejected
from ghost_backend.compressed.hmatrix import _multi_transmission
results=[]
die={'r_m':0,'r_p':1}
metal={'r_m':-1,'r_p':0}
for ifaces,expected in [([],False),([die],False),([metal,die],False),([die,die],True),([die,metal,die],True)]:
    assert _multi_transmission(dict(ifaces=ifaces)) is expected
    results.append('layout')
for tag,err in [('transmission',None),('sheet',None),('on_limit',None),('memory',MemoryError),
                ('cancel',KeyboardInterrupt),('bad',HierarchicalRejected),('nan',HierarchicalRejected),
                ('nan_after',HierarchicalRejected)]:
    stub=CF.__new__(CF)
    stub.event={'max_backward_error':0.}
    stub.a=NS(transmission_check=tag!='sheet',matmul=lambda x:x.copy())
    calls=[]
    def gate():
        if tag=='cancel':raise KeyboardInterrupt
    def inv(x,solve,trans):
        calls.append(1)
        if tag=='memory':raise MemoryError
        return x
    stub.checkpoint=gate
    stub.factor=NS(apply=inv)
    b=np.ones((7,6),complex)
    x=b.copy()
    x[1,0]+=1.e-13
    e=x-b
    stub._sheet_errors=lambda *args:np.array([np.nan if tag=='nan' else 1.e-15 if tag=='on_limit' else 1.e-13])
    stub.reconstruction_errors=lambda *args: (np.array([2.e-12 if tag=='bad' else np.nan if tag=='nan_after' else 0.]),None)
    try:stub._sheet_refine(x,b,e)
    except BaseException as caught:
        if err is None or not isinstance(caught,err):raise
        results.append(tag+' '+type(caught).__name__)
    else:
        assert err is None
        if tag=='transmission':assert len(calls)==1 and np.array_equal(x,b)
        else:assert not calls
        results.append(tag)
print(json.dumps(results))
