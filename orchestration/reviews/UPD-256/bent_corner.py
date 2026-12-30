"""bent_corner.py CHECKOUT [CHECKOUT ...] GHZ BEVEL_DEG[,BEVEL_DEG ...] [wide=31.5] [flat=0.5]: a right-angled corner whose two plates bend outward by a few degrees, against GHOST's exact 2-D solution.
The corner is long (2 m) and seen square to its length, 5 to 85 degrees from one plate to the other. Each plate is WIDE inches wide and flat over the share FLAT of it, then it falls away by the bevel.
The PO mesh has two triangles on each flat strip. The double reflection is most of the return here."""
import os
import subprocess
import sys

sys.dont_write_bytecode = True
import numpy as np

here = os.path.dirname(os.path.abspath(__file__))
numbers = [a for a in sys.argv[1:] if '=' not in a]
option = lambda name, usual: float(next((a.split('=')[1] for a in sys.argv if a.startswith(name + '=')), usual))
trees, ghz, bevels = numbers[:-2], float(numbers[-2]), numbers[-1]
if len(trees) > 1:
    for tree in trees:
        subprocess.run([sys.executable, '-W', 'ignore', __file__, tree, *numbers[-2:], *(a for a in sys.argv if '=' in a)], check=True)
    sys.exit()
wide, flat = option('wide', 31.5), option('flat', .5)
folder = os.path.join(here, '..', '..', 'cross_review', 'results', 'fourth_round', 'scripts', 'po')
sys.path.insert(0, folder)
sys.argv = [sys.argv[0], trees[0]]
import lib                                                                # noqa: E402

angles = np.arange(5., 85.1, 1.)
name = os.path.basename(trees[0].rstrip('/'))
for bevel in bevels.split(','):
    drop = (1 - flat) * wide * np.tan(np.radians(float(bevel)))
    thick = drop + .3 * wide
    p = lib.orient([(0, 0), (flat * wide, 0), (wide, -drop), (-thick, -thick), (-drop, wide), (0, flat * wide)])
    exact = lib.exact2(p, ghz, angles)
    shape = lib.MeshShape(lib.extruded(p))
    line = []
    for bounces in (None, 1):
        db = lib.db(lib.field(lib.MeshBody(shape, bounces=bounces), lib.looks2(angles), ghz)[:, 0, :2], 2.)
        mean = lambda x: 10 * np.log10((10 ** (x / 10)).mean(axis=0))
        near = exact > exact.max(axis=0) - 25
        off = abs(db - exact)
        line.append(' '.join(f'{pol}: median {np.median(off[near[:, i], i]):4.1f} dB, mean level {(mean(db) - mean(exact))[i]:+5.1f}, within 3 dB {(off[near[:, i], i] <= 3).mean():4.0%}' for i, pol in enumerate(('VV', 'HH'))))
    print(f'{name} {ghz:g} GHz ({wide * .0254 * ghz / .299792458:.1f} wavelengths wide), bevel {float(bevel):4.1f} deg | all bounces ' + ' | none '.join(line), flush=True)
