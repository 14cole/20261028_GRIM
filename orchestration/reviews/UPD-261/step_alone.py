"""step_alone.py CHECKOUT OUT.npz [radius=1] [down=1] [heights=0.01,0.02,...] [bounces=1]: how much of an edge is a low step? All lengths in wavelengths (3 GHz, bare metal).

A round body with a pointed nose and a cylinder of this radius has one step of the height h all around. The step stands at 8 places along the cylinder, while nose and tail stay
where they are. Only the return of the step itself goes with exp(2jk x cos(angle)) of its place x, so a fit over the places separates it from that of nose, rear rim and everything else.
This is done with GHOST's exact solution for round bodies and with the PO Solver, once with the edges of the step in full (E) and once without them (N). The exact return of the step, X, then
tells how much w of the edge there should be at each angle and polarization: the least |X - N - w (E - N)|.
down=1: the body is thinner behind the step, as seen from the nose. down=0: it is wider.
step_alone.py show OUT.npz ...: tables."""
import sys, os, math, time
from pathlib import Path
for n in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'): os.environ.setdefault(n, '1')
import numpy as np
GHZ = 2.99792458; WAVE = .1
def fit(S, x, angle):
    """S (place, angle, pol): the part that goes with the place, and what neither part explains, relative to it"""
    k = 2 * math.pi; out = np.empty(S.shape[1:], complex); left = np.empty(S.shape[1:])
    for i, a in enumerate(angle):
        A = np.stack([np.ones(len(x)), np.exp(2j * k * x * math.cos(math.radians(a)))], 1)
        c, *_ = np.linalg.lstsq(A, S[:, i], rcond=None); out[i] = c[1]; left[i] = np.sqrt(np.mean(np.abs(S[:, i] - A @ c) ** 2, 0)) / np.maximum(np.abs(c[1]), 1e-12)
    return out, left
dB = lambda a: 20 * np.log10(np.maximum(np.abs(a), 1e-12))
def show(paths):
    groups = ((0, 15), (15, 40), (40, 70), (110, 140), (140, 165), (165, 180))
    for path in paths:
        d = np.load(path); a = d['angle']; print(f'{Path(path).name}: radius {d["radius"]} wavelengths, {"thinner" if d["down"] else "wider"} behind the step, bounces {d["bounces"]}')
        print('  weight of the edge that the exact solution asks for, median over the angles off the nose | step of PO less exact in dB, median (share within 3 dB): without edge; with edge')
        for p, pol in ((0, 'VV'), (1, 'HH')):
            for h, X, N, E, left in zip(d['height'], d['X'], d['N'], d['E'], d['left']):
                line = []
                for lo, hi in groups:
                    q = (a >= lo) & (a <= hi) & (left[0][:, p] < .3)
                    if q.sum() < 3: line.append(f'{lo}-{hi}: -'); continue
                    x, n, e = X[q, p], N[q, p], E[q, p]; edge = e - n; w = np.real((x - n) * np.conj(edge)) / np.maximum(np.abs(edge) ** 2, 1e-30)
                    say = lambda y: f'{np.median(dB(y) - dB(x)):+5.1f} ({np.mean(np.abs(dB(y) - dB(x)) <= 3):4.0%})'
                    line.append(f'{lo}-{hi}: {np.median(w):5.2f} | {say(n)}; {say(e)}')
                print(f'  {pol} h {h:5.3f}  ' + '  '.join(line))
if sys.argv[1] == 'show': show(sys.argv[2:]); sys.exit()
T = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(T / 'tools/GHOST'), str(T)]
options = dict(x.split('=') for x in sys.argv[3:] if '=' in x); radius = float(options.get('radius', 1)); down = bool(int(options.get('down', 1))); bounces = int(options['bounces']) if 'bounces' in options else None
heights = [float(x) for x in options.get('heights', '0.01,0.02,0.035,0.05,0.07,0.1,0.15').split(',')]
from GRIM_Backend.po.calculation import round_body as rb, small_roundings as SR, mesh_estimate as ME
NOSE, BODY = 3. * radius, 7.; places = -NOSE - 1.5 - np.arange(8) * .3        # behind the tip at 0
angle = np.arange(0., 180.1, 2.5); a = np.radians(angle); looks = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
def line(x, h):
    steps = 24; rho = (radius ** 2 + NOSE ** 2) / (2 * radius); z = np.linspace(0, NOSE, steps + 1); nose = [(0. if i == 0 else math.sqrt(rho ** 2 - (NOSE - v) ** 2) - (rho - radius), -v) for i, v in enumerate(z)]
    behind = radius - h if down else radius + h; end = -NOSE - BODY
    # The tail goes back to the first radius over two wavelengths, far from the step, so that the rear rim is the same for all.
    return np.array(nose + [(radius, x), (behind, x), (behind, end + 2.), (radius, end + .2), (radius, end), (0., end)]) * WAVE
def turned(l, sides):
    around = 2 * np.pi * np.arange(sides + 1) / sides; ring = lambda r, z: np.stack([r * np.cos(around), r * np.sin(around), np.full(sides + 1, z)], 1); out = []
    for (r, z), (s, w) in zip(l, l[1:]):
        p, q = ring(r, z), ring(s, w)
        for i in range(sides):
            if s > 0: out.append((p[i], q[i], q[i + 1]))
            if r > 0: out.append((p[i], q[i + 1], p[i + 1]))
    out = np.array(out); return out if np.einsum('ij,ij->i', out[:, 0], np.cross(out[:, 1], out[:, 2])).sum() > 0 else out[:, ::-1]
def exact(l): return rb.solved_fields(rb.RoundBody(np.array([0., 0, 1]), np.zeros(3), l, np.zeros(len(l) - 1, int), 1., 0., 36), looks, [GHZ])[:, 0, :2]
sides = int(max(48, 12 * round(6 * radius)))
def po(l, joined):
    was = SR.JOINED; SR.JOINED = joined
    try: return ME.MeshBody(ME.MeshShape(turned(l, sides)), bounces=bounces).fields(looks, [GHZ], workers=1)[:, 0, :2]
    finally: SR.JOINED = was
begun = time.time(); X, N, E, left = [], [], [], []
for h in heights:
    lines = [line(x, h) for x in places]; three = [[exact(l) for l in lines], [po(l, 3. * h) for l in lines], [po(l, .4 * h) for l in lines]]; got = [fit(np.array(s), places, angle) for s in three]
    for keep, one in zip((X, N, E), got): keep.append(one[0])
    left.append([one[1] for one in got]); print(f'h {h}: {time.time() - begun:.0f} s', flush=True)
    np.savez(sys.argv[2], angle=angle, height=np.array(heights[:len(X)]), X=np.array(X), N=np.array(N), E=np.array(E), left=np.array(left), radius=radius, down=down, bounces=str(bounces))
show([sys.argv[2]])
