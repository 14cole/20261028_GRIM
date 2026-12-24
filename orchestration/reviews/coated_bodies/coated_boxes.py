"""A metal box of 200 x 80 mm, coated all around: which runs does GHOST refuse for their condition number, and are they wrong?

    coated_boxes.py CHECKOUT           condition number of one linear mesh, 20 panels per wavelength
    coated_boxes.py CHECKOUT --error   refused cases: error relative to the peak, against meshes graded by hand (cubic and quadratic elements)
    coated_boxes.py CHECKOUT --raised  refused cases solved as the app does, two meshes compared, but with a limit of 1e9
"""
import json
import os
import subprocess
import sys
import time

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'UPD-032'))
import numpy as np
from contacts import ANGLES, FERRITE, GLASS, IRON, LOSSY, by_hand, coated, text

MATERIALS = {'iron-filled absorber': IRON, 'magnetic absorber': '1 9.0 -0.4 1.8 -1.6', 'lossy magnetic': LOSSY, 'ferrite': FERRITE, 'glass': GLASS, 'lossy foam': '1 1.6 -0.9 1 0'}
SCAN = [(m, d, f) for m in MATERIALS for d in (1, 4) for f in ((.3, .6, 1.) if m == 'ferrite' else (1., 2., 4.))]
REFUSED = [('iron-filled absorber', 2, 4.), ('iron-filled absorber', 4, 3.), ('magnetic absorber', 2, 4.), ('magnetic absorber', 4, 4.), ('ferrite', 2, .6), ('ferrite', 6, .5)]


def run(parts, dielectric, f, order, angles, **options):
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    options = dict(factorization='dense', assembly_threads=1, blas_threads=1, rhs_compression='off', mesh_strategy='global', basis_order=order, **options)
    with execution_scope(options, limit_blas=True):
        result = solve_monostatic_rcs_2d(build_geometry_snapshot(*parse_geometry(text(parts, dielectric))), [f], angles, geometry_units='meters', material_base_dir='.',
                                         strict_quality_gate=False, compute_condition_number=True)
    meta = result['metadata']
    return (np.array([[complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in result['co_solved_samples'][pol]] for pol in ('VV', 'HH')]),
            dict(condition=meta['condition_est_max'], residual=meta['residual_norm_max'], n=meta['dense_largest_system']))


def raised(parts, dielectric, f, strategy):
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.runs.setup import DEFAULT_QUALITY
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
    with execution_scope(dict(factorization='dense', assembly_threads=1, blas_threads=1, rhs_compression='off', mesh_strategy=strategy), limit_blas=True):
        result = solve_monostatic_rcs_2d_certified(build_geometry_snapshot(*parse_geometry(text(parts, dielectric))), [f], ANGLES, geometry_units='meters',
                                                   material_base_dir='.', quality_thresholds=dict(DEFAULT_QUALITY, condition_est_max=1e9))
    meta = result['metadata']
    return (np.array([[complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in result['co_solved_samples'][pol]] for pol in ('VV', 'HH')]),
            f'agree {meta["mesh_convergence_certified"]}, condition {meta["condition_est_max"]:.1e}, {meta["dense_largest_system"]} unknowns')


def worker(error):
    for case in json.loads(sys.stdin.read()):
        if '--raised' in sys.argv:
            name, d, f = case
            parts, lines = coated(.1, .04, d * 1e-3), []
            true, _ = run(by_hand(parts, MATERIALS[name], f, 10, .2), MATERIALS[name], f, 3, ANGLES, mesh_grading=False, enforce_mesh_density=False)
            for strategy in ('global', 'adaptive'):
                field, note = raised(parts, MATERIALS[name], f, strategy)
                off = (np.abs(field - true).max(1) / np.abs(true).max(1)).tolist()
                strong = np.abs(true) > .01 * np.abs(true).max(1, keepdims=True)
                lines.append(f'{"linear pair" if strategy == "global" else "automatic":11s} error VV {off[0]:.1e} HH {off[1]:.1e}, '
                             f'{np.abs(20 * np.log10(np.abs(field) / np.abs(true)))[strong].max():.3f} dB within 40 dB of the peak, two meshes {note}')
            print('ONE ' + json.dumps(dict(case=case, lines=lines)), flush=True)
            continue
        name, d, f = case
        parts, started = coated(.1, .04, d * 1e-3), time.time()
        field, one = run(parts, MATERIALS[name], f, 1, ANGLES if error else [0.])
        if error:
            by = dict(mesh_grading=False, enforce_mesh_density=False)
            true, fine = run(by_hand(parts, MATERIALS[name], f, 10, .2), MATERIALS[name], f, 3, ANGLES, **by)
            other, _ = run(by_hand(parts, MATERIALS[name], f, 20, .3), MATERIALS[name], f, 2, ANGLES, **by)
            off = lambda x: (np.abs(x - true).max(1) / np.abs(true).max(1)).tolist()
            one.update(error=off(field), apart=max(off(other)), fine=fine['condition'])
        print('ONE ' + json.dumps(dict(one, case=case, s=round(time.time() - started, 1))), flush=True)


def main():
    tree, extra = os.path.abspath(sys.argv[1]), sys.argv[2:]
    error = '--error' in extra
    cases, workers, found = REFUSED if extra else SCAN, [], {}
    for part in range(4):
        w = subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--worker', *extra], text=True, stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, env=dict(os.environ, PYTHONPATH=os.pathsep.join((tree, os.path.join(tree, 'tools', 'GHOST')))))
        w.stdin.write(json.dumps(cases[part::4])), w.stdin.close()
        workers.append(w)
    for one in (json.loads(line[4:]) for w in workers for line in w.stdout if line.startswith('ONE ')):
        found[tuple(one['case'])] = one
    for case in cases:
        one = found[case]
        if 'lines' in one:
            print(f'{case[0]} {case[1]} mm {case[2]:g} GHz', *one['lines'], sep='\n   ')
            continue
        print(f'{case[0]:21s} {case[1]} mm {case[2]:4g} GHz: condition {one["condition"]:.1e}{" REFUSED" if one["condition"] > 1e6 else ""}, residual {one["residual"]:.0e}, {one["n"]} unknowns'
              + (f', error VV {one["error"][0]:.1e} HH {one["error"][1]:.1e}; references {one["apart"]:.0e} apart, their condition {one["fine"]:.0e}' if error else ''))


if __name__ == '__main__':
    worker('--error' in sys.argv) if sys.argv[1] == '--worker' else main()
