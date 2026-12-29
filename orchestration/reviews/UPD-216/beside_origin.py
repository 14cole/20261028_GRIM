"""beside_origin.py CHECKOUT [GHZ]: a round body of one solid whose axis lies a little beside the origin of the mesh. Is it found whole, and does GHOST's answer change?

Rockets 1.6 m long and 0.1 m in radius with 24, 36 or 72 sides, moved to the side by 0 to 0.4% of the length. Printed: the length and the radius that are found,
the share of the skin that lies on the outline, and how far the level is from that of the rocket on the origin, looks from 0 to 180 degrees off the nose.
"""
import sys, pathlib
tree, ghz = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 3.; source = pathlib.Path(__file__).with_name('other_solids.py'); __file__ = str(source); sys.argv = [str(source), tree]
exec(source.read_text().split("\ncases = {")[0])
from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
line = np.concatenate([ogive_line(1.6, .1, .4, 14)[:-1], [[.1, 0.], [0., 0.]]]); a = np.radians(np.arange(0, 181, 2.)); looks = np.stack([np.sin(a), 0*a, np.cos(a)], 1)
print(pathlib.Path(tree).name, ghz, 'GHz')
for sides in (24, 36, 72):
    first = None
    for share in (0, .02, .05, .08, .1, .12, .15, .18, .2, .22, .3, .4):
        way = 1.6*share/100*np.array([np.cos(.7), np.sin(.7), 0.])
        b = rb.find_round_body(MeshShape(solid(line, sides) + way).triangles); said = f'{sides} sides, {share:4.2f}% of the length beside the origin: '
        if b is None: print(said + 'NOT FOUND', flush=True); continue
        f = rb.solved_fields(b, looks, [ghz])[:, 0]*np.exp(0j); lev = db(f); first = lev if first is None else first; off = np.abs(lev-first)
        print(said + f'length {np.ptp(b.outline[:, 1]):.4f} m, radius {b.outline[:, 0].max():.4f} m, shown {b.shown:.3f}, axis {np.hypot(*(b.foot-way)[:2])*1e3:.2f} mm off; level within {off.max():.1f} dB, {np.mean(off < 3):.0%} within 3 dB', flush=True)
