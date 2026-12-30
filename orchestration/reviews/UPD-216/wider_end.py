"""wider_end.py CHECKOUT [LENGTH=1.35] [RADIUS=88] [LEAN=23] [SIDES=48] [front]: does "Solve the round body with GHOST" find a rocket whose boat tail (or nose cone, with ``front``) is a little wider than the tube it goes into?
Rows: how much wider its end is, mm. Columns: how far it goes into the tube, mm. right: within 0.15% of the length of the true outline; off by that many mm; refused."""
import os, pathlib, sys
tree = sys.argv[1]; keep = sys.argv; sys.argv = ['x', tree, '0', '0']
exec((pathlib.Path(__file__).resolve().parents[1]/'UPD-261/rockets_in_solids.py').read_text(encoding='utf-8').split('def judged(number)')[0]); sys.argv = keep
import numpy as np
from scipy.spatial import cKDTree
o = dict(a.split('=') for a in sys.argv[2:] if '=' in a); L, R, lean, sides = float(o.get('LENGTH', 1.35)), float(o.get('RADIUS', 88)) / 1e3, np.tan(np.radians(float(o.get('LEAN', 23)))), int(o.get('SIDES', 48)); front = 'front' in sys.argv
WIDER, DEPTH = (-1., -.5, -.3, -.2, -.1, 0., .1, .2, .3, .4, .5, 1., 2.), (0., .3, .7, 1., 2., 5., 12.)
def dense(line):
    p = np.asarray(line, float); return np.concatenate([a + np.linspace(0, 1, max(2, int(np.hypot(*(b - a)) / 5e-4)))[:, None] * (b - a) for a, b in zip(p[:-1], p[1:])])
print(f'{os.path.basename(tree)}: {"nose cone" if front else "boat tail"} of {o.get("LEAN", 23)} degrees on a tube of {1e3 * R:g} mm radius, {L:g} m long, {sides} sides; how far it goes in, mm: ' + ', '.join(f'{d:g}' for d in DEPTH))
for wide in WIDER:
    row = []
    for deep in DEPTH:
        w, d, base = wide / 1e3, deep / 1e3, .045; small = R + w - base * lean
        tail = [(0., 0.), (small, 0.), (R + w, base), (0., base)]; tube = [(0., base - d), (R, base - d), (R, L - .3), (0., L - .3)]; nose = [(0., L - .3), (R, L - .3), (R * .7, L - .15), (.015, L - .02), (0., L)]
        flip = (lambda p: [(r, L - z) for r, z in p][::-1]) if front else (lambda p: p); placed = [flip(p) for p in (tail, tube, nose)]
        shape = MeshShape(np.concatenate([turned(p, sides, 0., .06) for p in placed]))
        # What is outside: the end up to the tube's rim, the tube, and what the end's wider base shows of itself.
        at = small + (base - d) * lean; cross = [(small, 0.)]
        if d > 0 and at < R: cross += [(at, base - d), (R, base - d)] + ([(R, base - w / lean), (R + w, base), (R, base)] if w > 0 else [])
        else: cross += [(R + w, base), (R, base)]
        line = flip([(0., 0.), *cross, (R, L - .3), (R * .7, L - .15), (.015, L - .02), (0., L)])
        try:
            out = np.asarray(rb.find_round_body(shape.triangles, shape.skin).outline); far = max(cKDTree(dense(line)).query(dense(out))[0].max(), cKDTree(dense(out)).query(dense(line))[0].max()); row.append('right' if far < 1.5e-3 * L else f'{1e3 * far:.1f}')
        except Exception as error: row.append('refused' if type(error).__name__ == 'PartsApart' else type(error).__name__)
    print(f'  {wide:+5.1f} mm: ' + ' '.join(f'{x:>8s}' for x in row), flush=True)
