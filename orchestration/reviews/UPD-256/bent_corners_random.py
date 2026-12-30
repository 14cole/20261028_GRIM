"""bent_corners_random.py CHECKOUT SEED SECONDS [show] [bevels=1,9.5]: random right-angled corners with bent plates (as in bent_corner.py) against GHOST's exact 2-D solution, both ways of bouncing from the one CHECKOUT (with UPD-256).
"before" takes the directions that main takes (corner_normals), "now" the new ones (bounce_normals). Each plate is 3 to 20 wavelengths wide, flat over 25 to 75% of it, and bends outward once by the bevel; the two plates may differ.
Each corner has two triangles on every flat strip ("coarse") and also many ("fine", each cut into 16)."""
import os
import sys
import time

sys.dont_write_bytecode = True
import numpy as np

tree, seed, much = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
low, high = (float(x) for x in next((a.split('=')[1] for a in sys.argv if a.startswith('bevels=')), '1,9.5').split(','))
show = 'show' in sys.argv
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, '..', '..', 'cross_review', 'results', 'fourth_round', 'scripts', 'po'))
sys.argv = [sys.argv[0], tree]
import lib                                                                # noqa: E402

angles, ghz = np.arange(5., 85.1, 1.), 3.
lam = 11.80285 / ghz


def cut(t):
    a, b, c = t.transpose(1, 0, 2)
    d, e, f = (a + b) / 2, (b + c) / 2, (c + a) / 2
    return np.vstack([np.stack(p, axis=1) for p in ((a, d, f), (b, e, d), (c, f, e), (d, e, f))])


begun, rows, number = time.time(), [], 0
while time.time() - begun < much:
    rng = np.random.default_rng([seed, number])
    number += 1
    wide = np.exp(rng.uniform(np.log(3), np.log(20), 2)) * lam
    if wide.max() > 2.5 * wide.min():
        continue
    flat, bevel = rng.uniform(.25, .75, 2), rng.uniform(low, high, 2)
    drop = (1 - flat) * wide * np.tan(np.radians(bevel))
    thick = drop.max() + .25 * wide.min()
    p = lib.orient([(0, 0), (flat[0] * wide[0], 0), (wide[0], -drop[0]), (-thick, -thick), (-drop[1], wide[1]), (0, flat[1] * wide[1])])
    exact = lib.exact2(p, ghz, angles)
    near = exact > exact.max(axis=0) - 25
    mesh = lib.extruded(p)
    row = [wide.min() / lam, wide.max() / lam, bevel.min(), bevel.max()]
    for t in (mesh, cut(cut(mesh))):
        for old in (True, False):
            shape = lib.MeshShape(t)
            if old:
                shape.bounce_normals = shape.corner_normals
            db = lib.db(lib.MeshBody(shape, bounces=None).fields(lib.looks2(angles), [ghz], workers=1)[:, 0, :2], 2.)
            off = abs(db - exact)
            mean = lambda x: 10 * np.log10((10 ** (x / 10)).mean(axis=0))
            row += [np.median(off[near]), (off[near] <= 3).mean(), abs(mean(db) - mean(exact)).max()]
    rows.append(row)
    if show:
        print(f'  {number - 1:4d}: {row[0]:4.1f} and {row[1]:4.1f} wavelengths wide, bevels {row[2]:3.1f} and {row[3]:3.1f} deg | within 3 dB, coarse before {row[5]:4.0%} now {row[8]:4.0%}, fine before {row[11]:4.0%} now {row[14]:4.0%}', flush=True)
r = np.array(rows)
print(f'{os.path.basename(tree.rstrip("/"))}, seed {seed}: {len(r)} corners, bevels {low:g} to {high:g} deg')
for text, some in (('all', r[:, 0] > 0), ('narrower than 6 wavelengths', r[:, 0] < 6), ('wider', r[:, 0] >= 6)):
    if some.any():
        print(f'  {text:29s} {some.sum():3d}: ' + '; '.join(
            f'{mesh} {way}: median off {np.mean(r[some, i]):.2f} dB, within 3 dB {np.mean(r[some, i + 1]):.0%}, mean level off {np.mean(r[some, i + 2]):.2f} dB'
            for i, (mesh, way) in zip((4, 7, 10, 13), (('coarse', 'before'), ('coarse', 'now'), ('fine', 'before'), ('fine', 'now')))))
