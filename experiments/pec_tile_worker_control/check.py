"""Compare complete production surveys with a deliberately small regional tile width."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np


def run(root, output):
    import observe_workers
    sys.path.insert(0, str(root / 'tools' / 'GHOST'))
    from ghost_backend.compressed import operator, tile_processes, worker_pool
    from ghost_backend.execution.options import cpu_allocation_scope, execution_scope, EFFICIENT_DEFAULTS
    from ghost_backend.runs.inputs import load_geometry_snapshot
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey
    from ghost_backend.twod.assembly.native import far, near, table

    output.mkdir(parents=True, exist_ok=False)
    os.environ['REGIONAL_TEST_DIRECTORY'] = str(output.resolve())
    fixture = root / 'tools/GHOST/ghost_backend/geometry/geometries/material_examples/type4_pec_backed_coating.geo'
    snapshot, materials = load_geometry_snapshot(str(fixture), {})
    for row in snapshot['segments']:
        row['properties'][1] = '20'
    plans = []
    old_prepare = tile_processes.prepare
    old_init = operator.StreamedOperator.__init__

    def measure(oracle, operators):
        grant, payload = old_prepare(oracle, operators)
        plans.append(dict(oracle=type(oracle).__name__, dofs=oracle.n,
                          groups=len(operators[0].groups), granted=grant,
                          reciprocal=operator.reciprocal_enabled(oracle)))
        return grant, payload

    def small_tile(self, oracle, coordinates, *args, **kwargs):
        # 16 is a supported StreamedOperator tile size. This isolates the
        # process-pool path without increasing panel count for an unrelated
        # desktop timing. All eligibility thresholds are production values.
        kwargs['tile'] = 16
        return old_init(self, oracle, coordinates, *args, **kwargs)

    opts = dict(EFFICIENT_DEFAULTS, factorization='compressed', mesh_strategy='global',
                mesh_grading=False, basis_order=1, assembly_threads=2, blas_threads=2,
                compressed_storage_mib=512, ram_budget_gib=4)
    with ExitStack() as stack:
        stack.enter_context(patch.object(operator.StreamedOperator, '__init__', small_tile))
        stack.enter_context(patch.object(tile_processes, 'prepare', measure))
        stack.enter_context(patch.object(tile_processes, '_tile', observe_workers.temporary_tile))
        stack.enter_context(patch.object(worker_pool, 'run_tile', observe_workers.leased_tile))
        stack.enter_context(cpu_allocation_scope(2))
        stack.enter_context(execution_scope(opts, limit_blas=True))
        result = solve_monostatic_rcs_2d_survey(snapshot, [1.0], list(range(0,360,2)),
            geometry_units='meters', material_base_dir=materials, solver_method='experimental_cpu')
    fields = {}
    for pol, ch in [('TE', 'VV'), ('TM', 'HH')]:
        rows = result['co_solved_samples'][ch]
        fields[pol] = np.array([complex(row['rcs_amp_real'], row['rcs_amp_imag']) for row in rows])
        fields[pol + '_residual'] = np.array([row['linear_residual'] for row in rows])
        assert len(rows) == 180 and np.isfinite(fields[pol]).all()
    np.savez(output / 'fields.npz', **fields)
    worker_tasks = {}
    for source in sorted(output.glob('worker-*.jsonl')):
        visits = [json.loads(line) for line in source.read_text().splitlines()]
        worker_tasks[source.stem] = dict(completed_tasks=len(visits),
            reciprocal_two_direction_tasks=sum(2 in v for v in visits),
            reciprocal_single_direction_tasks=sum(1 in v for v in visits))
    meta = result['metadata']
    record = dict(plans=plans, workers=worker_tasks, field_shape=fields['TE'].shape,
                  gate=meta['quality_gate']['passed'], residual=meta['residual_norm_max'],
                  panels=meta['panel_count'], system_dofs=meta['dense_largest_system'],
                  native_loaded=dict(far=far.library() is not None, near=near._dll() is not None,
                                     table=table.library() is not None))
    (output / 'scalars.json').write_text(json.dumps(record))
    print(json.dumps(record), flush=True)
    assert record['gate'] and all(record['native_loaded'].values())
    assert plans and all(p['granted']==2 and p['reciprocal'] and p['groups']>=16 for p in plans)
    assert len(worker_tasks)==2 and all(v['reciprocal_two_direction_tasks'] for v in worker_tasks.values())


def compare(first, second):
    a=np.load(first/'fields.npz'); b=np.load(second/'fields.npz')
    errors={key:float(np.max(np.abs(a[key]-b[key]))/max(np.max(np.abs(a[key])),1e-300)) for key in ('TE','TM')}
    residual_difference=max(float(np.max(np.abs(a[key]-b[key]))) for key in ('TE_residual','TM_residual'))
    print(json.dumps(dict(field_relative_error=errors, maximum_residual_difference=residual_difference,
        fields_byte_identical=all(a[k].tobytes()==b[k].tobytes() for k in ('TE','TM')))), flush=True)
    assert max(errors.values())<1e-10 and residual_difference<1e-10


if __name__=='__main__':
    command, a, b = sys.argv[1:]
    if command=='run':
        run(Path(a).resolve(), Path(b).resolve())
    else:
        assert command=='compare'
        compare(Path(a),Path(b))
