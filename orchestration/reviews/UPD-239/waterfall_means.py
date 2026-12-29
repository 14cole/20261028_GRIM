"""Waterfall means of random sweeps, for comparing two versions, and how long the large one takes.
waterfall_means.py CHECKOUT SEED COUNT OUT.npz: COUNT random sweeps (1 to 40 azimuths, 1 to 7 elevations, 1 to 60 frequencies; missing samples, zeros, infinite ones, whole rows without a sample, levels from 1e-30 to 1e12, 0 and 360 degrees both stored, complex or power only, single or double precision, dBsm, dB or dBke, random subsets in random order), each with all six choices of the axes, dB, linear and phase, the mean and one cut, in tiles as the window takes them.
    Means over frequency are also compared with a plain mean, sample by sample.
waterfall_means.py compare OLD.npz NEW.npz: the blank cells must be the same and the numbers equal to 1e-9 dB.
waterfall_means.py CHECKOUT time [single|double] [ke]: 7,200 azimuths by 2,000 frequencies, seconds and the memory it takes on top of the sweep."""
import sys, time, warnings; warnings.simplefilter('ignore')
import numpy as np
if sys.argv[1] == 'compare':
    old, new = (np.load(x) for x in sys.argv[2:4]); most, moved, blank, same = {}, 0, 0, 0; assert set(old.files) == set(new.files), 'not the same sweeps'
    for key in old.files:
        a, b = old[key], new[key]; kind = key.split('|')[1]; gone = np.isfinite(a) != np.isfinite(b); blank += gone.any(); both = np.isfinite(a) & np.isfinite(b); off = np.abs(a[both]-b[both]).max(initial=0.); most[kind] = max(most.get(kind, 0.), float(off)); moved += off > 1e-9; same += np.array_equal(a, b, equal_nan=True)
    print(f'=== {len(old.files)} planes: {same} the same bit for bit, {blank} with other blank cells, {moved} with a number moved by more than 1e-9;', 'largest difference', {k: f'{v:.1e}' for k, v in sorted(most.items())}); sys.exit(bool(blank or moved))
tree = sys.argv[1]; sys.path[:0] = [tree, tree+'/tools/GHOST']
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.plotting.requests import PlotPlan, PlotRequest, prepare_image_plane
AXES = 'azimuth', 'elevation', 'frequency'
def grid(az, el, f, samples, unit, power): return RcsGrid(az, el, f, ['VV'], **({'rcs_power': samples} if power else {'rcs': samples}), units=dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_log_unit=unit))
def plane(g, chosen, x, y, **more): 
    plan = PlotPlan('a', g, tuple(chosen)); scale = more.pop('scale', 'dbsm'); phase = more.pop('phase', False); return np.array(prepare_image_plane(PlotRequest('waterfall', g, (plan,), scale=scale, phase=phase, options=dict(axes=(x, y))), plan, **more), float)
if sys.argv[2] == 'time':
    import resource
    kind = np.complex64 if 'single' in sys.argv else np.complex128; n, m = 7200, 2000; az, f = np.arange(n)*360/n, np.linspace(9., 11., m); z = np.empty((n, 1, m, 1), kind)
    for i in range(0, n, 64): z[i:i+64, 0, :, 0] = .9+np.exp(1j*np.cos(np.radians(az[i:i+64, None]))*f*10)
    z[1::3, 0, ::19] = np.nan; g = grid(az, np.zeros(1), f, z, 'dBke' if 'ke' in sys.argv else 'dBsm', False); before = resource.getrusage(0).ru_maxrss; start = time.perf_counter(); got = plane(g, (range(n), [0], range(m), [0]), 'azimuth', 'elevation')
    print(f'{tree.rsplit("/", 1)[-1]}, {kind.__name__}{", dBke" if "ke" in sys.argv else ""}: {time.perf_counter()-start:.2f} s, {(resource.getrusage(0).ru_maxrss-before)/1024:.0f} MB more at most, mean of the picture {np.nanmean(got):.6f}'); sys.exit()
seed, count, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; rng = np.random.default_rng(seed); kept, wrong, worst = {}, 0, 0.
for number in range(count):
    n = rng.integers(1, 41), rng.integers(1, 8), rng.integers(1, 61); az = np.sort(rng.choice(np.arange(0, 361, 5), n[0], replace=False)).astype(float)
    if n[0] > 2 and rng.random() < .4: az[0], az[-1] = 0., 360.
    el, f = np.arange(n[1])*2.-4, np.linspace(1, 1+rng.uniform(.01, 17), n[2]) if n[2] > 1 else np.array([3.]); z = rng.normal(size=(*n, 1))+1j*rng.normal(size=(*n, 1)); z *= 10.**rng.uniform(*sorted(rng.uniform(-15, 6, 2)), size=(*n, 1))
    z[rng.random(z.shape) < rng.choice([0, .1, .6])] = np.nan; z[rng.random(z.shape) < rng.choice([0, .1])] = 0; z[rng.random(z.shape) < rng.choice([0, .02])] = np.inf
    if rng.random() < .3: z[rng.integers(n[0])] = np.nan
    if rng.random() < .3: z[:, rng.integers(n[1])] = 0
    power, single = rng.random() < .3, rng.random() < .5; samples = np.abs(z)**2 if power else z
    if power and rng.random() < .3: samples = np.where(rng.random(z.shape) < .05, -samples, samples)
    samples = samples.astype((np.float32 if power else np.complex64) if single else (float if power else complex)); unit = str(rng.choice(['dBsm', 'dB', 'dBke'])); g = grid(az, el, f, samples, unit, power)
    chosen = [rng.permutation(k)[:rng.integers(1, k+1)] if rng.random() < .3 else np.arange(k) for k in n]+[[0]]
    for x in AXES:
        for y in AXES:
            if x == y: continue
            other = next(i for i, a in enumerate(AXES) if a not in (x, y)); name = f'{number} {x} {y}'
            for kind, more in (('dB', {}), ('linear', dict(scale='linear')), ('phase', dict(phase=True)), ('cut', dict(remaining_index=int(chosen[other][0])))):
                if kind == 'phase' and power: continue
                kept[f'{name}|{kind if kind != "dB" else "mean over "+AXES[other]}'] = plane(g, chosen, x, y, **more)
            if AXES[other] == 'frequency':
                p = np.asarray(g.power, float)[np.ix_(*chosen)][..., 0]; p = np.where(np.isfinite(p) & (p >= 0), p, np.nan)*(2e9*np.pi/299792458.*f[chosen[2]] if unit == 'dBke' else 1.); seen = np.isfinite(p).sum(2); plain = np.where(seen, np.nansum(p, 2)/np.maximum(seen, 1), np.nan); plain = np.where(plain > 0, 10*np.log10(np.where(plain > 0, plain, 1)), np.nan); plain = plain if x == 'azimuth' else plain.T
                got = kept[f'{name}|mean over frequency']; bad = not np.array_equal(np.isfinite(plain), np.isfinite(got)); off = np.nanmax(np.abs(plain-got), initial=0.) if np.isfinite(plain).any() else 0.; worst = max(worst, off); wrong += bad or off > 1e-9
                if bad or off > 1e-9: print(number, unit, single, power, x, y, bad, off)
np.savez(out, **kept); print(f'=== {tree.rsplit("/", 1)[-1]}, seed {seed}: {count} sweeps, {len(kept)} planes; means over frequency against a plain mean: {wrong} wrong, at most {worst:.1e} dB off')
