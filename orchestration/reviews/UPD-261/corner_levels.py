"""corner_levels.py CHECKOUT [CHECKOUT ...] [GHZ=1,3,5] [BODY=faceted,chamfer,flare]: levels of flat-sided bodies and of a rocket with a flare, drawn as two solids and as one. They must be the same.
  faceted   a square body, 0.3 x 0.3 x 2 m, with a pyramid nose whose sides lean by 40 degrees: the joint lies right at that corner
  chamfer   the same body with a nose that is chamfered on its two flanks only, by 50 degrees
  flare     a rocket 2 m long, 0.2 m across, with a flare of 20 degrees that begins 2 mm inside the tube's rear edge
Differences in dB for levels within 40 dB of the highest one, VV and HH, every 0.5 degrees of azimuth (0 = nose) at 0, 10 and 20 degrees of elevation: by the azimuth, and by how far a level lies below the highest."""
import os, sys, warnings; warnings.simplefilter('ignore')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
trees = [a for a in sys.argv[1:] if '=' not in a]; bands = [float(x) for x in ([a[4:] for a in sys.argv if a.startswith('GHZ=')] or ['1,3,5'])[0].split(',')]
if len(trees) > 1:
    import subprocess
    for each in [subprocess.Popen([sys.executable, '-W', 'ignore', __file__, tree, *[a for a in sys.argv[1:] if '=' in a]]) for tree in trees]: each.wait()
    sys.exit()
tree = trees[0]; sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
AZ, EL = np.arange(0., 180.1, .5), (0., 10., 20.)
def frustum(x0, y0, z0, x1, y1, z1, ends):
    """Between the rectangles y0 x z0 (half widths) at x0 and y1 x z1 at x1, with the wanted ends."""
    p = np.array([[x, s * y, t * z] for x, y, z in ((x0, y0, z0), (x1, y1, z1)) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); quads = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    quads = [q[::-1] for q in quads] if x1 < x0 else quads
    if ends[0]: quads.append((3, 2, 1, 0) if x1 > x0 else (0, 1, 2, 3))
    if ends[1]: quads.append((4, 5, 6, 7) if x1 > x0 else (7, 6, 5, 4))
    return np.array([p[[a, b, c]] for q in quads for a, b, c in (q[:3], (q[0], q[2], q[3]))])
def turned(line, n=72):
    """A closed solid of revolution about x from rows of (x, radius), from the rear axis to the nose."""
    a = 2 * np.pi * np.arange(n) / n; ring = [np.stack([np.full(n, x), r * np.cos(a), r * np.sin(a)], axis=1) for x, r in line]; got = []
    for one, two in zip(ring[:-1], ring[1:]):
        for i in range(n):
            j = (i + 1) % n
            for t in ((one[i], one[j], two[j]), (one[i], two[j], two[i])):
                if np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) > 1e-12: got.append(t)
    return np.array(got)
def bodies(name):
    if name == 'faceted':
        h = .1 / np.tan(np.radians(40)); parts = lambda ends: [frustum(-2., .15, .15, 0., .15, .15, (True, ends)), frustum(0., .15, .15, h, .05, .05, (ends, True))]
    elif name == 'chamfer':
        h = .1 / np.tan(np.radians(50)); parts = lambda ends: [frustum(-2., .15, .15, 0., .15, .15, (True, ends)), frustum(0., .15, .15, h, .05, .15, (ends, True))]
    else:
        k = np.tan(np.radians(20)); tube = [(-1.4, .1)] + [(.4 * np.sin(s), .1 * np.cos(s)) for s in np.linspace(0, np.pi / 2, 13)]
        rear = [(-1.6, 0.), (-1.6, .098 + .2 * k), (-1.4, .098)]
        return turned([*rear, *tube]), np.concatenate([turned([*rear, (-1.4, 0.)]), turned([(-1.4, 0.), *tube])])
    return np.concatenate(parts(False)), np.concatenate(parts(True))
looks = np.concatenate([np.stack([np.cos(np.radians(AZ)) * np.cos(np.radians(e)), np.sin(np.radians(AZ)) * np.cos(np.radians(e)), np.full(len(AZ), np.sin(np.radians(e)))], axis=1) for e in EL])
level = lambda t: 20 * np.log10(np.abs(MeshBody(MeshShape(t)).fields(looks, bands, workers=1)[:, :, :2]) + 1e-12) + 10 * np.log10(4 * np.pi)
print(tree.rstrip('/').split('/')[-1])
for name in ([a[5:] for a in sys.argv if a.startswith('BODY=')] or ['faceted,chamfer,flare'])[0].split(','):
    one, two = (level(t) for t in bodies(name))
    for f, ghz in enumerate(bands):
        for p, pol in enumerate(('VV', 'HH')):
            a, b = one[:, f, p], two[:, f, p]; strong = a > a.max() - 40; d = np.abs(a - b); az = np.tile(AZ, len(EL)); el = np.repeat(EL, len(AZ))
            print(f'  {name} {ghz:g} GHz {pol}: ' + '; '.join(f'{lo} to {hi} deg: {(d[q] > 3).sum()} of {q.sum()} over 3 dB, most {d[q].max():.1f}' for lo, hi in ((0, 60), (60, 120), (120, 180)) if (q := strong & (az >= lo) & (az <= hi)).any()) + f'; most at {az[strong][d[strong].argmax()]:g}/{el[strong][d[strong].argmax()]:g}; by depth ' + ', '.join(f'{lo}-{lo + 10} dB {(d[q] > 3).sum()} of {q.sum()}, most {d[q].max():.1f}' for lo in (0, 10, 20, 30) if (q := (a.max() - a >= lo) & (a.max() - a < lo + 10)).any()), flush=True)
