"""Compare two GHOST checkouts on the same host, one fresh process per sweep.

Run from any directory. Pass absolute paths to base and candidate tools/GHOST.
Windows private bytes measure private committed memory in the solver process
tree. Summed RSS can count shared pages more than once.
"""
import argparse
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

CASES = {
    # Input fixture, GHz, RAM GiB, optional segment sizing.
    'trap': ('trap2', [8, 11, 16, 24, 34, 46], 3.28, None),
    'pair': ('rotated80', [6, 9, 14, 18, 25, 32], 3.3, -20),
    'foil': ('airfoil', [.7, 1.05, 1.4, 1.75, 2.1, 2.45], 4.5, None),
    'blob': ('blob3', [1.2, 1.8, 2.4, 3, 4.6, 6.6], 3.45, None),
    # A single dominant job cannot share RAM with the smallest neighbor.
    # Exercise the branch even on four logical slots backed by two cores.
    'trap-tail': ('trap2', [8, 11, 16, 46], 3.2, None),
    'pair-tail': ('rotated80', [6, 8, 11, 32], 3.27, -20),
    'blob-tail': ('blob3', [1.2, 1.8, 2.4, 6.6], 3.42, None),
    'foil-tail': ('airfoil', [.7, 1.05, 2.45], 4.3, None),
    'control': ('rotated80', [.7, 1., 1.25, 1.45, 1.65], 3.2, 94),
}


def solve(root, case, mesh, method, dest):
    sys.path.insert(0, str(root))
    import numpy as np
    from ghost_backend.execution.options import (
        automatic_options, execution_scope, fresh_cpu_budget, blas_core_budget)
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.twod.assembly.native import far, library_path
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    from ghost_backend.runs.inputs import load_geometry_snapshot
    from scripts.benchmark_twod_asymmetric import geometry

    if far.library() is None or not Path(library_path('far')).resolve().is_relative_to(root):
        raise RuntimeError('Missing native far library from selected checkout')
    name, frequencies, budget, size = CASES[case]
    if name == 'airfoil':
        scene, directory = load_geometry_snapshot(str(root/'ghost_backend'/'airfoil.geo'), {})
        units = 'inches'
    else:
        scene, directory, _, units = geometry(name)
    if size is not None:
        for seg in scene['segments']:
            seg['properties'][1] = str(size)
    angles = list(range(361))
    request = dict(geometry_snapshot=scene, material_base_dir=directory, geometry_units=units,
                   frequencies_ghz=frequencies, elevations_deg=angles,
                   compute_condition_number=True, strict_quality_gate=True)
    reference = method == 'reference'
    opts = dict(automatic_options(6. if reference else budget), mesh_strategy=mesh)
    if reference:
        opts.update(factorization='dense', rhs_compression='off', assembly_threads=1, blas_threads=1)
    rows = {}

    def complete(f, result):
        m = result['metadata']
        if f in rows or not m['quality_gate']['passed']:
            raise RuntimeError(f'Duplicate or rejected unit at {f} GHz')
        rows[f] = [m['dense_largest_system'], m['mesh_strategy_used'], m['linear_backend']]

    with compact_samples(), execution_scope(opts, limit_blas=True):
        start = time.perf_counter()
        result = run_fresh(solve_monostatic_rcs_2d, request, opts, 'double', False,
                           frequency_workers=1 if reference else 'auto', on_frequency_complete=complete)
        elapsed = time.perf_counter() - start
    samples = result['samples']
    expected = [(f, a, pol) for f in frequencies for a in angles for pol in ('VV', 'HH')]
    if (set(rows) != set(frequencies) or
            [(s['frequency_ghz'], s['theta_inc_deg'], s['polarization']) for s in samples] != expected):
        raise RuntimeError('Invalid frequency, incidence or polarization coverage')
    field = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in samples])
    if not np.isfinite(field).all():
        raise RuntimeError('Nonfinite field')
    np.save(dest.with_suffix('.npy'), field.reshape(len(frequencies), len(angles), 2))
    plan = result['metadata']['frequency_execution']
    if plan.get('peak_reserved_gib', 0) > opts['ram_budget_gib'] + 1e-9:
        raise RuntimeError('Reservation above budget')
    record = dict(seconds=elapsed, frequencies=frequencies, units=[rows[f] for f in frequencies],
                  method=method, mesh=mesh, cpus=[fresh_cpu_budget(), blas_core_budget()],
                  cap_gib=opts['ram_budget_gib'], mode=plan['mode'], plan=plan)
    dest.with_suffix('.json').write_text(json.dumps(record, indent=2))


