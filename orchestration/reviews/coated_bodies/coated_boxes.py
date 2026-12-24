"""A metal box of 200 x 80 mm, coated all around: which runs does GHOST refuse for their condition number, and are they wrong?

    coated_boxes.py CHECKOUT           condition number of one linear mesh, 20 panels per wavelength
    coated_boxes.py CHECKOUT --error   refused cases: error relative to the peak, against meshes graded by hand (cubic and quadratic elements)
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


def worker(error):
    for case in json.loads(sys.stdin.read()):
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
    tree, error = os.path.abspath(sys.argv[1]), '--error' in sys.argv
    cases, workers, found = REFUSED if error else SCAN, [], {}
    for part in range(4):
        w = subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--worker', *(['--error'] if error else [])], text=True, stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, env=dict(os.environ, PYTHONPATH=os.pathsep.join((tree, os.path.join(tree, 'tools', 'GHOST')))))
        w.stdin.write(json.dumps(cases[part::4])), w.stdin.close()
        workers.append(w)
    for one in (json.loads(line[4:]) for w in workers for line in w.stdout if line.startswith('ONE ')):
        found[tuple(one['case'])] = one
    for case in cases:
        one = found[case]
        print(f'{case[0]:21s} {case[1]} mm {case[2]:4g} GHz: condition {one["condition"]:.1e}{" REFUSED" if one["condition"] > 1e6 else ""}, residual {one["residual"]:.0e}, {one["n"]} unknowns'
              + (f', error VV {one["error"][0]:.1e} HH {one["error"][1]:.1e}; references {one["apart"]:.0e} apart, their condition {one["fine"]:.0e}' if error else ''))


if __name__ == '__main__':
    worker('--error' in sys.argv) if sys.argv[1] == '--worker' else main()
