"""thin_rings_random.py CHECKOUT SEED COUNT [show]: random round bodies that carry a thin sleeve ending a little before their rear rim, as two solids.
Length 0.8 to 6 m, 24 to 96 sides; the sleeve 0.4 to 4 times as thick as the height up to which two solids count as level (0.00025 of the length), and ending 0 to 4 such heights before the rim;
half of the sleeves are meshed with other sides than the body. At 1 GHz all of this is one edge to the radar: the length of rear edge that counts, over that of the rim, must be 1.
Prints how many are off by more than 0.05, 0.2 and 0.4, by where the sleeve ends."""
import sys, warnings; warnings.simplefilter('ignore')
import numpy as np
tree, seed, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.po.calculation import joints
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
def turned(line, sides, start=0.):
    """Triangles of the closed outline (radius, height), from the axis to the axis, or of a closed ring."""
    line = np.array(line, float); a = np.linspace(0, 2 * np.pi, sides + 1) + start; got = []
    for (r0, z0), (r1, z1) in zip(line, np.roll(line, -1, axis=0) if line[0, 0] > 0 else line[1:]):
        if (r0, z0) == (r1, z1): continue
        for p, q in zip(a, a[1:]):
            A, B, C, D = ([r0 * np.cos(p), r0 * np.sin(p), z0], [r0 * np.cos(q), r0 * np.sin(q), z0], [r1 * np.cos(q), r1 * np.sin(q), z1], [r1 * np.cos(p), r1 * np.sin(p), z1])
            if r0 > 0: got.append([A, B, C])
            if r1 > 0: got.append([A, C, D])
    return np.array(got)
bins = (0, .001, 1, 2, 4.001); found = []
for number in range(count):
    rng = np.random.default_rng([seed, number]); L = 10 ** rng.uniform(np.log10(.8), np.log10(6.)); R = L * rng.uniform(.02, .06); sides = int(rng.choice([24, 36, 48, 72, 96])); level = joints._LEVEL * L
    t, d = level * rng.uniform(.4, 4.), level * (0. if rng.random() < .2 else rng.uniform(.05, 4.)); other = number % 2; around = int(rng.choice([24, 36, 48, 72, 96])) if other else sides; start = rng.uniform(0, 2 * np.pi) if other else 0.
    long = L * rng.uniform(.03, .2); nose = [(0, L), (R * .5, L - 1.2 * R), (R, L - 4 * R)]
    body = turned(nose + [(R, long)] * (rng.random() < .5) + [(R, 0), (0, 0)], sides); ring = turned([(R, long), (R + t, long), (R + t, d), (R, d)], around, start)
    e = MeshBody(MeshShape(np.concatenate([body, ring])), bounces=1).edges_at(np.array([1.])); w = (e.share @ e.rungs)[:, 0]; near = e.middle[:, 2] < 8 * level
    whole = 2 * R * max(sides * np.sin(np.pi / sides), around * np.sin(np.pi / around)); found.append((d / level, t / level, other, float((w * e.length)[near].sum() / whole), number, sides, around))
f = np.array(found); off = np.abs(f[:, 3] - 1)
print(f'{tree.rstrip("/").split("/")[-1]}, seed {seed}, {count} bodies')
for other in (0, 1):
    for lo, hi in zip(bins, bins[1:]):
        q = (f[:, 2] == other) & (f[:, 0] >= lo) & (f[:, 0] < hi)
        if q.any(): print(f'  {"other sides" if other else "same sides "}, ends {"level with the rim    " if hi < .01 else f"{lo:.0f} to {hi:.0f} heights before it"}: {q.sum():3d} bodies, off by more than 0.05 / 0.2 / 0.4: {(off[q] > .05).sum()} / {(off[q] > .2).sum()} / {(off[q] > .4).sum()}')
if 'show' in sys.argv:
    for x in f[off > .2][:40]: print(f'   {int(x[4])}: ends {x[0]:.2f}, thick {x[1]:.2f}, sides {int(x[5])}/{int(x[6])}: {x[3]:.2f}')
