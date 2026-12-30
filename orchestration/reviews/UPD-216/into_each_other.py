"""into_each_other.py CHECKOUT [SIDES=72] [ROWS=9] [OVER=0,.3,1,2,3,5,8,12,20,40,100]: what "Solve the round body with GHOST" makes of two round solids of which one goes into the other: a tube 1.7 m long, 0.2 m across, with a nose cone, a boat tail or a flare of its own whose end lies OVER mm inside the tube.
"right": the outline found lies within 0.1% of the body's length of the true one; "off N mm": it doesn't; or a letter for the words GRIM refuses with. ROWS: triangles along each piece of the outline in units of the radius (9: one row)."""
import sys, pathlib, numpy as np
tree = sys.argv[1]; opt = dict(a.split('=') for a in sys.argv[2:]); sides, rows = int(opt.get('SIDES', 72)), float(opt.get('ROWS', 9)); over = [float(x) for x in opt.get('OVER', '0,.3,1,2,3,5,8,12,20,40,100').split(',')]
keep = sys.argv; sys.argv = ['x', tree, '0', '0']; here = pathlib.Path(__file__).resolve().parents[1]/'UPD-261'
exec((here/'into_each_other.py').read_text(encoding='utf-8').split('OVER = [')[0].replace("pathlib.Path(__file__).with_name(", "(here/")); sys.argv = keep
from scipy.spatial import cKDTree
def dense(line):
    p = np.asarray(line, float); return np.concatenate([a + np.linspace(0, 1, max(2, int(np.hypot(*(b - a)) / 5e-4)))[:, None] * (b - a) for a, b in zip(p[:-1], p[1:])])
print(f'{tree.rstrip("/").split("/")[-1]}, {sides} sides, rows of {rows:g} radii: what the check box makes of it, by how far one solid goes into the other, mm: ' + ', '.join(f'{x:g}' for x in over)); seen = {}
for kind, leans in (('nose cone', (15, 30, 45, 60)), ('boat tail', (10, 20, 30, 45)), ('flare', (15, 30, 45))):
    for lean in leans:
        row = []
        for b in over:
            parts, _ = pair(kind, lean, b * 1e-3); line = together(parts); q = np.concatenate([turned(p, sides, 0., rows) for p in parts])
            try:
                shape = MeshShape(q); found = rb.find_round_body(shape.triangles, shape.skin); out = np.asarray(found.outline); far = max(cKDTree(dense(line)).query(dense(out))[0].max(), cKDTree(dense(out)).query(dense(line))[0].max()); row.append('right' if far < 2.5e-3 else f'off {far * 1e3:.1f}')
            except Exception as error: said = f'{type(error).__name__}: {getattr(error, "told", lambda *_: error)("meters", 1.) if hasattr(error, "told") else error}'; seen.setdefault(said[:150], chr(65 + len(seen))); row.append(seen[said[:150]])
        print(f'  {kind} of {lean:2d} degrees: ' + '  '.join(f'{x:>9}' for x in row), flush=True)
for words, letter in seen.items(): print(f'  {letter} = {words}')
