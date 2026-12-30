"""f7_rounded_corner.py: a seam that ends where the rounded corner of a door begins, both with the same response.

The skin is a flat plate, 5 m long, x from 0 to 5 m. The seam runs along y = 0 and ends at the point where the
door's straight edge (also at y = 0) begins, so nothing is drawn twice.
"""
import os, sys
import numpy as np
from rv import tree
import GRIM_Backend
sys.path.insert(0, os.path.join(list(GRIM_Backend.__path__)[0], 'tests'))
import test_assembly_features as T


class Case(T.BuildFiles):
    def runTest(self): pass


def door(r, n, x0=2., wide=0.6, high=0.5):
    """A closed outline, counterclockwise from the point where its lower edge begins; n straight pieces per corner."""
    turn = np.linspace(-90, 0, n + 1) * np.pi / 180; path = [(x0 + r, 0.)]
    for cx, cy, first in ((x0 + wide - r, r, 0), (x0 + wide - r, high - r, 90), (x0 + r, high - r, 180), (x0 + r, r, 270)):
        a = turn + np.deg2rad(first); path += [(cx + r * np.cos(q), cy + r * np.sin(q)) for q in a]
    keep = [path[0]] + [q for p, q in zip(path, path[1:]) if np.hypot(q[0] - p[0], q[1] - p[1]) > 1e-9]; keep[-1] = path[0]
    return keep


t = Case(); t.setUp(); plate = T.box() * 1.; low, high = plate.reshape(-1, 3).min(0), plate.reshape(-1, 3).max(0)
plate = (plate - low) / (high - low) * [5., 2., 0.2] + [0., -1., -0.1]; T.write_stl(t.dir / 'box.stl', plate)
body = t.body('body.grim', np.arange(0., 360., 30.)); print(tree(), 'plate from', plate.reshape(-1, 3).min(0), 'to', plate.reshape(-1, 3).max(0))


def rows(name, path): return [[name, 'seam', i, *p, 0.1, *q, 0.1, 0, 0, 1, 0, 0, 1] for i, (p, q) in enumerate(zip(path, path[1:]), 1)]


for r in (0.012, 0.025, 0.05, 0.1, 0.2):
    for n in (6, 18, 45):
        T.write_lines(t.dir / 'lines.csv', rows('seam', [(0.2, 0.), (2. + r, 0.)]) + rows('door', door(r, n)))
        try: plan = t.plan(body, shadow=False); told = 'accepted'
        except ValueError as e: told = 'refused: ' + str(e)[:170]
        print(f'   corner radius {r * 1000:.0f} mm in {n} pieces: {told}')
t.doCleanups()
