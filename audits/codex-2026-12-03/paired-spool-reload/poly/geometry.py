"""Certify the shipped coated square and observe optional cubic tile restoration."""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import time
from unittest.mock import patch

import numpy as np
import ghost_backend
from ghost_backend.compressed.retained_storage import RetainedOperatorSpool
from ghost_backend.execution import memory_budget
from ghost_backend.execution.options import EFFICIENT_DEFAULTS, cpu_allocation_scope, execution_scope, memory_allocation_scope
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.assembly.native import far, near, table
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified, _process_rss_bytes


def run(args):
    root = Path(next(iter(ghost_backend.__path__)))
    fixture = 'type4_pec_backed_coating.geo'
    snapshot, materials = load_geometry_snapshot(str(root / 'geometry/geometries/material_examples' / fixture), {})
    created = []
    restores = []
    init = RetainedOperatorSpool.__init__
    restore = RetainedOperatorSpool.restore
    def ownership(op):
        ledger = memory_budget.current()
        return dict(operator_type=type(op).__name__, total=op.bytes, resident_property=op.resident_bytes,
                    spooled=op.spooled_payload_bytes, registered_here=(ledger is not None and id(op) in ledger.objects),
                    ledger_owned=(round(ledger.owned()[0]*2**30) if ledger is not None else None))
    def trace_init(obj, operator, directory):
        result = init(obj, operator, directory)
        created.append(dict(bytes=obj.disk_bytes, dofs=operator.n, tile_records=len(obj.records), after_spooling=ownership(operator)))
        return result
    def trace_restore(obj):
        first = dict(bytes=obj.disk_bytes, rss=_process_rss_bytes(), dofs=obj.operator.n, entering=ownership(obj.operator))
        restores.append(first)
        result = restore(obj)
        first.update(loaded=True, retained=result.bytes, tiles=len(result.tiles), after_restore=ownership(result))
        return result
    opts = dict(EFFICIENT_DEFAULTS, factorization='compressed', mesh_strategy='adaptive',
                assembly_threads=1, blas_threads=1)
    started = time.perf_counter()
    with contextlib.ExitStack() as context:
        context.enter_context(patch.object(RetainedOperatorSpool, '__init__', trace_init))
        context.enter_context(patch.object(RetainedOperatorSpool, 'restore', trace_restore))
        context.enter_context(cpu_allocation_scope(1))
        if args.grant is not None:
            context.enter_context(memory_allocation_scope(args.grant))
        context.enter_context(execution_scope(opts,limit_blas=True))
        result = solve_monostatic_rcs_2d_certified(snapshot,[8.0],list(range(0,360,2)),
                  geometry_units='meters',material_base_dir=materials,solver_method='experimental_cpu')
    if 'co_solved_samples' in result:
        rr = result['co_solved_samples']
    else:
        raise ValueError('Missing both monostatic channels')
    fields = np.stack([np.asarray([complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in rr[key]]) for key in ('VV','HH')])
    assert fields.shape == (2,180) and np.isfinite(fields).all()
    if args.fields is not None:
        np.save(args.fields,fields)
    meta = result['metadata']
    return dict(fixture=fixture, frequency_GHz=8.0, angles=180, field_sha256=hashlib.sha256(fields.tobytes()).hexdigest(),
                native=all(f() is not None for f in (far.library,near._dll,table.library)), paired=os.getenv('GHOST_POLYNOMIAL_PAIR', 'off'),
                requested_grant_gib=args.grant, panels=meta.get('panel_count'), max_dofs=meta.get('dense_largest_system'),
                quality_passed=meta.get('quality_gate',{}).get('passed'), certified=meta.get('mesh_convergence_certified'),
                max_residual=meta.get('residual_norm_max'), elapsed_s=time.perf_counter()-started,
                created=created,restored=restores,pair_evidence=meta.get('adaptive_mesh',{}).get('polynomial_pair'))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    p.add_argument('--fields',type=Path)
    p.add_argument('--grant',type=float)
    args = p.parse_args()
    result = run(args)
    args.out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result),flush=True)
