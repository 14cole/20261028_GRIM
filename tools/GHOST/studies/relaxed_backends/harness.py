"""One solve in a fresh process, with dB-error metrics against a saved reference.

  python studies/relaxed_backends/harness.py CASE METHOD [--save F.npz] [--ref F.npz] [--json F.json]

METHOD is ``dense``, ``compressed`` (production H-matrix) or any factorization
the plugin understands. ``--plugin path.py:function`` is called before the
solve with the parsed arguments, so an experiment can patch module constants
without touching the package.

Cases are the names of scripts/benchmark_twod_asymmetric.py, or
``airfoil:GHZ``, ``foil:GHZ``, ``kite:GHZ``, ``blob:GHZ``, ``trap:GHZ`` ... for
the same shape at another frequency. ``airfoil`` is the unmodified geometry.
``layers:GHZ``, ``plates:GHZ`` and ``comb:GHZ`` are crowded scenes of this study
(``crowded``), 4, 2 and 6 wavelengths long at 1 GHz.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import resource
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts')]
LEVELS = (30, 40, 50, 60)


def crowded(name):
    """Scenes with much contour in little space: a body under three coats, eight plates side by side, a comb."""
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    unit = .299792458

    def box(width, height, y=0.):
        return np.array([[-width/2, y-height/2], [-width/2, y+height/2], [width/2, y+height/2], [width/2, y-height/2]])
    if name == 'layers':
        parts = [('3 0 0 1 0', box(4.3, 1.3)), ('5 0 0 1 2', box(4.2, 1.2)), ('5 0 0 2 3', box(4.1, 1.1)), ('4 0 0 3 0', box(4, 1))]
    elif name == 'plates':
        parts = [('2 0 0 0 0', box(2, .02, .06*i)) for i in range(8)]
    else:
        teeth = [[.3*i+dx, y] for i in range(20) for dx, y in ((0, .2 if i else 0), (0, 3), (.18, 3), (.18, .2 if i < 19 else 0))]
        parts = [('2 0 0 0 0', np.array(teeth))]
    text = 'Title: %s\n\n' % name
    for i, (properties, points) in enumerate(parts):
        points = points*unit
        rows = ['%.12g %.12g %.12g %.12g' % (*a, *b) for a, b in zip(points, np.roll(points, -1, 0))]
        text += 'Segment: s%d %s\nproperties: %s\n%s\n\n' % (i, properties[0], properties, '\n'.join(rows))
    text += 'IBCS_Resistances:\n\nDielectrics:\n1 4 -.2 1 0\n2 2.5 -.04 1.3 -.02\n3 3 -.1 1 0\n'
    return build_geometry_snapshot(*parse_geometry(text))


def snapshot(case):
    import benchmark_twod_asymmetric as b
    name, _, value = case.partition(':')
    if name in ('layers', 'plates', 'comb'):
        return crowded(name), None, float(value or 1), 'meters'
    if not value:
        return b.geometry(name)
    if name == 'airfoil':
        from ghost_backend.runs.inputs import load_geometry_snapshot
        shot, directory = load_geometry_snapshot(str(ROOT/'ghost_backend/airfoil.geo'), {})
        return shot, directory, float(value), 'inches'
    base = {'foil': 'foil', 'kite': 'kite3', 'blob': 'blob3', 'trap': 'trap'}.get(name, name)
    shot, directory, _, units = b.geometry(base)
    return shot, directory, float(value), units


def field_metrics(fields, reference):
    """Per polarization: peak-normalized complex error and dB errors by level below peak."""
    out = {}
    f, r = np.asarray(fields).reshape(-1, 2), np.asarray(reference).reshape(-1, 2)
    if f.shape != r.shape:
        raise ValueError('field shapes differ')
    for column, pol in enumerate(('VV', 'HH')):
        a, b = f[:, column], r[:, column]
        peak = np.abs(b).max()
        with np.errstate(divide='ignore', invalid='ignore'):
            db = np.abs(20*np.log10(np.abs(a)/np.abs(b)))
            level = 20*np.log10(np.abs(b)/peak)
        row = dict(peak_error=float(np.abs(a-b).max()/peak), db_all=float(np.max(db)),
                   deepest_null_db=float(level.min()))
        for depth in LEVELS:
            keep = level >= -depth
            row['db_%d' % depth] = float(np.max(db[keep]))
        out[pol] = row
    return out


def solve(case, method, threads=4, degree=1, angles=361, batch=256, condition=False, mirror=False, options=None,
          checked=False):
    from ghost_backend.execution import memory_budget
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.runs.controls import run_control_options
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_monostatic_rcs_2d_certified
    shot, directory, frequency, units = snapshot(case)
    grid = np.linspace(0., 360., angles).tolist()
    opts = dict(basis_order=degree, mesh_strategy='global', factorization=method,
                assembly_threads=threads, blas_threads=threads, angle_batch_size=batch,
                rhs_compression='auto', dense_residual_storage='memory')
    if checked:         # as the GUI and the run scripts do: the solver finds a converged mesh
        opts = dict(run_control_options(dict(factorization=method)), assembly_threads=threads, blas_threads=threads)
    opts.update(options or {})
    if not mirror and not checked:
        os.environ['GHOST_2D_MIRROR_LU'] = '0'
    plans, record = [], memory_budget.record_plan
    memory_budget.record_plan = lambda plan: (plans.append(plan or {}), record(plan))[1]
    common = dict(material_base_dir=directory, geometry_units=units, max_panels=200000)
    start, cpu = time.perf_counter(), time.process_time()
    with execution_scope(opts, limit_blas=True), compact_samples():
        if checked:
            result = solve_monostatic_rcs_2d_certified(shot, [frequency], grid, **common)
        else:
            result = solve_monostatic_rcs_2d(shot, [frequency], grid, compute_condition_number=condition,
                                             strict_quality_gate=False, **common)
    wall, cpu = time.perf_counter()-start, time.process_time()-cpu
    samples, meta = result['samples'], result['metadata']
    fields = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in samples])
    pols = [s['polarization'] for s in samples[:2]]
    if pols != ['VV', 'HH'] or len(fields) != 2*angles or not np.isfinite(fields).all():
        raise ValueError('invalid fields or channel ordering')
    report = dict(case=case, method=method, degree=degree, threads=threads, angles=angles, seconds=wall,
        cpu_seconds=cpu, peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
        dofs=meta['dense_largest_system'], panels=meta.get('panel_count'), backend=meta['linear_backend'],
        formulation=meta.get('formulation'), stages=meta['runtime_profile']['stage_seconds'],
        condition=meta.get('condition_est_max'), residual=meta.get('residual_norm_max'),
        gate=meta['quality_gate'].get('passed'))
    if checked:
        report['meshes'] = [[s['polynomial_degree'], s.get('nodes'), s['seconds']] for s in (meta.get('adaptive_mesh') or {}).get('steps', [])]
        report['handed_over'] = [x for x in meta.get('information', []) if 'default operator' in x]
    memory_budget.record_plan = record
    planned = [p['peak_bytes'] for p in plans if 'peak_bytes' in p]
    report['planned_mib'] = max(planned)/2**20 if planned else None
    factors = meta.get('compressed_factors') or []
    if factors:
        report['operator_bytes'] = sum(f['compressed'].get('retained_bytes', 0) for f in factors)
        report['inverse_bytes'] = sum(f['preconditioners'][-1].get('bytes', 0) for f in factors if f.get('preconditioners'))
        report['inverse_max_rank'] = max([p.get('max_rank', 0) for f in factors for p in f.get('preconditioners', [])] or [0])
        report['coefficients'] = sum(f['compressed'].get('geometry_coefficients', 0) or 0 for f in factors)
        report['factors'] = factors
    return report, fields, result


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('case'); p.add_argument('method')
    p.add_argument('--threads', type=int, default=4)
    p.add_argument('--degree', type=int, default=1)
    p.add_argument('--angles', type=int, default=361)
    p.add_argument('--batch', type=int, default=256)
    p.add_argument('--condition', action='store_true')
    p.add_argument('--checked', action='store_true',
                   help='find a converged mesh as the GUI and the run scripts do; --degree and --batch do not count then')
    p.add_argument('--mirror', action='store_true', help='keep the dense reflection LU enabled')
    p.add_argument('--plugin'); p.add_argument('--param', action='append', default=[], help='NAME=VALUE for the plugin')
    p.add_argument('--save'); p.add_argument('--ref'); p.add_argument('--json')
    p.add_argument('--verbose', action='store_true', help='keep per-factor evidence in the report')
    a = p.parse_args()
    a.param = dict(x.split('=', 1) for x in a.param)
    if a.plugin:
        path, _, name = a.plugin.partition(':')
        spec = importlib.util.spec_from_file_location('plugin_'+Path(path).stem, path)
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        getattr(module, name or 'install')(a)
    report, fields, _ = solve(a.case, a.method, a.threads, a.degree, a.angles, a.batch, a.condition, a.mirror,
                              checked=a.checked)
    report['param'] = a.param
    if not a.verbose:
        report.pop('factors', None)
    if a.ref:
        with np.load(a.ref) as ref:
            report['error'] = field_metrics(fields, ref['fields'])
    if a.save:
        np.savez(a.save, fields=fields)
    text = json.dumps(report, indent=1, default=float)
    if a.json:
        Path(a.json).write_text(text+'\n')
    print(text)


if __name__ == '__main__':
    main()
