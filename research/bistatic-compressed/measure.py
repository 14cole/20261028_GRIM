"""Compare fixed P1 bistatic Dense and Compressed using complete fresh processes.

python measure.py --raw /tmp/bistatic-scale --panels 1536 --label first --mode dense
python measure.py --raw /tmp/bistatic-scale --panels 1536 --label second --mode compressed
python measure.py --raw /tmp/bistatic-scale --score --summary results/scale.json
"""
from argparse import ArgumentParser
from contextlib import ExitStack
from itertools import product
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
INC = list(range(-180, 180, 2))
# Coprime stride permutes all 181 angles, covering off-backscatter and signed angles.
OBS = [float(2 * ((79 * i) % 181) - 180) + 0.375 for i in range(181)]
FREQ = 12.0
BUDGET = 8.0

def write(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + '\n')


def solve(args, prefix):
    import numpy as np
    import scipy
    sys.path.insert(0, str(ROOT / 'tools/GHOST'))
    from ghost_backend.compressed.hmatrix_factor import HMatrixFactor
    from ghost_backend.execution import options
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.linalg.dense import DenseFactor
    from ghost_backend.runs.inputs import load_geometry_snapshot
    from ghost_backend.twod import fields
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.twod.solver import solve_bistatic_rcs_2d_survey

    fixture = ROOT / 'tools/GHOST/ghost_backend/geometry/geometries/material_examples/type3_bulk_dielectric.geo'
    geom, material_dir = load_geometry_snapshot(str(fixture), {})
    assert args.panels % 4 == 0
    seg, = geom['segments']
    seg['properties'][1] = str(args.panels // 4)
    # Scale only the packaged shape. The public input and material units remain metres.
    for p in seg['point_pairs']:
        for key in ('x1', 'y1', 'x2', 'y2'):
            p[key] = 4.0 * p[key]
    profile = dict(options.automatic_run('bistatic')['execution_options'], factorization=args.mode,
                   basis_order=1, mesh_grading=False, assembly_threads=1, blas_threads=1,
                   ram_budget_gib=BUDGET)
    run_args = dict(geometry_snapshot=geom, material_base_dir=material_dir, geometry_units='meters',
                    frequencies_ghz=[FREQ], incidence_angles_deg=INC, observation_angles_deg=OBS)
    record = dict(fixture='shipped dielectric square; all coordinates scaled by 4, 0.4 m sides',
                  frequency_ghz=FREQ, panels=args.panels, mode=args.mode, grid=[len(INC), len(OBS)],
                  python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                  os=platform.platform(), cpu_affinity=sorted(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else None,
                  grant_gib=BUDGET, factors=[], operators=[], channels={})
    orig = fields._solve_fields
    def observe_system(mesh, matrix, *a, **kw):
        ev = getattr(matrix, 'evidence', {})
        row = dict(kind=type(matrix).__name__, shape=list(matrix.shape), panels=len(mesh.elements))
        for key in ('far_bytes','near_bytes','retained_bytes','interaction_lists','max_rank'):
            if key in ev:
                row[key] = int(ev[key])
        if isinstance(matrix, np.ndarray):
            row['retained_bytes'] = int(matrix.nbytes)
        record['operators'].append(row)
        return orig(mesh, matrix, *a, **kw)

    def spy_class(cls):
        ctor = cls.__init__
        def spy(self, *a, **kw):
            record['factors'].append(type(self).__name__)
            return ctor(self, *a, **kw)
        return spy

    def first(frequency, result):
        record['first_complete_frequency_seconds'] = time.monotonic() - args.start

    with ExitStack() as stack:
        stack.enter_context(patch.object(fields, '_solve_fields', observe_system))
        for cls in (DenseFactor, HMatrixFactor):
            stack.enter_context(patch.object(cls, '__init__', spy_class(cls)))
        stack.enter_context(options.cpu_allocation_scope(1))
        stack.enter_context(options.execution_scope(profile, memory_budget_gib=BUDGET, limit_blas=True))
        stack.enter_context(compact_samples())
        raw = run_fresh(solve_bistatic_rcs_2d_survey, run_args, profile, 'double', False,
                        frequency_workers=1, on_frequency_complete=first)
    record['public_result_seconds'] = time.monotonic() - args.start
    timing = raw['metadata'].get('runtime_profile', {})
    record['reported_stage_seconds'] = timing.get('stage_seconds', {})
    record['reported_stage_calls'] = timing.get('stage_calls', {})
    expected = list(product(INC, OBS))
    arrays = {}
    for ch in ('VV','HH'):
        chan = raw['metadata']['channel_metadata'][ch]
        rows = raw['co_solved_samples'][ch]
        assert len(rows) == len(expected), (len(rows), len(expected))
        amplitudes = np.empty(len(rows), dtype=np.complex128)
        for j, (row, wanted) in enumerate(zip(rows,expected)):
            assert (row['theta_inc_deg'], row['theta_scat_deg']) == wanted
            assert row['frequency_ghz'] == FREQ
            amplitudes[j] = complex(row['rcs_amp_real'],row['rcs_amp_imag'])
        assert np.all(np.isfinite(amplitudes)) and np.max(np.abs(amplitudes)) > 0
        arrays[ch] = amplitudes.reshape(len(INC),len(OBS))
        record['channels'][ch] = dict(backend=chan['linear_backend'], condition=chan['condition_est_max'],
                                      residual=chan['residual_norm_max'], passed=bool(chan['quality_gate']['passed']))
        assert record['channels'][ch]['passed'] and chan['polynomial_degree'] == 1
    expected_factor = 'HMatrixFactor' if args.mode == 'compressed' else 'DenseFactor'
    assert record['factors'] == [expected_factor]*2, record['factors']
    assert len(record['operators']) == 2, record['operators']
    for op in record['operators']:
        assert op['panels'] == args.panels and op['shape'] == [2*args.panels]*2, op
        if args.mode == 'compressed':
            assert op['kind'] == 'HMatrixOperator' and op['far_bytes'] > 0 and op['interaction_lists'] > 0, op
    np.savez(prefix.with_suffix('.npz'), incidences=INC, receivers=OBS, **arrays)
    record['status'] = 'passed'
    write(prefix.with_suffix('.json'), record)


def launch(args,prefix):
    import psutil
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', GHOST_TILE_PROCESSES='0')
    t = time.monotonic()
    command = [sys.executable,__file__, '--child','--raw',str(args.raw),'--mode',args.mode,'--panels',str(args.panels),
               '--label',args.label,'--start',str(t)]
    peak = 0
    with prefix.with_suffix('.log').open('w') as log:
        proc = subprocess.Popen(command, env=env, stdout=log, stderr=subprocess.STDOUT)
        root = psutil.Process(proc.pid)
        while proc.poll() is None:
            try:
                total = root.memory_info().rss
                for p in root.children(recursive=True):
                    try:
                        total += p.memory_info().rss
                    except psutil.NoSuchProcess:
                        pass
                peak = max(peak, total)
            except psutil.NoSuchProcess:
                pass
            time.sleep(.025)
    metrics = dict(wall_seconds=time.monotonic()-t, sampled_peak_tree_mib=peak/1024**2,
                   peak_sample_period_s=.025, exit_code=proc.returncode)
    write(prefix.with_suffix('.timing.json'),metrics)
    if proc.returncode:
        print(prefix.with_suffix('.log').read_text(),file=sys.stderr)
        sys.exit(proc.returncode)
    print(prefix.name, metrics, flush=True)


def summarize(args):
    import numpy as np
    rows = []
    for p in sorted(args.raw.glob('*.timing.json')):
        stem = p.name.removesuffix('.timing.json')
        row = dict(run=stem, **json.loads(p.read_text()))
        if not row['exit_code']:
            row.update(json.loads((args.raw / (stem+'.json')).read_text()))
        rows.append(row)
    for n in sorted({r['panels'] for r in rows if r.get('status')=='passed'}):
        group = [r for r in rows if r.get('panels')==n]
        ref = next(r for r in group if r['mode']=='dense')
        with np.load(args.raw/(ref['run']+'.npz')) as d:
            for r in group:
                with np.load(args.raw/(r['run']+'.npz')) as z:
                    for k in ('incidences','receivers'):
                        assert np.array_equal(d[k], z[k])
                    r['max_complex_difference_over_dense_peak'] = {
                        k:float(np.max(np.abs(z[k]-d[k]))/np.max(np.abs(d[k]))) for k in ('VV','HH')}
                    assert max(r['max_complex_difference_over_dense_peak'].values()) < 1e-8, r
    write(args.summary, rows)
    for r in rows:
        print(r['run'],r['exit_code'],round(r['wall_seconds'],2),round(r['sampled_peak_tree_mib'],1),r.get('max_complex_difference_over_dense_peak'))


if __name__ == '__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--raw',required=True,type=Path)
    parser.add_argument('--panels',type=int,default=1536)
    parser.add_argument('--mode',choices=('compressed','dense'),default='dense')
    parser.add_argument('--label',default='trial')
    parser.add_argument('--child',action='store_true')
    parser.add_argument('--score',action='store_true')
    parser.add_argument('--summary',type=Path)
    parser.add_argument('--start',type=float)
    args=parser.parse_args()
    args.raw.mkdir(parents=True,exist_ok=True)
    prefix=args.raw/f'{args.panels}_{args.label}_{args.mode}'
    if args.score:
        summarize(args)
    elif args.child:
        solve(args,prefix)
    else:
        launch(args,prefix)