def measure(args, method, tag):
    import psutil

    root = args.candidate if method == 'candidate' else args.baseline
    dest = args.out / tag
    env = dict(os.environ, PYTHONPATH=str(root), GHOST_2D_MIRROR_LU='0',
               OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1')
    cmd = [sys.executable, str(Path(__file__).resolve()), args.case, '--mesh', args.mesh,
           '--child', method, '--candidate', str(root), '--out', str(dest)]
    rss = private = count = incomplete = 0
    with subprocess.Popen(cmd, cwd=root, env=env) as proc:
        parent = psutil.Process(proc.pid)
        while proc.poll() is None:
            try:
                mem = [p.memory_info() for p in [parent, *parent.children(recursive=True)]]
                rss = max(rss, sum(m.rss for m in mem))
                if sys.platform == 'win32':
                    private = max(private, sum(m.private for m in mem))
                count += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                incomplete += 1
            time.sleep(.1)
        if proc.returncode:
            raise subprocess.CalledProcessError(proc.returncode, cmd)
    if not count or not rss or (sys.platform == 'win32' and not private):
        raise RuntimeError('Missing process memory measurements')
    record = json.loads(dest.with_suffix('.json').read_text())
    record.update(rss_mib=rss/2**20, private_mib=private/2**20 if private else None,
                  samples=count, incomplete=incomplete)
    return record, dest.with_suffix('.npy')


def benchmark(args):
    import numpy as np

    args.out.mkdir(exist_ok=True, parents=True)
    reference, path = measure(args, 'reference', 'reference')
    exact = np.load(path, allow_pickle=False)
    peak = abs(exact).max(axis=1, keepdims=True)
    if (peak == 0).any() or any(u[2] != 'cpu' for u in reference['units']):
        raise RuntimeError('Invalid dense LU reference')
    records = []
    issues = []
    for pair in range(args.pairs):
        order = ['baseline', 'candidate']
        for method in (order if pair % 2 == 0 else order[::-1]):
            tag = f'{method}-{pair}'
            run, path = measure(args, method, tag)
            if [u[:2] for u in run['units']] != [u[:2] for u in reference['units']]:
                raise RuntimeError('Discretizations differ')
            field = np.load(path, allow_pickle=False)
            error = float(np.max(abs(field-exact)/peak))
            visible = abs(exact) >= 1e-4 * peak
            ratio = field[visible]/exact[visible]
            db = float(np.max(abs(20*np.log10(abs(ratio)))))
            phase = float(np.max(abs(np.angle(ratio, deg=True))))
            below = float((abs(field-exact)/peak)[~visible].max(initial=0))
            run.update(error=error, db=db, phase=phase, below=below, pair=pair)
            if method == 'candidate' and (error > 1e-10 or max(db, phase) > 1e-5 or below > 1.75e-11):
                issues.append(tag + ' exceeds the field criterion')
            if run['private_mib'] and run['private_mib'] > 1024*run['cap_gib']:
                issues.append(tag + ' private committed memory exceeds the allowance')
            records.append(run)
            path.with_suffix('.json').write_text(json.dumps(run, indent=2))
            print(tag, {k:run[k] for k in ('mode','seconds','rss_mib','private_mib','error')}, flush=True)
    changed = sum(a['mode'] == 'parallel' and b['mode'] == 'sequential'
                  for a, b in zip([r for r in records if r['method'] == 'baseline'],
                                  [r for r in records if r['method'] == 'candidate']))
    if args.case.endswith('-tail') and changed != args.pairs:
        issues.append('The runner did not exercise the scheduling change in every pair')
    report = dict(case=args.case, mesh=args.mesh, columns=exact.size, issues=issues,
                  cpus=reference['cpus'], changed_pairs=changed)
    for method in ('baseline', 'candidate'):
        group = [r for r in records if r['method'] == method]
        report[method] = dict(median_s=statistics.median(r['seconds'] for r in group),
                             max_db=max(r['db'] for r in group),
                             max_deg=max(r['phase'] for r in group),
                             max_rss_mib=max(r['rss_mib'] for r in group),
                             max_private_mib=max((r['private_mib'] or 0) for r in group) or None,
                             mode=[r['mode'] for r in group], max_error=max(r['error'] for r in group))
    report['wall_change_pct'] = 100*(report['candidate']['median_s']/report['baseline']['median_s']-1)
    print('FREQUENCY_RESULT', json.dumps(report), flush=True)
    (args.out/'summary.json').write_text(json.dumps(report, indent=2))
    if issues:
        raise RuntimeError(issues)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', choices=CASES)
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--mesh', choices=['global', 'adaptive'], default='global')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--pairs', type=int, default=3)
    parser.add_argument('--child', choices=['baseline', 'candidate', 'reference'], help=argparse.SUPPRESS)
    args = parser.parse_args()
    args.candidate = args.candidate.resolve()
    args.out = args.out.resolve()
    if args.child:
        solve(args.candidate, args.case, args.mesh, args.child, args.out)
    else:
        if not args.baseline or args.pairs < 1:
            parser.error('provide --baseline and at least one pair')
        args.baseline = args.baseline.resolve()
        benchmark(args)
