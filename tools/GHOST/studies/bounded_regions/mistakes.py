"""Radome drawings with a mistake: does the reversed potential give a wrong result that the usual one refuses?

    python studies/bounded_regions/mistakes.py CHECKOUT [--ghz 6]

A box-shaped radome of 120 x 100 mm with metal inside, drawn with one mistake each. Every drawing is solved as the app does (two
meshes compared), with the usual and with the reversed potential, but without a limit for the condition number. The error is relative
to the largest return of the drawing that was meant. The danger would be a certified, wrong result whose condition number is above the
limit of 1e6 with the usual potential and below it with the reversed one. About two minutes with four processes.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
import numpy as np

ANGLES = [0., 20., 65., 90., 140., 250.]
MATERIALS = {'': '1 3.2 -0.03 1 0\n2 1.1 -0.001 1 0', 'gain': '1 3.2 0.03 1 0\n2 1.1 -0.001 1 0', 'swapped': '2 3.2 -0.03 1 0\n1 1.1 -0.001 1 0'}


def box(x, y, turn=1, shift=(0., 0.), gap=0.):
    """A clockwise contour (turn 1); ``gap`` leaves its last side short."""
    p = [(-x, -y), (-x, y), (x, y), (x, -y), (-x+gap, -y)][::turn]
    return [(a+shift[0], b+shift[1]) for a, b in p]


WALL = [('3', 1, 0, box(.06, .05)), ('3', 1, 0, box(.054, .044, -1))]
METAL, FOAM = [('2', 0, 0, box(.03, .01))], [('5', 1, 2, box(.054, .044)), ('4', 2, 0, box(.03, .01))]
GOOD, FILLED = WALL+METAL, WALL[:1]+FOAM
CASES = {   # drawn, meant, materials
    'nothing wrong': (GOOD, GOOD, ''),
    'nothing wrong, foam inside': (FILLED, FILLED, ''),
    'wall drawn twice': (WALL+GOOD, GOOD, ''),
    'metal drawn twice': (GOOD+METAL, GOOD, ''),
    'inner contour drawn the wrong way around': (WALL[:1]+[('3', 1, 0, box(.054, .044))]+METAL, GOOD, ''),
    'outer contour drawn the wrong way around': ([('3', 1, 0, box(.06, .05, -1))]+WALL[1:]+METAL, GOOD, ''),
    'metal drawn the wrong way around': (WALL+[('2', 0, 0, box(.03, .01, -1))], GOOD, ''),
    'metal pokes into the wall': (WALL+[('2', 0, 0, box(.057, .01))], WALL+[('2', 0, 0, box(.054-1e-3, .01))], ''),
    'metal pokes through the wall': (WALL+[('2', 0, 0, box(.07, .01))], GOOD, ''),
    'metal touches the wall': (WALL+[('2', 0, 0, box(.054, .01))], WALL+[('2', 0, 0, box(.054-1e-4, .01))], ''),
    'metal 1 micrometer from the wall': (WALL+[('2', 0, 0, box(.054-1e-6, .01))], WALL+[('2', 0, 0, box(.054-1e-4, .01))], ''),
    'inner contour crosses the outer one': (WALL[:1]+[('3', 1, 0, box(.054, .044, -1, (.008, 0)))]+METAL, GOOD, ''),
    'inner contour touches the outer one': (WALL[:1]+[('3', 1, 0, box(.054, .044, -1, (.006, 0)))]+METAL, GOOD, ''),
    'wall 1 micrometer thin on one side': (WALL[:1]+[('3', 1, 0, box(.054, .044, -1, (.006-1e-6, 0)))]+METAL, GOOD, ''),
    'inner contour open by 10 micrometers': (WALL[:1]+[('3', 1, 0, box(.054, .044, -1, gap=1e-5))]+METAL, GOOD, ''),
    'outer contour open by 10 micrometers': ([('3', 1, 0, box(.06, .05, gap=1e-5))]+WALL[1:]+METAL, GOOD, ''),
    'foam 1 micrometer smaller than the wall': (WALL+[('3', 2, 0, box(.054-1e-6, .044-1e-6)), ('4', 2, 0, box(.03, .01))], FILLED, ''),
    'foam and wall with a contour each': (WALL+[('3', 2, 0, box(.054, .044)), ('4', 2, 0, box(.03, .01))], FILLED, ''),
    'foam overlaps the wall': (WALL+[('3', 2, 0, box(.057, .047)), ('4', 2, 0, box(.03, .01))], FILLED, ''),
    'foam contour with its materials swapped': (WALL[:1]+[('5', 2, 1, box(.054, .044)), ('4', 2, 0, box(.03, .01))], FILLED, ''),
    'metal in foam declared as metal in air': (WALL[:1]+FOAM[:1]+METAL, FILLED, ''),
    'materials swapped in the list': (FILLED, FILLED, 'swapped'),
    'loss with the wrong sign': (GOOD, GOOD, 'gain'),
    'stray metal sliver across the wall': (GOOD+[('2', 0, 0, box(.0045, .0005, 1, (.057, .03)))], GOOD, ''),
}


def drawing(parts, materials):
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    lines = ['Title: radome']
    for i, (kind, a, b, points) in enumerate(parts):
        lines += ['Segment: s{}'.format(i), 'properties: {} -20 0 {} {}'.format(kind, a, b)]
        lines += [' '.join('{:.17g}'.format(v) for v in (*p, *q)) for p, q in zip(points, points[1:])]
    return build_geometry_snapshot(*parse_geometry('\n'.join(lines+['IBCS_Resistances:', 'Dielectrics:', MATERIALS[materials], ''])))


def worker():
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.runs.setup import DEFAULT_QUALITY
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
    from campaign import FLAG, amplitudes

    def solve(parts, materials, f, mode):
        os.environ[FLAG] = mode
        with execution_scope(dict(factorization='dense', assembly_threads=1, blas_threads=1, mesh_strategy='adaptive'), limit_blas=True):
            result = solve_monostatic_rcs_2d_certified(drawing(parts, materials), [f], ANGLES, geometry_units='meters', material_base_dir='.',
                                                       quality_thresholds=dict(DEFAULT_QUALITY, condition_est_max=1e15))
        return amplitudes(result), result['metadata']['condition_est_max']
    f, names = json.loads(sys.stdin.read())
    for name in names:
        drawn, meant, materials = CASES[name]
        true, line = solve(meant, '', f, 'reversed')[0], {}
        for mode in ('standard', 'reversed'):
            try:
                field, condition = solve(drawn, materials, f, mode)
                line[mode] = [float((abs(field-true).max(1)/abs(true).max(1)).max()), condition]
            except Exception as refused:
                line[mode] = type(refused).__name__+': '+' '.join(str(refused).split())[:110]
        print('ONE '+json.dumps([name, line]), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('checkout'); p.add_argument('--ghz', type=float, default=6.)
    a = p.parse_args()
    tree, names, running, found = os.path.abspath(a.checkout), list(CASES), [], {}
    env = dict(os.environ, PYTHONPATH=os.pathsep.join((os.path.join(tree, 'tools', 'GHOST'), tree, str(Path(__file__).parent))))
    for part in range(4):
        w = subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--worker'], env=env, text=True,
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        w.stdin.write(json.dumps([a.ghz, names[part::4]])), w.stdin.close()
        running.append(w)
    for w in running:
        found.update(json.loads(line[4:]) for line in w.stdout if line.startswith('ONE '))
    danger = 0
    for name in names:
        one = found.get(name, {})
        print(name)
        for mode, what in one.items():
            print('   {:9s} {}'.format(mode, what if isinstance(what, str) else 'error {:.1e}, condition {:.1e}'.format(*what)))
        if all(not isinstance(v, str) for v in one.values()) and one:
            danger += one['standard'][1] > 1e6 >= one['reversed'][1] and one['reversed'][0] > .02
    print('wrong by more than 2 % and stopped by the limit only with the usual potential:', danger)


if __name__ == '__main__':
    worker() if sys.argv[1:] == ['--worker'] else main()
