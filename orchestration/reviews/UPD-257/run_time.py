"""run_time.py CHECKOUT BODY FREQUENCIES [coated]: CPU seconds of one run with all bounces on one core, and how much the bounces change.
BODY: rocket (the tab's example), pipe (a hollow tube with a bottom, ten diameters long), tail (a rocket with a round pipe five diameters deep in its rear), curved (a rocket with four airfoil fins).
FREQUENCIES: a number of steps from 2 to 10 GHz, or a list such as 1,3,5,10. 72 looks, every 10 degrees at elevations 0 and 15.
run_time.py compare OLD NEW BODY FREQUENCIES [coated]: both, one after the other, twice."""
import subprocess
import sys
import time

sys.dont_write_bytecode = True
if sys.argv[1] == 'compare':
    old, new = sys.argv[2:4]
    seconds = {old: [], new: []}
    for _ in range(2):
        for tree in (old, new):
            out = subprocess.run([sys.executable, '-W', 'ignore', __file__, tree, *sys.argv[4:]], capture_output=True, text=True)
            seconds[tree].append(float(out.stdout.split()[0]))
    a, b = min(seconds[old]), min(seconds[new])
    print(f'{" ".join(sys.argv[4:]):24s} {a:6.1f} -> {b:6.1f} CPU s ({b / a:.2f})  {out.stdout.split(" ", 1)[1].strip()}', flush=True)
    sys.exit()

import numpy as np                                                       # noqa: E402

tree, what, steps = sys.argv[1:4]
sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.geometry.surface import read_surface_blocks             # noqa: E402
from GRIM_Backend.po.calculation import mesh_estimate as m                # noqa: E402


def turned(line, n):
    a = 2 * np.pi * np.arange(n) / n
    line = np.asarray(line, float)
    at = np.stack([line[:, None, 0] * np.cos(a), line[:, None, 0] * np.sin(a), np.repeat(line[:, 1:], n, 1)], -1)
    p, q = at[:-1], at[1:]
    pn, qn = np.roll(p, -1, 1), np.roll(q, -1, 1)
    t = np.concatenate([np.stack([p, pn, qn], 2).reshape(-1, 3, 3), np.stack([p, qn, q], 2).reshape(-1, 3, 3)])
    return t[np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-14]


def outward(t):
    return t if np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() > 0 else t[:, ::-1]


R = .1
s = np.linspace(0, 1, 9)
nose = np.column_stack([R * np.sqrt(1 - (1 - s) ** 2), 1.5 - .3 * s])
along = lambda a, b, n: np.column_stack([np.full(n, a[0]), np.linspace(a[1], b[1], n)])
if what == 'rocket':
    t, block, names = read_surface_blocks(tree + '/GRIM_Backend/po/example/rocket.exo')
    t = m.to_axis_frame(t) * .0254
elif what == 'pipe':
    t = outward(turned(np.concatenate([[[0., 0.], [R, 0.]], along((R, .1), (R, 2.), 20), along((.95 * R, 2.), (.95 * R, .02), 20), [[0., .02]]]), 36))
elif what == 'tail':
    t = outward(turned(np.concatenate([nose, along((R, 1.1), (R, 0.), 12), along((.8 * R, 0.), (.8 * R, 1.), 11), [[0., 1.]]]), 36))
else:
    t = outward(turned(np.concatenate([nose, along((R, 1.1), (R, 0.), 12), [[0., 0.]]]), 36))
    c = np.linspace(0, 1, 13)
    thick = .6 * (.2969 * np.sqrt(c) - .126 * c - .3516 * c ** 2 + .2843 * c ** 3 - .1036 * c ** 4)
    p = np.concatenate([np.column_stack([thick, c]), np.column_stack([-thick, c])[-2:0:-1]]) * .2 + [0, .02]
    low, high = (np.column_stack([np.full(len(p), r), p[:, 0], p[:, 1]]) for r in (.95 * R, 2.2 * R))
    q = np.roll(np.arange(len(p)), -1)
    fin = np.concatenate([np.stack([low, low[q], high[q]], 1), np.stack([low, high[q], high], 1),
                          [low[[0, i + 1, i]] for i in range(1, len(p) - 1)], [high[[0, i, i + 1]] for i in range(1, len(p) - 1)]])
    fin = outward(fin - fin.mean(axis=(0, 1))) + fin.mean(axis=(0, 1))
    turn = lambda a: np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1.]])
    t = np.concatenate([t] + [fin @ turn(i * np.pi / 2 + .3) for i in range(4)])
f = np.array([float(x) for x in steps.split(',')]) if ',' in steps else np.linspace(2., 10., int(steps))
az, el = (g.ravel() for g in np.meshgrid(np.radians(np.arange(0, 360, 10.)), np.radians([0., 15.])))
looks = np.stack([np.cos(az) * np.cos(el), np.sin(az) * np.cos(el), np.sin(el)], 1) @ m.to_axis_frame(np.eye(3))
coated = 'coated' in sys.argv
Z = np.full((1, len(f)), (150 + 60j) / 376.730313668) if coated else None
body = m.MeshBody(m.MeshShape(t, skin=np.ones(len(t), int)) if coated else m.MeshShape(t), bounces=None)
begun = time.process_time()
a = body.fields(looks, f, impedance=Z, workers=1)
seconds = time.process_time() - begun
print(f'{seconds:.2f} {len(t)} triangles, {len(looks)} looks, {len(f)} frequencies, up to {int(body.most_bounces.max())} bounces')
