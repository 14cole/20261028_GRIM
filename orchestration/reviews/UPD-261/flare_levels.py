"""flare_levels.py CHECKOUT [CHECKOUT ...] [GHZ=1,3] [FLARE=20 | CONE=20] [LEDGE=2,1,.5,0] [out]: a rocket 2 m long, 0.2 m across, with a flare (half angle in degrees) that begins LEDGE mm inside the tube's rear edge ("out": outside of it).
CONE: without a flare, but with a pointed nose cone of that half angle, whose base is LEDGE mm smaller than the tube's front ("out": larger).
PO alone, drawn as one solid and as two that touch, against GHOST's exact round-body solution; every 0.5 degrees from the nose (0) to the rear, levels within 40 dB of the highest.
A level of the joints' rule is 0.5 mm here."""
import os, sys, warnings; warnings.simplefilter('ignore')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
trees = [a for a in sys.argv[1:] if '=' not in a and a != 'out']; opt = dict(a.split('=') for a in sys.argv[1:] if '=' in a); out = 'out' in sys.argv
if len(trees) > 1:
    import subprocess
    for tree in trees: subprocess.run([sys.executable, '-W', 'ignore', __file__, tree, *[a for a in sys.argv[1:] if '=' in a or a == 'out']])
    sys.exit()
tree = trees[0]; sys.path[:0] = [tree, tree + '/tools/GHOST']; number = lambda text: [float(x) for x in text.split(',')]
from GRIM_Backend.po.calculation import round_body as rb
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
from ghost_backend.assembly.line_expansion import _pol_unit_vectors
cone = 'CONE' in opt; bands, lean, ledges = number(opt.get('GHZ', '1,3')), float(opt.get('CONE' if cone else 'FLARE', 20)), number(opt.get('LEDGE', '2,1,.5,0'))
def turned(line, n=72):
    """A closed solid of revolution about z from rows of (radius, z), from the rear axis to the nose."""
    a = 2 * np.pi * np.arange(n) / n; ring = [np.stack([r * np.cos(a), r * np.sin(a), np.full(n, z)], axis=1) for r, z in line]; got = []
    for one, two in zip(ring[:-1], ring[1:]):
        for i in range(n):
            j = (i + 1) % n; got += [t for t in ((one[i], one[j], two[j]), (one[i], two[j], two[i])) if np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) > 1e-12]
    return np.array(got)
AZ = np.arange(0., 180.1, .5); a = np.radians(AZ); looks = np.stack([np.sin(a), np.zeros(len(a)), np.cos(a)], axis=1); pol = np.stack(_pol_unit_vectors(looks))
level = lambda f: 20 * np.log10(np.abs(f[:, :, :2]) + 1e-12) + 10 * np.log10(4 * np.pi)
print(f'{tree.rstrip("/").split("/")[-1]}, {"nose cone" if cone else "flare"} of {lean:g} degrees that begins {"outside" if out else "inside"} the tube\'s edge')
for mm in ledges:
    start = .1 + (mm if out else -mm) * 1e-3; k = np.tan(np.radians(lean)); nose = [(.1 * np.cos(s) if s < 1.57 else 0., .4 * np.sin(s)) for s in np.linspace(0, np.pi / 2, 13)]
    rear, tube = [(0., -1.6), (start + .2 * k, -1.6), (start, -1.4)], [(.1, -1.4), *nose]
    if cone: rear, tube = [(0., -1.6), (.1, -1.6), (.1, -1.4)], [(start, -1.4), (0., -1.4 + start / k)]
    line = np.array([*rear, *(tube if mm else tube[1:])])
    exact = level(np.asarray(rb.solved_fields(rb.RoundBody(np.array([0., 0, 1]), np.zeros(3), line[::-1], np.zeros(len(line) - 1, int), 1., 0., 72), looks, bands)))
    one, two = (level(MeshBody(MeshShape(t)).fields(looks, bands, workers=1)) for t in (turned(line), np.concatenate([turned([*rear, (0., -1.4)]), turned([(0., -1.4), *tube])])))
    for f, ghz in enumerate(bands):
        for p, name in enumerate(('VV', 'HH')):
            e, A, B = exact[:, f, p], one[:, f, p], two[:, f, p]; strong = e > e.max() - 40; say = []
            for lo, hi in ((0, 30), (30, 60), (60, 120), (120, 180)):
                q = strong & (AZ >= lo) & (AZ <= hi)
                if q.any(): say.append(f'{lo}-{hi}: {100 * (np.abs(A - e)[q] <= 3).mean():.0f}/{100 * (np.abs(B - e)[q] <= 3).mean():.0f}% ({(A - e)[q].mean():+.1f}/{(B - e)[q].mean():+.1f}) apart {np.abs(A - B)[q].max():.1f}')
            print(f'  ledge {mm:g} mm, {ghz:g} GHz {name}, within 3 dB of exact, one/two solids (average dB): ' + '; '.join(say), flush=True)
