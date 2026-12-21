"""Isolated proof of token lifetime. Uses actual hook code and controlled spools."""
from unittest.mock import patch
from types import SimpleNamespace
from ghost_backend.linalg.dense import DenseFactor
from ownership import *
import json,os
from pathlib import Path
events=[]
def make(*args,**kw):
    return np.empty((100,100),complex,order='F'),{}
def admit(x):
    dm._spool_headroom(x.nbytes)
def stop():
    raise InterruptedError('interrupted')
def capture(a):
    dm.admit_spool(a)
    return events[-1]['owned']
with mb.scope() as o,patch.object(scatter,'assemble_multi',make),patch.object(dm,'admit_spool',admit),patch.object(dm,'_spool_headroom',lambda _:99),trial(events):
    args=(None,None,None,None,None)
    assert not capture(scatter.assemble_multi(*args,destination=object())[0])
    a=scatter.assemble_multi(*args)[0]
    assert not capture(a.copy(order='F')) and not capture(a[:])
    assert capture(a) and not capture(a)
    factor=SimpleNamespace(_spooled_buffer=a,_residual_spool=SimpleNamespace(restore_into=lambda _:stop()))
    try:DenseFactor.restore_original(factor)
    except InterruptedError:pass
    else:raise AssertionError
    assert not capture(a)
    factor._residual_spool=SimpleNamespace(restore_into=lambda _:None)
    DenseFactor.restore_original(factor)
    assert not capture(a)
    b=scatter.assemble_multi(*args)[0]
    assert capture(b)
    factor._spooled_buffer=b
    DenseFactor.restore_original(factor)
    assert capture(b)
    c=scatter.assemble_multi(*args)[0]
    assert capture(c)
    factor._spooled_buffer=c
    o.shared_process=True
    DenseFactor.restore_original(factor)
    assert not capture(c)
print(len(events),'checks')
Path(os.environ['V'],'tokens.json').write_text(json.dumps(events))
