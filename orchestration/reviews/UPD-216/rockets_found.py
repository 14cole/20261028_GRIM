"""rockets_found.py CHECKOUT SEED COUNT [MOST=20] [FROM=0]: does "Solve the round body with GHOST" find the outline of random round rockets drawn as several solids? The rockets of UPD-261/rockets_in_solids.py: nose, one or two tubes, flat rear, flare or boat tail.
At each joint the solids touch, have a gap or stand off sideways by up to a thousandth of the length, or go into each other by up to MOST mm. Half of the bodies have parts with other sides.
Counted by the deepest overlap: right (within 0.15% of the length of the true outline), off, refused; every rocket that isn't right is named."""
import sys, pathlib, time, numpy as np
tree = sys.argv[1]; keep = sys.argv; sys.argv = ['x', tree, '0', '0']
exec((pathlib.Path(__file__).resolve().parents[1]/'UPD-261/rockets_in_solids.py').read_text(encoding='utf-8').split('def judged(number)')[0]); sys.argv = keep
seed, count = int(sys.argv[2]), int(sys.argv[3]); extra = dict(a.split('=') for a in sys.argv[4:]); most, first = float(extra.get('MOST', 20)), int(extra.get('FROM', 0))
from scipy.spatial import cKDTree
def dense(line):
    p = np.asarray(line, float); return np.concatenate([a + np.linspace(0, 1, max(2, int(np.hypot(*(b - a)) / 5e-4)))[:, None] * (b - a) for a, b in zip(p[:-1], p[1:])])
tally, told = {}, []; begun = time.time()
for number in range(first, first + count):
    rng = np.random.default_rng([seed, number, 216]); parts, said = rocket(rng); length = parts[-1][-1][1]; same = rng.random() < .5; sides = int(rng.choice([36, 48, 72])); rows = 9. if rng.random() < .5 else rng.uniform(.04, .15); shift, aside, placed, solids, deepest = 0., np.zeros(2), [], [], 0.
    for k, p in enumerate(parts):
        if k:
            how = rng.choice(['touch', 'gap', 'into', 'into', 'aside']); by = rng.uniform(0, 1e-3) * length
            if how == 'gap': shift += by
            if how == 'into': by = rng.uniform(0, 1) ** 2 * most * 1e-3; shift -= by; deepest = max(deepest, by * 1e3)
            if how == 'aside': w = rng.uniform(0, 2 * np.pi); aside = aside + by * np.array([np.cos(w), np.sin(w)])
            said[k] = f'({how}{"" if how == "touch" else f" {1e3 * by:.2f} mm"}) ' + said[k]
        q = [(r, z + shift) for r, z in p]; placed.append(q); n, at = (sides, 0.) if same or k == 0 else (int(rng.choice([36, 48, 72])), rng.uniform(0, 6)); solids.append(turned(q, n, at, rows) + [*aside, 0.])
    line = together(placed); shape = MeshShape(np.concatenate(solids))
    try:
        out = np.asarray(rb.find_round_body(shape.triangles, shape.skin).outline); far = max(cKDTree(dense(line)).query(dense(out))[0].max(), cKDTree(dense(out)).query(dense(line))[0].max()) / length; what = 'right' if far < 1.5e-3 else 'off'; how = f'off by {far * length * 1e3:.1f} mm'
    except Exception as error: what = how = 'refused' if type(error).__name__ == 'PartsApart' else type(error).__name__
    band = 'no overlap' if not deepest else '0-3 mm' if deepest < 3 else '3-8 mm' if deepest < 8 else '8 mm and more'; tally.setdefault(band, {}); tally[band][what] = tally[band].get(what, 0) + 1
    if what != 'right': told.append(f'  {number}: {how}; {length:.2f} m, {sides if same else "other"} sides: ' + '; '.join(said))
print(f'{tree.rstrip("/").split("/")[-1]}, seed {seed}, {count} rockets, {time.time() - begun:.0f} s: ' + '; '.join(f'{k}: ' + ', '.join(f'{n} {w}' for w, n in sorted(v.items(), reverse=True)) for k, v in sorted(tally.items(), key=lambda x: ['no overlap', '0-3 mm', '3-8 mm', '8 mm and more'].index(x[0]))))
print('\n'.join(told))
