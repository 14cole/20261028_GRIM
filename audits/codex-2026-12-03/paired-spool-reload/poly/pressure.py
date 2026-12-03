"""Exercise storage/restore of a retained cubic operator with synthetic high-rank coefficients.

The allocation, spool format, hash verification and admission functions come from GHOST.
Run each condition in a fresh process. The matrix contains synthetic coefficients.
"""
import argparse
import gc
import json
from pathlib import Path
import tempfile
import time

import numpy as np
from ghost_backend.compressed.operator import StreamedOperator
from ghost_backend.compressed.retained_storage import RetainedOperatorSpool
from ghost_backend.execution import memory_budget
from ghost_backend.execution.memory import release_free_heap
from ghost_backend.execution.options import execution_scope, memory_allocation_scope
from ghost_backend.twod.solver import _process_rss_bytes

MIB = 1024**2

class Coefficients:
    n = 4096
    process_tiles = False
    dropped_routes = 0
    def __init__(self):
        self.calls = self.entries = 0
    def get_with_error(self, rows, cols):
        self.calls += 1
        self.entries += len(rows)*len(cols)
        a = np.sin((rows[:, None]+1)*(cols[None, :]+1)*.091)
        return a.astype(complex), np.zeros_like(a)

def test(cap, trim):
    source = Coefficients()
    xy = np.column_stack((np.arange(source.n,dtype=float),np.zeros(source.n)))
    options = dict(factorization='compressed',assembly_threads=1,blas_threads=1,compressed_storage_mib=cap)
    with tempfile.TemporaryDirectory() as directory, memory_allocation_scope(cap/1024), memory_budget.scope() as ledger, execution_scope(options):
        memory_budget.record_plan(dict(model='storage_gate_probe',process_geometry_bytes=128*MIB,
                                      process_baseline_bytes=128*MIB))
        op = StreamedOperator(source,xy,tile=64,budget=cap*MIB)
        raw = RetainedOperatorSpool(op,directory)
        assert not op.tiles and raw.operator is op and raw.disk_bytes == 256*MIB
        gc.collect()
        before = _process_rss_bytes()
        if trim:
            release_free_heap()
        report = dict(dofs=source.n, cap_mib=cap, tile_width=64, disk_bytes=raw.disk_bytes,
                      before_restore_tile_count=len(op.tiles), resident_operator_bytes=op.resident_bytes,
                      entry_rss=ledger.baseline_rss, released_rss=before, gate_rss=_process_rss_bytes(),
                      external_release=trim, stage_before='stored complete operator; cleared tiles')
        try:
            restored = raw.restore()
        except MemoryError as ex:
            report.update(outcome='refused',error=str(ex),spool_closed=raw.file is None, tiles_remaining=len(op.tiles))
        else:
            assert restored is op and len(restored.tiles)==4096 and restored.spooled_payload_bytes==0
            report.update(outcome='restored',tile_count=len(restored.tiles),resident_restored=restored.resident_bytes)
        report['last_gate'] = ledger.events[-1]
        return report

if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('cap_mib',type=int)
    p.add_argument('out',type=Path)
    p.add_argument('--external-release',action='store_true')
    args=p.parse_args()
    start=time.perf_counter()
    result=test(args.cap_mib,args.external_release)
    result['elapsed_s']=time.perf_counter()-start
    args.out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result),flush=True)
