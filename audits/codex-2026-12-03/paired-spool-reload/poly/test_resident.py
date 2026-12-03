"""Fast operator-lifecycle regression: exits nonzero if a disk-only tile is counted as resident."""
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

import numpy as np
from ghost_backend.compressed.polarization_cache import build_pair
from ghost_backend.compressed.retained_storage import RetainedOperatorSpool
from ghost_backend.execution import memory_budget
from ghost_backend.execution.options import execution_scope, memory_allocation_scope

from restored_partner import Pair, MIB

def exercise():
    pair=Pair()
    n=64
    pair.n=n
    for o in pair.oracles:
        o.n=n
    xy=np.column_stack((np.arange(n),np.zeros(n)))
    samples=[]
    with tempfile.TemporaryDirectory() as temp, memory_allocation_scope(.35), memory_budget.scope() as ledger, execution_scope(dict(factorization='compressed',assembly_threads=1,blas_threads=1)):
        te,tm=build_pair(pair,xy,tile=16,budget=64*MIB,spool_directory=temp)
        del te
        tm.load()
        raw=RetainedOperatorSpool(tm,temp)
        metadata=tm.bytes-raw.disk_bytes
        def sample():
            actual=metadata+sum(x.nbytes for tile in tm.tiles.values() for x in tile if x is not None)
            samples.append((actual,tm.resident_bytes,round(ledger.owned()[0]*2**30)))
        original=memory_budget.admit_reload
        def observe(*args,**kwargs):
            sample()
            return original(*args,**kwargs)
        with patch.object(memory_budget,'admit_reload',observe):
            raw.restore()
        sample()
        return dict(rows=len(samples), unique_actual=len(set(s[0] for s in samples)),
                    mismatch_count=sum(a!=r or r!=q for a,r,q in samples), before=samples[0],
                    after=samples[-1], peak_overcount=max(r-a for a,r,q in samples))
if __name__=='__main__':
    result=exercise()
    print(json.dumps(result),flush=True)
    if len(sys.argv)>1:
        Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+'\n')
    assert result['unique_actual']>2 and result['mismatch_count']==0,result
