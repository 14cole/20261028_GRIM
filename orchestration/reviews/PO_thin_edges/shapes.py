"""Fins with thin round edges whose size changes along the edge: the same fin meshed in 3 to 24 steps around its edge must give the same.

shapes.py CHECKOUT [GHZ ...]      Mean level over looks, and the spread of single looks between the meshes, HH and VV.
No exact answer is used here; long fins and round bodies against exact ones are in joined_edges.py and thin_edges.py.
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, sys.argv[1])
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
INCH = .0254; STEPS = (3, 6, 12, 24)


def section(chord, thick, steps, rear='round'):
    """Outline of a flat fin with a half-round front (+x) and a half-round, blunt or sharp rear, counterclockwise."""
    r = thick / 2; t = np.linspace(-np.pi / 2, np.pi / 2, steps + 1); front = np.c_[chord - r + r * np.cos(t), r * np.sin(t)]
    if rear == 'round': t = np.linspace(np.pi / 2, 3 * np.pi / 2, steps + 1); back = np.c_[r + r * np.cos(t), r * np.sin(t)]
    elif rear == 'blunt': back = np.array([[0., r], [0., -r]])
    else: back = np.array([[0., 0.]])
    return np.r_[front, back]


def fin(root, tip, span, sweep, thick, thick_tip, steps, rear='round', rows=24, shake=0., seed=0):
    """Closed mesh in meters, sizes in inches: chord along x, span along y, thickness along z. ``sweep``: how far the front moves back at the tip."""
    rng = np.random.default_rng(seed); y = np.linspace(0., 1., rows + 1); cut = []
    for k, v in enumerate(y):
        chord, t = root + v * (tip - root), thick + v * (thick_tip - thick); p = section(chord, t, steps, rear); p[:, 0] += root - sweep * v - chord
        cut.append(np.c_[p[:, 0], np.full(len(p), v * span), p[:, 1]])
    cut = np.array(cut); n = cut.shape[1]
    if shake:                                                                                # the same skin, uneven triangles: the points slide along straight lines of it
        v = y[1:-1, None] + shake / rows * rng.uniform(-1, 1, (rows - 1, n)); cut[1:-1] = cut[0] + v[:, :, None] * (cut[-1] - cut[0])
    out = []
    for k in range(rows):
        a, b = cut[k], cut[k + 1]
        for i in range(n):
            j = (i + 1) % n; out += [[a[i], b[j], a[j]], [a[i], b[i], b[j]]] if (i + k) % 2 else [[a[i], b[i], a[j]], [a[j], b[i], b[j]]]
    for c, turned in ((cut[0], False), (cut[-1], True)):
        m = c.mean(0)
        for i in range(n): j = (i + 1) % n; out.append([m, c[j], c[i]] if turned else [m, c[i], c[j]])
    tri = np.array(out) * INCH; volume = np.einsum('ij,ij->i', tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum()
    return tri if volume > 0 else tri[:, ::-1]


FINS = {
    'straight, round front and rear, 0.25 in': dict(root=8, tip=8, span=16, sweep=0, thick=.25, thick_tip=.25),
    'swept and tapered, 0.3 to 0.1 in, blunt rear': dict(root=12, tip=5, span=14, sweep=7, thick=.3, thick_tip=.1, rear='blunt'),
    'swept and tapered, 0.3 to 0.1 in, sharp rear': dict(root=12, tip=5, span=14, sweep=7, thick=.3, thick_tip=.1, rear='sharp'),
    'the same with uneven triangles': dict(root=12, tip=5, span=14, sweep=7, thick=.3, thick_tip=.1, rear='sharp', shake=.35),
}
if __name__ == '__main__':
    az = np.radians(np.arange(-60, 61, 1.)); looks = [np.c_[np.cos(az) * np.cos(e), np.sin(az) * np.cos(e), np.full(len(az), np.sin(e))] for e in np.radians([0., 5., 20.])]
    for ghz in [float(v) for v in sys.argv[2:]] or [1.5, 3., 6.]:
        for name, entries in FINS.items():
            level = []
            for steps in STEPS:
                body = MeshBody(MeshShape(fin(steps=steps, **entries)), bounces=1); level.append(np.array([20 * np.log10(np.maximum(np.abs(body.fields(l, [ghz], workers=1)[:, 0, :2]), 1e-7)) + 10 * np.log10(4 * np.pi) for l in looks]))
            level = np.array(level)                                                       # steps, elevation, look, VV/HH
            for p, pol in enumerate(('VV', 'HH')):
                ref = level[-1, :, :, p]; strong = ref > ref.max(1, keepdims=True) - 25
                print(f'{ghz:g} GHz, {name:46s} {pol}: mean level, 24 steps ' + ' '.join(f'{v:6.1f}' for v in ref.mean(1)) + ' dBsm at 0/5/20 deg up | less that of 24: ' + ', '.join(f'{s} steps ' + '/'.join(f'{v:+.1f}' for v in (level[k, :, :, p] - ref).mean(1)) for k, s in enumerate(STEPS[:-1])) + f' | looks within 25 dB of the peak, 90% within {np.percentile(np.abs(level[1, :, :, p] - ref)[strong], 90):.1f} (6 steps)', flush=True)
