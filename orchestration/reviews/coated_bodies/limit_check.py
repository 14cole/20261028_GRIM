"""What does the limit for the condition number protect from? Solved as the app does (automatic mode, two meshes compared).

    limit_check.py CHECKOUT [--sound | --faulty] [--solver=KIND] [LIMIT ...]      limits: 1e6 and 1e12 unless given

--sound: right drawings with a high condition number. Error relative to the peak against cubic elements on a mesh graded by hand.
--faulty: drawings with a mistake. Error against the drawing that was meant. A result that is certified and wrong is the danger.
--solver: dense (unless given), compressed, hierarchical or mixed (single precision, corrected in double precision).
"""
import json
import os
import subprocess
import sys
import time

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'UPD-032'))
import numpy as np
from contacts import ANGLES, C0, COATED, DIELECTRIC, FERRITE, GLASS, IRON, LOSSY, METAL, by_hand, coated, ring, text, wedges

MAGRAM, WATER, SALT = '1 9.0 -0.4 1.8 -1.6', '1 78.0 -10.0 1 0', '1 4.0 -500.0 1 0'


def box(x0, x1, y0, y1, kind=METAL):
    return kind, [(x0, y0), (x0, y1), (x1, y1), (x1, y0), (x0, y0)]


def back(part):
    return part[0], part[1][::-1]


SOUND = {  # parts, material, GHz
    'ferrite on a box, 1 mm, 1 GHz': (coated(.1, .04, .001), FERRITE, 1.),
    'ferrite on a box, 4 mm, 1 GHz': (coated(.1, .04, .004), FERRITE, 1.),
    'ferrite on a box, 0.2 mm, 0.6 GHz': (coated(.1, .04, .0002), FERRITE, .6),
    'iron-filled on a box, 0.5 mm, 5 GHz': (coated(.1, .04, .0005), IRON, 5.),
    'iron-filled on a box, 3 mm, 5 GHz': (coated(.1, .04, .003), IRON, 5.),
    'magnetic absorber on a box, 1 mm, 6 GHz': (coated(.1, .04, .001), MAGRAM, 6.),
    'lossy magnetic on a box, 2 mm, 5 GHz': (coated(.1, .04, .002), LOSSY, 5.),
    'water column 40 x 20 mm, 1 GHz': ([(DIELECTRIC, ring(.02, .01))], WATER, 1.),
    'salt water column, eps 4-500j, 1 GHz': ([(DIELECTRIC, ring(.02, .01))], SALT, 1.),
    'water on a box, 2 mm, 1 GHz': (coated(.05, .02, .002), WATER, 1.),
    'six wedges, mu 5-1j, 3 GHz': (wedges(6, .06, .1, .02, .02), LOSSY, 3.),
}
square, plate = box(-.05, .05, -.03, .03), box(-.1, .1, -.002, .002)
FAULTY = {  # drawn, meant, material, GHz
    'metal box drawn twice': ([square, square], [square], '', 3.),
    'two metal boxes that overlap': ([box(-.08, .02, -.03, .03), box(-.02, .08, -.03, .03)], [box(-.08, .08, -.03, .03)], '', 3.),
    'two metal boxes, sides touch': ([box(-.08, 0, -.03, .03), box(0, .08, -.03, .03)], [box(-.08, .08, -.03, .03)], '', 3.),
    'two metal boxes 1 micrometer apart': ([box(-.08, 0, -.03, .03), box(1e-6, .08, -.03, .03)], [box(-.08, .08, -.03, .03)], '', 3.),
    'metal box, a side 0.01 mm too short': ([(METAL, [(-.05, -.03 + 1e-5), (-.05, .03), (.05, .03), (.05, -.03), (-.05, -.03)])], [square], '', 3.),
    'dielectric box, a side 0.01 mm too short': ([(DIELECTRIC, [(-.05, -.03 + 1e-5), (-.05, .03), (.05, .03), (.05, -.03), (-.05, -.03)])], [box(-.05, .05, -.03, .03, DIELECTRIC)], GLASS, 3.),
    'dielectric box drawn the wrong way around': ([back(box(-.05, .05, -.03, .03, DIELECTRIC))], [box(-.05, .05, -.03, .03, DIELECTRIC)], GLASS, 3.),
    'metal box drawn the wrong way around': ([back(square)], [square], '', 3.),
    'dielectric box drawn twice': ([box(-.05, .05, -.03, .03, DIELECTRIC)] * 2, [box(-.05, .05, -.03, .03, DIELECTRIC)], GLASS, 3.),
    'coated box, metal as TYPE 2 not 4': ([(DIELECTRIC, ring(.055, .035)), (METAL, ring(.05, .03))], [(DIELECTRIC, ring(.055, .035)), (COATED, ring(.05, .03))], GLASS, 3.),
    'coated box, metal the wrong way around': ([(DIELECTRIC, ring(.055, .035)), (COATED, ring(.05, .03)[::-1])], [(DIELECTRIC, ring(.055, .035)), (COATED, ring(.05, .03))], LOSSY, 3.),
    'coated box, coating pokes into the metal': ([(DIELECTRIC, ring(.055, .02)), (COATED, ring(.05, .03))], [(DIELECTRIC, ring(.055, .035)), (COATED, ring(.05, .03))], LOSSY, 3.),
    'ferrite box beside metal, 1 micrometer': ([box(1e-6, .05, -.03, .03, DIELECTRIC), box(-.05, 0, -.03, .03)],
                                               [(DIELECTRIC, [(0, .03), (.05, .03), (.05, -.03), (0, -.03)]), (COATED, [(0, .03), (0, -.03)]),
                                                (METAL, [(0, -.03), (-.05, -.03), (-.05, .03), (0, .03)])], FERRITE, 1.),
    'inches taken for meters, coated box': ([(k, [(x * 39.37, y * 39.37) for x, y in p]) for k, p in coated(.004, .002, .0005)], None, LOSSY, .3),
}


