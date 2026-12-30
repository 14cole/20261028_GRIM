"""thin_ring_levels.py CHECKOUT [CHECKOUT ...] [GHZ=3]: what the return of a rocket with a thin sleeve near its rear rim loses if the rim counts only half.
A round metal body 3 m long and 0.2 m wide with a sleeve 0.6 mm thick over its last 0.4 m that ends 0 to 1.8 mm before the rear rim, drawn as two solids and as one; one bounce, 0 to 180 degrees off the nose.
Prints how far the two solids are from the one, and both from GHOST's exact solution for round bodies: looks within 3 dB, VV and HH together."""
import os, subprocess, sys, warnings; warnings.simplefilter('ignore')
for n in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'): os.environ.setdefault(n, '1')
import numpy as np
trees, more = [a for a in sys.argv[1:] if '=' not in a], dict(a.split('=') for a in sys.argv[1:] if '=' in a)
if len(trees) > 1:
    for t in trees: subprocess.run([sys.executable, '-W', 'ignore', __file__, t, *(a for a in sys.argv[1:] if '=' in a)])
    sys.exit()
tree, ghz = trees[0], float(more.get('GHZ', 3)); sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.po.calculation import mesh_estimate as m, round_body as rb
R, L, SIDES, THICK, LONG = .1, 3., 72, .6e-3, .4
angle = np.arange(0., 180.1, 1.); a = np.radians(angle); looks = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
def turned(line):
    line = np.array(line, float); at = np.linspace(0, 2 * np.pi, SIDES + 1); got = []
    for (r0, z0), (r1, z1) in zip(line, np.roll(line, -1, axis=0) if line[0, 0] > 0 else line[1:]):
        if (r0, z0) == (r1, z1): continue
        for p, q in zip(at, at[1:]):
            A, B, C, D = ([r0 * np.cos(p), r0 * np.sin(p), z0], [r0 * np.cos(q), r0 * np.sin(q), z0], [r1 * np.cos(q), r1 * np.sin(q), z1], [r1 * np.cos(p), r1 * np.sin(p), z1])
            if r0 > 0: got.append([A, B, C])
            if r1 > 0: got.append([A, C, D])
    return np.array(got)
rho = (R * R + .6 ** 2) / (2 * R); nose = [(0. if i == 0 else np.sqrt(rho ** 2 - (.6 - v) ** 2) - (rho - R), L - v) for i, v in enumerate(np.linspace(0, .6, 13))]
dB = lambda f: 20 * np.log10(np.maximum(np.abs(f), 1e-12)) + 10 * np.log10(4 * np.pi)
field = lambda t: m.MeshBody(m.MeshShape(t), bounces=1).fields(looks, [ghz], workers=1)[:, 0, :2]
print(f'{tree.rstrip("/").split("/")[-1]}, {ghz:g} GHz, a sleeve {THICK * 1e3:g} mm thick; one solid stands level with another up to {L * .25:.2f} mm')
for before in (0., .3, .6, .8, 1.2, 1.8):
    d = before * 1e-3; top = nose + [(R, LONG), (R + THICK, LONG), (R + THICK, d)]
    whole = top + ([(R, d), (R, 0), (0, 0)] if d else [(0, 0)])
    two = np.concatenate([turned(nose + [(R, LONG)] + ([(R, d)] if d else []) + [(R, 0), (0, 0)]), turned([(R, LONG), (R + THICK, LONG), (R + THICK, d), (R, d)])])
    line = np.array(whole); X = rb.solved_fields(rb.RoundBody(np.array([0., 0, 1]), np.zeros(3), line, np.zeros(len(line) - 1, int), 1., 0., SIDES), looks, [ghz])[:, 0, :2]
    A, B = dB(field(two)), dB(field(turned(whole))); E = dB(X)
    near = lambda F, q: f'{np.mean(np.abs(F[q] - E[q]) <= 3):4.0%} ({10 * np.log10(np.mean(10 ** (F[q] / 10)) / np.mean(10 ** (E[q] / 10))):+5.1f} dB)'
    front, rear = angle <= 30, angle >= 150
    print(f'  ends {before:3.1f} mm before the rim: two solids against one, {np.sum(np.abs(A - B) > 3):3d} of {A.size} levels more than 3 dB apart, at most {np.abs(A - B).max():4.1f} dB | within 3 dB of the exact solution (error of the average), 0-30 degrees: two {near(A, front)}, one {near(B, front)}; 150-180: two {near(A, rear)}, one {near(B, rear)}', flush=True)
