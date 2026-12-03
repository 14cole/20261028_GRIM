"""Discriminate actual ledger admission after a loaded TM partner is spooled a second time."""
import argparse
import gc
import json
from pathlib import Path
import tempfile
from time import perf_counter

import numpy as np
from pressure import Coefficients, MIB
from ghost_backend.compressed.polarization_cache import build_pair
from ghost_backend.compressed.retained_storage import RetainedOperatorSpool
from ghost_backend.execution import memory_budget
from ghost_backend.execution.memory import release_free_heap
from ghost_backend.execution.options import execution_scope, memory_allocation_scope

class Pair:
    process_tiles = False
    def __init__(self):
        self.oracles=(Coefficients(),Coefficients())
        self.n=self.oracles[0].n
    def get_with_error(self,rows,cols):
        return [o.get_with_error(rows,cols) for o in self.oracles]

def report(cap):
    source=Pair()
    n=source.n
    xy=np.column_stack((np.arange(n,dtype=float),np.zeros(n)))
    opts=dict(factorization='compressed',blas_threads=1,assembly_threads=1,compressed_storage_mib=cap)
    with tempfile.TemporaryDirectory() as temp, memory_allocation_scope(cap/1024), memory_budget.scope() as state, execution_scope(opts):
        memory_budget.record_plan(dict(model='storage_gate_probe',process_geometry_bytes=128*MIB,
                                      process_baseline_bytes=128*MIB))
        # The true polynomial route saves TE, brings in TM for projection and
        # then also saves TM. Omit the projection/factor/field work to isolate
        # accounting when these files are consumed.
        te,tm=build_pair(source,xy,tile=64,budget=cap*MIB,spool_directory=temp)
        retained_te=RetainedOperatorSpool(te,temp)
        tm.load()
        retained_tm=RetainedOperatorSpool(tm,temp)
        # Focus on the TM restore after its companion TE solve has finished.
        retained_te.close()
        del retained_te,te
        gc.collect()
        release_free_heap()
        assert len(tm.tiles)==0 and tm.loaded and retained_tm.disk_bytes==256*MIB
        initial=dict(cap_mib=cap,dofs=n,disk=retained_tm.disk_bytes,total=tm.bytes,
                     resident_before=tm.resident_bytes,ledger_before=round(state.owned()[0]*2**30),
                     expected_resident=tm.bytes-retained_tm.disk_bytes,heap_return_attempted=True)
        try:
            recovered=retained_tm.restore()
        except MemoryError as exc:
            initial.update(outcome='refused',message=str(exc),remaining_tiles=len(tm.tiles))
        else:
            assert recovered is tm and len(tm.tiles)==4096 and tm.spooled_payload_bytes==0
            initial.update(outcome='restored',resident_after=tm.resident_bytes,ledger_after=round(state.owned()[0]*2**30))
        initial['gate']=state.events[-1]
        return initial
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('cap_mib',type=int)
    ap.add_argument('out',type=Path)
    args=ap.parse_args()
    start=perf_counter()
    result=report(args.cap_mib)
    result['elapsed_s']=perf_counter()-start
    args.out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result),flush=True)
