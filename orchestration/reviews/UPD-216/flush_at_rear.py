"""flush_at_rear.py CHECKOUT: what "Solve the round body with GHOST" makes of a flare (or a sleeve) drawn around the end of a tube whose rear faces lie in one plane, with coordinates in double precision, as an Exodus file holds them, and in single precision, as an STL file does.
"right": the outline found lies within 0.1% of the body's length of the true one."""
import sys, pathlib, numpy as np
tree = sys.argv[1]; keep = sys.argv; sys.argv = ['x', tree, '0', '0']; here = pathlib.Path(__file__).resolve().parents[1]/'UPD-261'
exec((here/'into_each_other.py').read_text(encoding='utf-8').split('OVER = [')[0].replace('pathlib.Path(__file__).with_name(', '(here/')); sys.argv = keep
from scipy.spatial import cKDTree
def dense(line):
    p = np.asarray(line, float); return np.concatenate([a + np.linspace(0, 1, max(2, int(np.hypot(*(b - a)) / 5e-4)))[:, None] * (b - a) for a, b in zip(p[:-1], p[1:])])
def found(q, line):
    shape = MeshShape(q)
    try: out = np.asarray(rb.find_round_body(shape.triangles, shape.skin).outline)
    except Exception as error: return 'refused' if 'PartsApart' in type(error).__name__ else type(error).__name__
    far = max(cKDTree(dense(line)).query(dense(out))[0].max(), cKDTree(dense(out)).query(dense(line))[0].max()); return 'right' if far < 2e-3 else f'off {far * 1e3:.1f} mm'
print(tree.rstrip('/').split('/')[-1] + ': double precision, single precision in meters, in inches, and double precision with the tube turned by half a facet')
for name, lean in [*((f'flare of {x} degrees', x) for x in (10, 15, 20, 30, 45, 60)), ('ring 30 mm high, 0.1 m long', 0), ('sleeve 5 mm high, 0.3 m long', -1)]:
    if lean > 0: long = .4 * R / np.tan(np.radians(lean)); parts = pair('flare', lean, long)[0]
    else:
        high, long = (.03, .1) if lean == 0 else (.005, .3); parts = [[(0., 0.), (R, 0.), (R, 1.7), (0., 1.7)], [(0., 0.), (R + high, 0.), (R + high, long), (0., long)]]
    line = together(parts)
    for drawn in ('one through the other', 'hollow'):
        if drawn == 'hollow':
            # The same outside with a bore for the tube: no solid goes into another one.
            tube, wide = max(parts, key=lambda p: p[-1][1]), min(parts, key=lambda p: p[-1][1]); height = wide[-1][1]; top = wide[-2][0]
            solids = [turned(tube, SIDES, 0., .3), turned([(R, 0.), (wide[1][0], 0.), (max(top, R), height), (R, height), (R, 0.)], SIDES, 0., .3)] if top >= R else None
            turn = [turned(tube, SIDES, 0., .3), turned([(R, 0.), (wide[1][0], 0.), (max(top, R), height), (R, height), (R, 0.)], SIDES, np.pi / SIDES, .3)] if top >= R else None
        else: solids = [turned(p, SIDES, 0., .3) for p in parts]; turn = [turned(p, SIDES, np.pi / SIDES * i, .3) for i, p in enumerate(parts)]
        if solids is None: continue
        q, other = np.concatenate(solids), np.concatenate(turn)
        print(f'  {name}, {drawn}: ' + ', '.join(found(x, line) for x in (q, q.astype(np.float32).astype(float), (q / .0254).astype(np.float32).astype(float) * .0254, other)), flush=True)