def certified(parts, material, f, limit, solver='dense'):
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.linalg.refined_lu import linear_precision
    from ghost_backend.runs.setup import DEFAULT_QUALITY
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
    options = dict(factorization='dense' if solver == 'mixed' else solver, assembly_threads=1, blas_threads=1, rhs_compression='off', mesh_strategy='adaptive')
    with linear_precision('mixed' if solver == 'mixed' else 'double'), execution_scope(options, limit_blas=True):
        result = solve_monostatic_rcs_2d_certified(build_geometry_snapshot(*parse_geometry(text(parts, material))), [f], ANGLES, geometry_units='meters',
                                                   material_base_dir='.', quality_thresholds=dict(DEFAULT_QUALITY, condition_est_max=limit))
    meta = result['metadata']
    return (np.array([[complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in result['co_solved_samples'][pol]] for pol in ('VV', 'HH')]),
            dict(certified=bool(meta['mesh_convergence_certified']), condition=meta['condition_est_max'], n=meta['dense_largest_system'], residual=meta['residual_norm_max'],
                 method=meta['solver_method'] + ', ' + str(meta.get('condition_method'))))


def reference(parts, material, f):
    from coated_boxes import run
    return run(by_hand(parts, material or '1 1 0 1 0', f, 10, .2), material, f, 3, ANGLES, mesh_grading=False, enforce_mesh_density=False)[0]


def worker():
    for kind, name, limits, solver in json.loads(sys.stdin.read()):
        started, one = time.time(), dict(name=name, runs=[])
        drawn, meant, material, f = FAULTY[name] if kind == 'faulty' else (SOUND[name][0], SOUND[name][0], *SOUND[name][1:])
        try:
            true = reference(meant, material, f) if meant else None
        except Exception as error:
            true, one['reference'] = None, str(error)[:120]
        for limit in limits:
            try:
                field, run = certified(drawn, material, f, limit, solver)
                if true is not None:
                    run['error'] = (np.abs(field - true).max(1) / np.abs(true).max(1)).tolist()
            except Exception as error:
                run = dict(refused=' '.join(str(error).split())[:170])
            one['runs'].append(dict(run, limit=limit))
        print('ONE ' + json.dumps(dict(one, s=round(time.time() - started, 1))), flush=True)


def main():
    tree, options = os.path.abspath(sys.argv[1]), sys.argv[2:]
    limits = [float(v) for v in options if v[0] != '-'] or [1e6, 1e12]
    solver = ([v[9:] for v in options if v.startswith('--solver=')] or ['dense'])[0]
    kinds = [k for k in ('sound', 'faulty') if '--' + k in options] or ['sound', 'faulty']
    jobs = [(k, n, limits, solver) for k in kinds for n in (SOUND if k == 'sound' else FAULTY)]
    env = dict(os.environ, PYTHONPATH=os.pathsep.join((tree, os.path.join(tree, 'tools', 'GHOST'))))
    workers, found = [], {}
    for part in range(4):
        w = subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--worker'], env=env, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        w.stdin.write(json.dumps(jobs[part::4])), w.stdin.close()
        workers.append(w)
    for one in (json.loads(line[4:]) for w in workers for line in w.stdout if line.startswith('ONE ')):
        found[one['name']] = one
    for _, name, _, _ in jobs:
        one = found.get(name)
        print(f'{name}' + (f' ({one["s"]} s)' if one else ': STOPPED') + (f' reference failed: {one["reference"]}' if one and 'reference' in one else ''))
        for run in one['runs'] if one else ():
            print(f'   limit {run["limit"]:.0e}: ' + (f'refused: {run["refused"]}' if 'refused' in run else f'certified {run["certified"]}, condition {run["condition"]:.1e}, residual {run["residual"]:.0e}, '
                  f'{run["n"]} unknowns' + (', error VV {:.1e} HH {:.1e}'.format(*run['error']) if 'error' in run else '') + (f' | {run["method"]}' if solver != 'dense' else '')))


if __name__ == '__main__':
    worker() if sys.argv[1] == '--worker' else main()
