"""flare_range.py CHECKOUT [GHZ=3] [LEDGE=0,1,2,4]: the rocket of flare_levels.py, drawn as two solids, and in brackets as one. How much of the ring around the joint counts as an edge (1 = all of it), by the flare's half angle and by how far inside or outside the tube's rear edge it begins (mm)?
Below about a tenth of a wavelength such a ledge is no edge in one solid. A level of the joints' rule is 0.5 mm here."""
import os, sys, warnings; warnings.simplefilter('ignore')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
tree = sys.argv[1]; opt = dict(a.split('=') for a in sys.argv[2:]); ghz = float(opt.get('GHZ', 3)); ledges = [float(x) for x in opt.get('LEDGE', '0,1,2,4').split(',')]; sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
ANGLES = (10, 14, 16, 18, 20, 25, 30, 35, 40, 50, 60)
def turned(line, n=72):
    """A closed solid of revolution about z from rows of (radius, z), from the rear axis to the nose."""
    a = 2 * np.pi * np.arange(n) / n; ring = [np.stack([r * np.cos(a), r * np.sin(a), np.full(n, z)], axis=1) for r, z in line]; got = []
    for one, two in zip(ring[:-1], ring[1:]):
        for i in range(n):
            j = (i + 1) % n; got += [t for t in ((one[i], one[j], two[j]), (one[i], two[j], two[i])) if np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) > 1e-12]
    return np.array(got)
def counts(triangles):
    e = MeshBody(MeshShape(triangles), bounces=1).edges_at(np.array([ghz])); w = (e.share @ e.rungs)[:, 0]
    return float((w * e.length)[(np.abs(e.middle[:, 2] + 1.4) < .012) & (np.abs(e.along[:, 2]) < .1)].sum()) / (2 * 72 * .1 * np.sin(np.pi / 72))
print(f'{tree.rstrip("/").split("/")[-1]}, {ghz:g} GHz, half angle of the flare'.ljust(46) + ' '.join(f'{a:11d}' for a in ANGLES))
nose = [(.1 * np.cos(s) if s < 1.57 else 0., .4 * np.sin(s)) for s in np.linspace(0, np.pi / 2, 13)]
for sign, word in ((-1, 'inside'), (1, 'outside')):
    for mm in ledges:
        if sign > 0 and not mm: continue
        got = []
        for lean in ANGLES:
            start = .1 + sign * 1e-3 * mm; rear, tube = [(0., -1.6), (start + .2 * np.tan(np.radians(lean)), -1.6), (start, -1.4)], [(.1, -1.4), *nose]
            got.append((counts(np.concatenate([turned([*rear, (0., -1.4)]), turned([(0., -1.4), *tube])])), counts(turned([*rear, *(tube if mm else tube[1:])]))))
        print(('  flush' if not mm else f'  begins {mm:g} mm {word}').ljust(46) + ' '.join(f'{a:4.2f} ({b:4.2f})' for a, b in got), flush=True)
