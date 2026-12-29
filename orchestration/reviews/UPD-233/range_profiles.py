"""range_profiles.py CHECKOUT SEED SECONDS OUT.npz: Azimuth vs. Downrange of random sweeps with one target, formed by GRIM's own route.
For each look: level at the target (0 dB is right), the strongest false return in the area shown, and how far the area goes, against c / (4 x coarsest step).
range_profiles.py compare OLD.npz NEW.npz: the same looks in two versions, by kind of sweep."""
import sys, time
from pathlib import Path
import numpy as np
C = 299_792_458.0
KINDS = ('even', 'even, single samples missing', 'even, a block missing in all looks', 'even, a block missing in some looks', 'two steps', 'three steps', 'irregular steps', 'two steps, irregular', 'joined: looks with other steps', 'rounded', 'two bands, a gap between', 'two bands, a gap and other steps', 'steps that grow')
if sys.argv[1] == 'compare':
    old, new = (np.load(p, allow_pickle=True) for p in sys.argv[2:4]); n = min(len(old['kind']), len(new['kind'])); assert (old['kind'][:n] == new['kind'][:n]).all()
    for kind in KINDS:
        k = old['kind'][:n] == kind
        if not k.any(): continue
        row = [f"{int(k.sum()):5d} looks"]
        for name, z in (('old', old), ('new', new)):
            level, false, share = z['level'][:n][k], z['false'][:n][k], z['shown'][:n][k]
            row.append(f"{name}: target {np.percentile(level, 5):6.2f} (5%) {level.min():6.2f} (least) {level.max():5.2f} (most), false return {np.percentile(false, 95):6.1f} (95%) {false.max():6.1f} (most), shown {np.median(share):4.2f} {share.min():4.2f} to {share.max():4.2f} of the limit")
        print(f'{kind:36s}', '\n      '.join(row))
    e = np.array([a.shape == b.shape and a.tobytes() == b.tobytes() for a, b in zip(old['image'][:n], new['image'][:n])]); print('identical images by kind:', {kind: f"{int(e[old['kind'][:n] == kind].sum())} of {int((old['kind'][:n] == kind).sum())}" for kind in KINDS}); sys.exit()
TREE = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(TREE), str(TREE/'tools/GHOST')]
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.plotting.modes.az_vs_range_mode import prepare_azimuth_range
from GRIM_Backend.plotting.requests import PlotPlan, PlotRequest
rng = np.random.default_rng(int(sys.argv[2])); end = time.time()+float(sys.argv[3]); out = dict(kind=[], level=[], false=[], shown=[], image=[]); refused = {}
def sweep(kind):
    """frequencies (Hz) and which samples each of 5 looks has"""
    f0, step, n = rng.uniform(2e9, 10e9), rng.choice([5e6, 1e7, 2e7]), int(rng.integers(61, 401)); f0 = round(f0/1e7)*1e7; f = f0+step*np.arange(n)
    if kind == 'rounded': step *= rng.choice([1.25, 1/1.6, 1.1]); f = np.round((f0+step*np.arange(n))/1e6)*1e6 if step > 5e6 else np.round((f0+step*np.arange(n))/1e5)*1e5
    if kind in ('two steps', 'two steps, irregular'): m = int(rng.integers(15, n-15)); q = rng.choice([1.5, 2., 2.5, 3., 5.]); f = f0+step*np.r_[np.arange(m), m-1+q*np.arange(1, n-m+1)]; f = f if rng.random() < .5 else f0+(f[-1]-f)[::-1]
    if kind == 'three steps': a, b = sorted(rng.integers(15, n-15, 2)); q = rng.choice([1., 2., 3., 4.], 3, replace=False); f = f0+step*np.r_[0, np.cumsum(np.r_[np.full(a, q[0]), np.full(b-a, q[1]), np.full(n-b, q[2])])]
    if kind.startswith('two bands'): m = int(rng.integers(20, n-20)); q = rng.choice([1.5, 2., 3.]) if 'other' in kind else 1.; wide = rng.uniform(4, .8*min(m, n-m)); wide = round(wide) if rng.random() < .5 else wide; f = f0+step*np.r_[np.arange(m), m-1+wide+q*np.arange(n-m)]
    if kind == 'steps that grow': f = f0*np.exp(np.linspace(0, np.log(1+step*n/f0), n))
    if kind == 'irregular steps': f = f0+step*(np.arange(n)+rng.uniform(-1, 1, n)*rng.uniform(.02, .3))
    if kind == 'two steps, irregular': f = np.sort(f+rng.uniform(-1, 1, len(f))*rng.uniform(.02, .2)*np.minimum(np.gradient(f), step))
    have = np.ones((5, len(f)), bool)
    if kind == 'even, single samples missing': have[rng.random(have.shape) < rng.uniform(.005, .05)] = False
    if 'block' in kind:
        a = int(rng.integers(8, n//2)); b = a+int(rng.integers(6, n//3)); have[rng.random(5) < .6 if 'some' in kind else slice(None), a:b] = False
    if kind.startswith('joined'): q = int(rng.integers(2, 5)); f = f0+step*np.arange(n//q*q+1); have = np.ones((5, len(f)), bool); have[rng.permutation(5)[:3]] = np.arange(len(f)) % q == 0
    return f, have
while time.time() < end:
    kind = KINDS[len(out['kind'])//5 % len(KINDS)]
    f, have = sweep(kind); steps = []
    for h in have:
        d = np.diff(f[h]); usual = np.median(d); steps.append(np.percentile(d[d < 2.4*usual] if 'missing' in kind or 'irregular' in kind and 'two' not in kind else np.sort(d)[:-1] if 'two bands' in kind else d, 98 if 'irregular' in kind else 100))
    steps = np.array(steps); limit = C/4/steps; x = rng.uniform(-.93, .93)*limit.min()
    s = np.where(have, np.exp(-4j*np.pi*f*x/C), np.nan+0j)[:, None, :, None].astype(np.complex64)
    grid = RcsGrid(np.arange(5.), [0.], f/1e9, ['VV'], s, units=dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm'), extra=dict(time_convention='exp(+jwt)'))
    plan = PlotPlan('a', grid, (range(5), [0], range(len(f)), [0]))
    try: panel = prepare_azimuth_range(PlotRequest('az_vs_range', grid, (plan,), options=dict(window='Hanning', unit_name='m', unit_scale=1.))).items[0]
    except ValueError as e: refused[kind, str(e)[:80]] = refused.get((kind, str(e)[:80]), 0)+1; [out[k].append(v) for _ in range(5) for k, v in dict(kind=kind, level=np.nan, false=np.nan, shown=np.nan, image=np.zeros(0)).items()]; continue
    axis, level = np.asarray(panel['range_axis']), np.asarray(panel['display'])
    for look in range(5):
        fine = np.isfinite(level[look]); near = fine & (abs(axis-x) < max(1.2*C/2/np.ptp(f), 2*abs(axis[1]-axis[0]))); wide = fine & (abs(axis-x) > 3*C/2/np.ptp(f[have[look]])) & (abs(axis) <= limit[look])
        out['kind'].append(kind); out['level'].append(level[look][near].max() if near.any() else -99.); out['false'].append(level[look][wide].max() if wide.any() else -99.); out['shown'].append(abs(axis[fine]).max()/limit[look] if fine.any() else 0.); out['image'].append(level[look])
np.savez_compressed(sys.argv[4], image=np.array(out.pop('image'), dtype=object), **{k: np.array(v) for k, v in out.items()}); print(f"{TREE.name}: {len(out['kind'])} looks; refused {refused}")
