"""gap_by_flare.py CHECKOUT SEED COUNT: a round body with a deep gap and a wide, shallow one that ends just before the body flares or narrows, against the same body without both.
Both gaps must be found, whatever the shape of the shallow one (V, flat floor, arc), its distance from the corner, or how many decimals the files hold. Without the shallow gap only the deep one must be found. Meters."""
import collections, sys
sys.dont_write_bytecode = True; tree, seed, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); sys.path[:0] = [tree, tree+'/tools/GHOST']
import numpy as np
from GRIM_Backend.assembly.calculation.ring_gaps import gap_places
rng = np.random.default_rng(seed); tally = collections.OrderedDict(); shown = []
for number in range(count):
    R, L = rng.uniform(.04, .25), rng.uniform(.6, 2.5); deep, wide = rng.uniform(.004, .012), rng.uniform(.005, .02); low, long = float(np.exp(rng.uniform(np.log(1e-4), np.log(1.5e-3)))), rng.uniform(.01, .08); corner = rng.uniform(.25, .45)*L; off = float(rng.choice([0., 1e-4, 1e-3, 5e-3]))
    flare = np.deg2rad(rng.choice([-1, 1])*rng.uniform(4, 60)); run = min(.08*L, .8*R/max(np.tan(abs(flare)), .1)); shape = str(rng.choice(['V', 'floor', 'arc'])); decimals = [None, 6, 5, 4][int(rng.integers(4))]
    nose = [(0., L), *((R*np.sin(t), L-.6*R+.6*R*np.cos(t)) for t in np.linspace(.15, np.pi/2, int(rng.integers(8, 40))))]; at = corner+off+long; deep_at = rng.uniform(at+.05*L, L-.8*R-.03)
    big = [(R, deep_at+wide/2), (R-deep, deep_at+wide/2-1e-3), (R-deep, deep_at-wide/2+1e-3), (R, deep_at-wide/2)]
    x = {'V': [0, .5, 1], 'floor': [0, .1, .9, 1], 'arc': np.linspace(0, 1, 9)}[shape]; y = {'V': [0, 1, 0], 'floor': [0, 1, 1, 0], 'arc': 4*np.linspace(0, 1, 9)*(1-np.linspace(0, 1, 9))}[shape]
    small = [(R-low*b, at-long*a) for a, b in zip(x, y)]; tail = [*([(R, corner)] if off else []), (R+run*np.tan(flare), corner-run), (R+run*np.tan(flare), 0.), (0., 0.)]
    keep = lambda p: np.array(p) if decimals is None else np.round(np.array(p), decimals)
    clean = keep([*nose, *([] if off else [(R, corner)]), *tail])
    for what, line, want in (('both', [*nose, *big, *small, *tail], 2), ('deep alone', [*nose, *big, *([] if off else [(R, corner)]), *tail], 1)):
        if decimals is not None and what == 'both' and round(low, decimals) == 0: continue
        found = gap_places(keep(line), clean); stored = 'exact' if decimals is None else f'{decimals} decimals'; key = (what, 'at the corner' if off == 0 else f'{off*1e3:.1f} mm before it', shape); t = tally.setdefault(key, [0, 0, 0]); t[0] += 1; t[1] += len(found) < want; t[2] += len(found) > want
        if len(found) != want and len(shown) < 5: shown.append(f'   {what}, {stored}: {len(found)} found; {shape} {low*1e3:.2f} mm deep, {long*1e3:.0f} mm wide, {off*1e3:.1f} mm before a corner of {np.rad2deg(flare):.0f} degrees; radius {R*1e3:.0f} mm, the other {deep*1e3:.1f} mm deep')
print(tree.rsplit('/', 1)[-1], 'seed', seed)
for key, t in sorted(tally.items()): print(f'  {key[0]:11s} {key[1]:16s} {key[2]:6s} {t[0]:5d} bodies: one not found in {t[1]}, a false one in {t[2]}')
print('\n'.join(shown))
