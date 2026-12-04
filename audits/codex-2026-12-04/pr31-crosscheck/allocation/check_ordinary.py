"""Exercise the same grant on the new-matrix and final disk-spool checks.
Readings are deterministic, as if no memory pressure occurred elsewhere.
The mock distinguishes program baseline RSS from this frequency's live bytes.
"""
import argparse
import json
import sys
from contextlib import ExitStack
from unittest.mock import patch
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('tree', type=Path)
args = parser.parse_args()
sys.path.insert(0, str(args.tree / 'tools/GHOST'))
from ghost_backend.execution import dense_memory as dm, memory, memory_budget as mb, options
from ghost_backend.twod import solver
from ghost_backend.linalg.residual_spool import ResidualSpool
from ghost_backend.compressed import worker_pool
from types import SimpleNamespace

MIB = 2**20
n = 2048
matrix_bytes = 16 * n * n
rows = min(n, max(ResidualSpool.min_block_rows, ResidualSpool.block_bytes // (16*n)))
spool_bytes = 2*16*n*rows
one_rhs_min = 64*MIB + dm.RHS_BYTES_PER_DOF*n + spool_bytes
class Matrix:
    nbytes = matrix_bytes
    def __len__(self):
        return n

def simulate(base, live, grant, floor=128, trim_drop=0):
    sample = SimpleNamespace(rss=base*MIB)
    plan = dict(model=dm.MODEL, system_dofs=n, residual_storage='disk', angle_batch_size=1,
                process_baseline_bytes=128*MIB, process_geometry_bytes=floor*MIB,
                residual_spool_workspace_bytes=spool_bytes)
    with ExitStack() as s:
        s.enter_context(patch.object(mb, 'process_memory', side_effect=lambda: (sample.rss, None)))
        s.enter_context(patch.object(solver, '_process_rss_bytes', side_effect=lambda: sample.rss))
        s.enter_context(patch.object(solver, '_detect_available_gb', return_value=8.0))
        s.enter_context(patch.object(memory, 'windows_available_commit_bytes', return_value=None))
        s.enter_context(patch.object(memory, 'windows_system_commit', return_value=None))
        s.enter_context(patch.object(worker_pool, 'retained_bytes', return_value=0))
        s.enter_context(options.execution_scope(dict(options.EFFICIENT_DEFAULTS, ram_budget_gib=grant/1024)))
        s.enter_context(options.execution_scope(dict(options.EFFICIENT_DEFAULTS, factorization='dense')))
        s.enter_context(options.memory_allocation_scope(grant/1024, serial_result_allowance=True))
        state = s.enter_context(mb.scope())
        state.stable()
        mb.record_plan(plan)
        sample.rss = live*MIB
        released=s.enter_context(patch.object(memory, 'release_free_heap', side_effect=lambda: setattr(sample,'rss',sample.rss-trim_drop*MIB)))
        try:
            dm.admit_regional_matrices(n)
            preflight = 'admitted'
        except MemoryError as exc:
            preflight = str(exc)
        sample.rss += matrix_bytes
        try:
            dm.admit_spool(Matrix())
            final = 'admitted'
        except MemoryError as exc:
            final = str(exc)
        return dict(baseline_mib=base, initial_live_mib=live, grant_mib=grant, floor_mib=floor,
                    matrix_mib=matrix_bytes/MIB, min_workspace_mib=one_rhs_min/MIB, preflight=preflight,
                    predicted_rss_after_matrix_mib=sample.rss/MIB, spool=final, trim_calls=released.call_count,
                    preflight_checks=[x['admitted'] for x in state.events])

print(json.dumps([simulate(100,215,445),simulate(280,395,445),simulate(280,395,445,trim_drop=128),simulate(100,280,415,trim_drop=96),simulate(280,280,490, floor=384)], indent=2))
