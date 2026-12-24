"""Does the limit for the condition number stop wrong results? Two bodies for which GHOST's equations have false resonances.

    false_resonances.py CHECKOUT [skin | core]

skin: a skin of glass around a metal block and foam. The skin's inner contour consists of several arcs, which GHOST solves without protection
      against false resonances. Truth: cubic elements on a mesh graded by hand, whose own false resonance is far narrower.
core: a round metal core with a lossy layer, at the resonance that NUMERICAL_METHODS.md documents. Truth: the exact series.

First the frequency (skin) or the material (core) with the highest condition number on the app's first mesh, then runs there and beside it
as the app makes them, but without the limit. A result that is certified, wrong and has a condition number below 1e6 would be the danger.
About three minutes on two cores. Needs mpmath.
"""
import os
import subprocess
import sys

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(1, os.path.join(HERE, '..', 'UPD-032'))
import numpy as np
from contacts import ANGLES, by_hand, ring

NO_LIMIT = 1e13


def attempt(parts, material, f, error):
    from limit_check import certified
    try:
        field, run = certified(parts, material, f, NO_LIMIT)
    except Exception as refused:
        return 'refused by the comparison of two meshes: ' + ' '.join(str(refused).split())[40:110]
    return f'certified, {error(field)}, condition {run["condition"]:.1e} ({"stopped" if run["condition"] > 1e6 else "NOT STOPPED"} by a limit of 1e6)'


def skin():
    from coated_boxes import run
    w, h, d = .12, .05, .004
    parts = [('3 -20 0 1 0', ring(w + d, h + d)), ('4 -20 0 1 0', [(0, h), (w, h), (w, -h), (0, -h)]),
             ('5 -20 0 1 2', [(0, -h), (-w, -h), (-w, h), (0, h)]), ('4 -20 0 2 0', [(0, -h), (0, h)])]
    material = '1 4.0 0 1 0\n2 1.1 0 1 0'
    condition = lambda f: run(parts, material, f, 1, [0.])[1]['condition']
    grid = np.linspace(1.94, 1.96, 9)
    found = [condition(f) for f in grid]
    best, step = grid[int(np.argmax(found))], grid[1] - grid[0]
    for _ in range(9):
        step /= 3
        near = best + step * np.arange(-3, 4)
        found_near = [condition(f) for f in near]
        best = near[int(np.argmax(found_near))]
    print(f'skin: condition {min(found):.0e} beside the resonance, {max(found_near):.1e} at {best:.9f} GHz', flush=True)
    for off in (0, 1e-6, 3e-6, 1e-5, 1e-4, 1e-3, 1e-2):
        f = best * (1 + off)
        true = run(by_hand(parts, material, f, 10, .2), material, f, 3, ANGLES, mesh_grading=False, enforce_mesh_density=False)[0]
        error = lambda field: 'error VV {:.1e} HH {:.1e} of the peak'.format(*(np.abs(field - true).max(1) / np.abs(true).max(1)))
        print(f'   {off:.0e} beside it: ' + attempt(parts, material, f, error), flush=True)


def core():
    import coated_cylinder as cylinder
    from coated_boxes import run
    k0a, d, sides = 3., .004, 180
    f, k0 = k0a * cylinder.C0 / (2 * np.pi * cylinder.RADIUS), k0a / cylinder.RADIUS
    parts = [('3 -20 0 1 0', cylinder.circle(cylinder.RADIUS + d, sides)), ('4 -20 0 1 0', cylinder.circle(cylinder.RADIUS, sides))]
    index = (18.79891168 - 2.16301098j) / k0a
    material = lambda n: f'1 {n.real:.12g} {n.imag:.12g} {n.real:.12g} {n.imag:.12g}'  # eps = mu = n
    print(f'core: eps = mu = {index:.4f}, {f:.3f} GHz: condition {run(parts, material(index), f, 1, [0.])[1]["condition"]:.1e}', flush=True)
    for off in (0, 1e-5, 1e-4, 1e-2, 5e-2):
        n = index * (1 + off)
        true = cylinder.exact(n, n, d, f)
        error = lambda field: 'error VV {:+.4f} HH {:+.4f} dB'.format(*(10 * np.log10(np.abs(field[:, 0]) ** 2 / 4 / k0 / true)))
        print(f'   {off:.0e} beside it: ' + attempt(parts, material(n), f, error), flush=True)


if __name__ == '__main__':
    if len(sys.argv) > 3:
        dict(skin=skin, core=core)[sys.argv[2]]()
    else:
        tree = os.path.abspath(sys.argv[1])
        env = dict(os.environ, PYTHONPATH=os.pathsep.join((tree, os.path.join(tree, 'tools', 'GHOST'))))
        running = [subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), tree, name, 'here'], env=env, stdout=subprocess.PIPE, text=True)
                   for name in sys.argv[2:] or ('skin', 'core')]
        for one in running:
            print(one.communicate()[0], end='', flush=True)
