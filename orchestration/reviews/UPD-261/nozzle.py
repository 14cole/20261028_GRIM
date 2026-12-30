"""nozzle.py CHECKOUT OUT.npz [exact]: a rocket 1.6 m long and 0.2 m wide, bare metal, with a thin-walled nozzle on its rear face, drawn as two solids that touch and as one solid with the same outside.
Four cases of wall, step from the rim down to the nozzle, and frequency. Prints how many of the levels over 0 to 180 degrees off the nose differ between the two drawings, and with "exact" how far both are from GHOST's
solution for round bodies. nozzle.py show A.npz B.npz: two versions of GRIM side by side."""
import sys, os, math, time
from pathlib import Path
for n in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'): os.environ.setdefault(n, '1')
import numpy as np
dB = lambda a: 20 * np.log10(np.maximum(np.abs(a), 1e-12)) + 10 * np.log10(4 * np.pi); angle = np.arange(0., 180., 1.); CASES = [(.65e-3, 8.7e-3, 4.), (1e-3, 8.83e-3, 3.4), (2e-3, 8.8e-3, 3.), (1.5e-3, 7.4e-3, 2.8)]
def show(paths):
    for path in paths:
        d = np.load(path); two, one, X = d['two'], d['one'], d['X']; off = np.abs(dB(two) - dB(one)); print(f'{Path(path).stem}: two solids against one, {np.sum(off > 3)} of {off.size} levels more than 3 dB apart, at most {off.max():.1f} dB')
        for i, (wall, step, ghz) in enumerate(CASES[:len(two)]):
            line = f'  wall {wall * 1e3:g} mm, step {step * 1e3:g} mm ({step * ghz / .299792458:.3f} wavelengths), {ghz:g} GHz: {np.sum(off[i] > 3):3d} of {off[i].size}, at most {off[i].max():4.1f} dB'
            if np.isfinite(X[i]).all():
                q = angle <= 30; mean = lambda v: 10 * np.log10((np.abs(v[q]) ** 2).mean(axis=0)); say = lambda v: ' / '.join(f'{x:+5.1f}' for x in (mean(v) - mean(X[i]))[::-1]); near = lambda v: ' / '.join(f'{x:3.0%}' for x in np.mean(np.abs(dB(v) - dB(X[i])) <= 3, axis=0)[::-1])
                line += f' | against the exact solution, VV / HH, average 0 to 30 degrees: two {say(two[i])} dB, one {say(one[i])} dB; looks within 3 dB: two {near(two[i])}, one {near(one[i])}'
            print(line)
if sys.argv[1] == 'show': show(sys.argv[2:]); sys.exit()
T = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(T / 'tools/GHOST'), str(T)]
from GRIM_Backend.po.calculation import round_body as rb, mesh_estimate as ME
a = np.radians(angle); looks = np.stack([np.sin(a), 0 * a, np.cos(a)], 1); R, L, NOSE, LONG = .1, 1.6, .5, .12; SIDES = 144
def turned(line, closed=False):
    """the skin that a line of (radius, place) makes, its outside to the left of the way along it"""
    line = list(line) + ([line[0]] if closed else []); around = 2 * np.pi * np.arange(SIDES + 1) / SIDES; ring = lambda r, z: np.stack([r * np.cos(around), r * np.sin(around), np.full(SIDES + 1, z)], 1); out = []
    for (r, z), (s, w) in zip(line, line[1:]):
        p, q = ring(r, z), ring(s, w)
        for i in range(SIDES):
            if s > 0: out.append((p[i], q[i], q[i + 1]))
            if r > 0: out.append((p[i], q[i + 1], p[i + 1]))
    out = np.array(out); return out if np.einsum('ij,ij->i', out[:, 0], np.cross(out[:, 1], out[:, 2])).sum() > 0 else out[:, ::-1]
rho = (R * R + NOSE * NOSE) / (2 * R); z = np.linspace(0, NOSE, 25); front = [(0., 0.)] + [(math.sqrt(rho * rho - (NOSE - v) ** 2) - (rho - R), -v) for v in z[1:]] + [(R, -L)]
exact = 'exact' in sys.argv; kept = dict(two=[], one=[], X=[]); begun = time.time()
for wall, step, ghz in CASES:
    outer = R - step; inner = outer - wall; whole = np.array(front + [(outer, -L), (outer, -L - LONG), (inner, -L - LONG), (inner, -L), (0., -L)])
    rocket, nozzle = turned(front + [(0., -L)]), turned([(outer, -L), (outer, -L - LONG), (inner, -L - LONG), (inner, -L)], closed=True); field = lambda t: ME.MeshBody(ME.MeshShape(t)).fields(looks, [ghz], workers=1)[:, 0, :2]
    kept['two'].append(field(np.concatenate([rocket, nozzle]))); kept['one'].append(field(turned(whole)))
    kept['X'].append(rb.solved_fields(rb.RoundBody(np.array([0., 0, 1]), np.zeros(3), whole, np.zeros(len(whole) - 1, int), 1., 0., 36), looks, [ghz])[:, 0, :2] if exact else np.full((len(looks), 2), np.nan + 0j))
    np.savez(sys.argv[2], **{k: np.array(v) for k, v in kept.items()}); print(f'{ghz:g} GHz: {time.time() - begun:.0f} s', flush=True)
show([sys.argv[2]])
