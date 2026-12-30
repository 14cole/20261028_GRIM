"""cone_with_gap.py CHECKOUT [CHECKOUT ...] [GHZ=1,3] [CONE=45] [GAP=0,.3,1,1.8] [FRONT=0]: a rocket 2 m long, 0.2 m across, whose nose cone (half angle in degrees) is a solid of its own, GAP mm in front of the tube.
FRONT is the radius in mm of the flat front that cuts the cone off (0: pointed).
PO alone, as one solid without a gap and as two with it, against GHOST's exact round-body solution of the one; every 0.5 degrees from the nose (0) to the rear, levels within 40 dB of the highest.
Also how much of the ring at the joint counts as an edge, and how far the two solids are from one solid with the same outside, whose tube is longer by the gap, by depth below the highest level. A joint counts as closed up to 2 mm here."""
import os, sys, warnings; warnings.simplefilter('ignore')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
trees = [a for a in sys.argv[1:] if '=' not in a]; opt = dict(a.split('=') for a in sys.argv[1:] if '=' in a)
if len(trees) > 1:
    import subprocess
    for tree in trees: subprocess.run([sys.executable, '-W', 'ignore', __file__, tree, *[a for a in sys.argv[1:] if '=' in a]])
    sys.exit()
tree = trees[0]; sys.path[:0] = [tree, tree + '/tools/GHOST']; number = lambda text: [float(x) for x in text.split(',')]
from GRIM_Backend.po.calculation import round_body as rb
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
from ghost_backend.assembly.line_expansion import _pol_unit_vectors
bands, cone, gaps = number(opt.get('GHZ', '1,3')), float(opt.get('CONE', 45)), number(opt.get('GAP', '0,.3,1,1.8'))
def turned(line, n=72):
    """A closed solid of revolution about z from rows of (radius, z), from the rear axis to the nose."""
    a = 2 * np.pi * np.arange(n) / n; ring = [np.stack([r * np.cos(a), r * np.sin(a), np.full(n, z)], axis=1) for r, z in line]; got = []
    for one, two in zip(ring[:-1], ring[1:]):
        for i in range(n):
            j = (i + 1) % n; got += [t for t in ((one[i], one[j], two[j]), (one[i], two[j], two[i])) if np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) > 1e-12]
    return np.array(got)
AZ = np.arange(0., 180.1, .5); a = np.radians(AZ); looks = np.stack([np.sin(a), np.zeros(len(a)), np.cos(a)], axis=1); pol = np.stack(_pol_unit_vectors(looks))
level = lambda f: 20 * np.log10(np.abs(f[:, :, :2]) + 1e-12) + 10 * np.log10(4 * np.pi)
def ring(body, z):
    if not hasattr(body, 'edges_at'): return np.full(len(bands), np.nan)      # versions before UPD-235
    e = body.edges_at(np.array(bands)); w = e.share @ e.rungs; q = (np.abs(e.middle[:, 2] - z) < .003) & (np.abs(e.along[:, 2]) < .1)
    return (w[q] * e.length[q][:, None]).sum(axis=0) / (2 * 72 * .1 * np.sin(np.pi / 72))
front = float(opt.get('FRONT', 0)) * 1e-3; high = (.1 - front) / np.tan(np.radians(cone)); top = 2. - high; nose = [(.1, top), (front, 2.), (0., 2.)] if front else [(.1, top), (0., 2.)]; line = np.array([(0., 0.), (.1, 0.), *nose])
exact = level(np.asarray(rb.solved_fields(rb.RoundBody(np.array([0., 0, 1]), np.zeros(3), line[::-1], np.zeros(len(line) - 1, int), 1., 0., 72), looks, bands)))
one = MeshBody(MeshShape(turned(line))); A = level(one.fields(looks, bands, workers=1))
cut = f' cut off at a radius of {1e3 * front:g} mm' if front else ''
print(f'{tree.rstrip("/").split("/")[-1]}, nose cone of {cone:g} degrees{cut}; the one solid counts {ring(one, top).round(2).tolist()} of the ring')
for gap in gaps:
    tube, ahead = turned([(0., 0.), (.1, 0.), (.1, top), (0., top)]), turned([(0., top), *nose]) + [0., 0., gap * 1e-3]
    two = MeshBody(MeshShape(np.concatenate([tube, ahead]))); B = level(two.fields(looks, bands, workers=1)); share = ring(two, top).round(2).tolist()
    below = exact.max(axis=0, keepdims=True) - exact; d = gap * 1e-3; longer = turned([(0., 0.), (.1, 0.), *[(r, z + d) for r, z in nose]])
    apart = np.abs(level(MeshBody(MeshShape(longer)).fields(looks, bands, workers=1)) - B)
    print(f'  gap {gap:g} mm, two solids against one with the same outside, by depth of the exact level below the peak: ' + '; '.join(f'{lo}-{lo + 10} dB: {(apart[q] > 3).sum()} of {q.sum()} over 3 dB, most {apart[q].max():.1f}' for lo in (0, 10, 20, 30) if (q := (below >= lo) & (below < lo + 10)).any()))
    for f, ghz in enumerate(bands):
        for p, name in enumerate(('VV', 'HH')):
            e, x, y = exact[:, f, p], A[:, f, p], B[:, f, p]; strong = e > e.max() - 40; say = []
            for lo, hi in ((0, 30), (30, 60), (60, 120), (120, 180)):
                q = strong & (AZ >= lo) & (AZ <= hi)
                if q.any(): say.append(f'{lo}-{hi}: {100 * (np.abs(x - e)[q] <= 3).mean():.0f}/{100 * (np.abs(y - e)[q] <= 3).mean():.0f}% ({(x - e)[q].mean():+.1f}/{(y - e)[q].mean():+.1f}), apart over 3 dB {(np.abs(x - y)[q] > 3).sum()} of {q.sum()}, most {np.abs(x - y)[q].max():.1f}')
            print(f'  gap {gap:g} mm, {ghz:g} GHz {name}, counts {share[f]:g} of the ring; within 3 dB of exact, one/two solids (average dB): ' + '; '.join(say), flush=True)
