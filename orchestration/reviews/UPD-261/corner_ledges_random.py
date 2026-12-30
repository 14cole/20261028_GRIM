"""corner_ledges_random.py CHECKOUT SEED SECONDS [show]: random rockets with a small ledge right at a corner of the outline, against GHOST's exact round-body solution. PO alone.
Pointed nose cone of 8 to 45 degrees on a tube, half of them with a boat tail of 8 to 30 degrees; at each of those corners a ledge of 0.005 to 0.05 wavelengths, either way.
"one" is drawn as one solid: the ledge's own edge counts in part there. "two" is drawn as solids that touch: one edge between the two outer walls (CHECKOUT needs the thin contacts' remedy for that).
"none" is the same rocket without the ledges, as one solid. Looks every degree, levels within 40 dB of the highest."""
import os, sys, time, warnings; warnings.simplefilter('ignore')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
tree, seed, seconds = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.po.calculation import round_body as rb
from GRIM_Backend.po.calculation.mesh_estimate import C0, MeshBody, MeshShape
def turned(line, n):
    a = 2 * np.pi * np.arange(n) / n; ring = [np.stack([r * np.cos(a), r * np.sin(a), np.full(n, z)], axis=1) for r, z in line]; got = []
    for one, two in zip(ring[:-1], ring[1:]):
        for i in range(n):
            j = (i + 1) % n; got += [t for t in ((one[i], one[j], two[j]), (one[i], two[j], two[i])) if np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) > 1e-12]
    return np.array(got)
AZ = np.arange(0., 181.); a = np.radians(AZ); looks = np.stack([np.sin(a), np.zeros(len(a)), np.cos(a)], axis=1); level = lambda f: 20 * np.log10(np.abs(f[:, 0, :2]) + 1e-12) + 10 * np.log10(4 * np.pi)
sectors = ((0, 30), (30, 60), (60, 120), (120, 180)); told, began, number = [], time.time(), 0
while time.time() - began < seconds:
    rng = np.random.default_rng([seed, number]); number += 1; ghz = rng.uniform(1, 5); wave = C0 / ghz / 1e9; R, length = rng.uniform(.04, .12), rng.uniform(.6, 1.2); cone, tail = np.radians(rng.uniform(8, 45)), np.radians(rng.uniform(8, 30)) * (rng.random() < .5)
    ledge = lambda: rng.choice([-1, 1]) * 10 ** rng.uniform(np.log10(.005), np.log10(.05)) * wave
    front, back = ledge(), ledge()
    def outline(front, back):
        """Each solid's rows of (radius, z), from the rear axis up."""
        r = R + front; nose = [(r, length), (0., length + r / np.tan(cone))]; parts = [[(R, 0.), (R, length)], nose]
        if tail: q = R + back; h = .4 * q / np.tan(tail) if .4 * q / np.tan(tail) < .3 else .3; parts.insert(0, [(q - h * np.tan(tail), -h), (q, 0.)])
        return parts
    def line(parts):
        rows = [(0., parts[0][0][1])] + [p for part in parts for p in part]; return np.array([rows[0]] + [q for p, q in zip(rows[:-1], rows[1:]) if np.hypot(q[0] - p[0], q[1] - p[1]) > 1e-9])
    parts = outline(front, back); n = int(rng.choice([36, 48, 72])); exact_line = line(parts)
    e = level(np.asarray(rb.solved_fields(rb.RoundBody(np.array([0., 0, 1]), np.zeros(3), exact_line[::-1], np.zeros(len(exact_line) - 1, int), 1., 0., n), looks, [ghz])))
    closed = lambda part: turned([*([(0., part[0][1])]), *part, *([(0., part[-1][1])] if part[-1][0] > 0 else [])], n)
    ways = [turned(exact_line, n), np.concatenate([closed(p) for p in parts]), turned(line(outline(0., 0.)), n)]; f = [level(MeshBody(MeshShape(t)).fields(looks, [ghz], workers=1)) for t in ways]
    row = np.array([[[(np.abs(x[q, p] - e[q, p]) <= 3).sum(), np.abs(x[q, p] - e[q, p]).sum(), q.sum()] for lo, hi in sectors for q in [(e[:, p] > e[:, p].max() - 40) & (AZ >= lo) & (AZ <= hi)]] for x in f for p in (0, 1)]).reshape(3, 2, 4, 3)
    told.append(row)
    if 'show' in sys.argv: print(f'  {number - 1}: {ghz:.1f} GHz, cone {np.degrees(cone):.0f}, tail {np.degrees(tail):.0f} degrees, ledges {1e3 * front:+.1f}/{1e3 * back:+.1f} mm: near the nose one/two/none ' + '/'.join(f'{100 * r[:, 0, 0].sum() / r[:, 0, 2].sum():.0f}' for r in row) + '%', flush=True)
total = np.sum(told, axis=0); print(f'{tree.rstrip("/").split("/")[-1]}, seed {seed}: {len(told)} rockets; within 3 dB of exact (mean distance in dB), one / two / none')
for p, pol in enumerate(('VV', 'HH')): print(f'  {pol}: ' + '; '.join(f'{lo}-{hi} deg {" / ".join(f"{100 * total[k, p, s, 0] / total[k, p, s, 2]:.0f}%" for k in range(3))} ({" / ".join(f"{total[k, p, s, 1] / total[k, p, s, 2]:.1f}" for k in range(3))})' for s, (lo, hi) in enumerate(sectors)))
