"""Isolated dispatch test of the three reviewed Opus functions at the pinned hash."""
import hashlib,io,sys,time,threading
from pathlib import Path
from types import SimpleNamespace as Box
import numpy as np
sys.path.insert(0,'tools/GHOST')
from ghost_backend.execution.errors import OperatorIntegrityError
from ghost_backend.compressed.hmatrix import HMatrixRejected
raw=Path('o/prototype/nested.py').read_bytes()
if hashlib.sha256(raw).hexdigest()!='03af3da6bf5ed9ee3506def8766887f1cb7ae2ac7a5f53758ad146d57b42803d':
    raise ValueError('revision mismatch')
s=raw.decode()
class Unsupported(Exception): pass
env=dict(time=time,np=np,Plan=lambda *a:object(),_trim=lambda:None,Unsupported=Unsupported)
exec(s[s.index('def _release(target)'):s.index('class Plan:')],env)
for first,second in [(None,None),(HMatrixRejected,None),(MemoryError,None),(np.linalg.LinAlgError,None),
                     (HMatrixRejected,HMatrixRejected),(OperatorIntegrityError,None),(KeyboardInterrupt,None)]:
    calls=[]
    target=Box(ledger=Box(bytes=0),seed=175,bytes=0,evidence={})
    spool=Box(records={},file=io.BytesIO(),lock=threading.Lock(),near_bytes=0,far_bytes=0)
    def lists(oracle,targets,plan,stats):
        calls.append(plan is not None)
        assert not spool.records and not spool.file.getvalue() and target.ledger.bytes==0
        target.ledger.bytes=target.bytes=123
        spool.records[1]=True
        spool.file.write(b'probe')
        err=first if plan else second
        if err:raise err('probe')
    raised=None
    try:env['assemble'](Box(partner_spool=spool),[target],lists)
    except BaseException as e:raised=type(e)
    retry=first in (HMatrixRejected,MemoryError,np.linalg.LinAlgError)
    assert calls==([True,False] if retry else [True])
    assert raised is (second if retry else first)
print('7 dispatch probes passed')
