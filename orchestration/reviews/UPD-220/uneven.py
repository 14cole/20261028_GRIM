"""uneven.py CHECKOUT SEED SECONDS: does PPT warn of uneven azimuths when, and only when, a part of them weighs more than its angle? Are the numbers in its text right?

Random sweeps: one step, mixed steps, joined parts, looks missing, jitter, rounding, a full circle with and without the closing look, numbered from 0 or -180, degrees or radians.
My truth, by brute force over every run of neighboring looks: share of the looks less share of the angle, each look standing for half of the way to its neighbors, a gap counting as the step beside it.
"""
import sys, re, time
tree, seed, seconds = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); sys.path[:0] = [tree, tree+'/tools/GHOST']
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports import statistics as st
rng = np.random.default_rng(seed); end = time.time()+seconds


def data(az, unit): return RcsGrid(np.radians(az) if unit == 'rad' else az, [0.], [10.], ['VV'], rcs_power=np.ones((len(az), 1, 1, 1)), units=dict(azimuth=unit, elevation=unit, frequency='GHz', rcs_log_unit='dBsm'))


def crowded(az):
    """The runs of neighbors with the largest (share of looks - share of angle), each with both shares and its ends."""
    a = np.unique(np.round(np.mod(az, 360.), 7)); a = a[a < 360-1e-6]; n = len(a)
    if n < 3: return [(0., 0., 0., None)]
    step = np.diff(np.r_[a, a[0]+360]); beside = np.maximum(np.roll(step, 1), np.roll(step, -1)); step = np.where(step > 2*beside, beside, step); angle = step+np.roll(step, 1); angle = angle/angle.sum()
    twice = np.r_[0, np.cumsum(np.r_[angle, angle])]; ahead = np.array([size/n-(twice[size:size+n]-twice[:n]).min() for size in range(1, n)]); top = ahead.max()
    if top < 1e-3: return [(0., 0., 0., None)]
    runs = []
    for size in np.flatnonzero(ahead > top-1e-6)+1:                                   # several with the same surplus, but for the rounding of radians
        part = twice[size:size+n]-twice[:n]; runs += [(size/n-part[k], size/n, part[k], (a[k], a[(k+size-1) % n])) for k in np.flatnonzero(part < part.min()+1e-6)]
    return runs


def sweep():
    kind = str(rng.choice(['even', 'mixed', 'joined', 'missing', 'jitter', 'rounded', 'nose'])); step = float(rng.choice([.1, .25, .5, 1, 2])); start, wide = float(rng.choice([-180, -90, 0, 30.5])), float(rng.choice([20, 60, 180, 360]))
    az = start+step*np.arange(int(round(wide/step))+int(rng.integers(0, 2)))
    if kind == 'mixed': fine = step*float(rng.choice([.2, .5, .8, .95])); cut = start+wide*rng.uniform(.1, .9); az = np.r_[np.arange(start, cut, step), np.arange(cut, start+wide, fine)]
    if kind == 'joined': az = np.r_[az, az[-1]+step*float(rng.choice([1.5, 5, 20]))+step*np.arange(rng.integers(3, 40))]; az = az[az < start+360]
    if kind == 'missing': az = az[rng.random(len(az)) > rng.choice([.02, .1])]
    if kind == 'jitter': az = np.sort(az+step*float(rng.choice([.02, .1, .2]))*rng.uniform(-1, 1, len(az)))
    if kind == 'rounded': az = np.round(start+wide*np.arange(720)/719, 1); az = np.unique(az)
    if kind == 'nose': az = np.unique(np.round(np.r_[np.arange(-180, 180, step), np.arange(-20, 20, step*.1)], 6))
    return kind, az


rows = {}; bad = []
while time.time() < end:
    kind, az = sweep()
    if len(az) < 4: continue
    unit = str(rng.choice(['deg', 'rad'])); how = str(rng.choice(['all', 'sectors', 'band'])); more = {}; parts = [az]
    if how == 'sectors':
        width = float(rng.choice([5, 10, 30, 90])); edges = np.r_[np.arange(az[0], az[-1]-1e-6, width), az[-1]]; more = dict(sector_width_deg=width)
        if len(edges) < 3: continue
        if az[-1]-az[0] > 360-1e-6: az = az[az < az[0]+360-1e-6]; edges[-1] = az[0]+360
        parts = [az[(az >= lo-1e-6) & (az < hi-1e-6 if k < len(edges)-2 else az <= hi+1e-6)] for k, (lo, hi) in enumerate(zip(edges, edges[1:]))]
    if how == 'band':
        lo, hi = np.sort(rng.choice(az, 2, replace=False)); parts = [az[(az >= lo-1e-9) & (az <= hi+1e-9)]]; more = dict(azimuth_band=(np.radians(lo), np.radians(hi)) if unit == 'rad' else (lo, hi))
        if hi-lo < 1e-3 or hi > lo+359: continue
    try: found = st.uneven_azimuth_warnings([('a', data(az, unit))], **more)
    except ValueError as e: continue
    ties = [crowded(x) for x in parts if len(x)]; fits = lambda r: r[0] >= .02 and r[1] >= 1.1*r[2]; near = any(abs(r[0]-.02) < 1e-4 or abs(r[1]-1.1*r[2]) < 1e-4 for t in ties for r in t)
    must, may = any(all(map(fits, t)) for t in ties), any(any(map(fits, t)) for t in ties); row = rows.setdefault((how, kind), [0, 0, 0]); row[0] += 1; row[1] += bool(found)
    if not near and (must and not found or found and not may): row[2] += 1; bad.append(f'{how} {kind} {len(az)} looks {unit}: warned {bool(found)}, mine {max(t[0] for t in ties)}'); continue
    if found:
        got = re.search(r'([\d.]+)% of the samples lie between (\S+) and (\S+) deg, which is ([\d.]+)% of', found[0]); s, lo, hi, w = (float(v) for v in got.groups())
        same = [r for t in ties for r in t if abs(s-100*r[1]) < .51 and abs(w-100*r[2]) < .51 and all(abs((x-y+180) % 360-180) < .02 for x, y in zip((lo, hi), r[3]))]; count = re.search(r'in (\d+) of (\d+) sectors', found[0])
        if not same or count and not near and int(count[2]) != len(edges)-1: row[2] += 1; bad.append(f'{how} {kind} {len(az)} looks {unit}: {found[0][:240]} | mine {max(t[0] for t in ties)}')
print(f'{tree.split("/")[-1]} seed {seed}')
for t in bad[:8]: print('  ', t)
for k, (n, w, x) in sorted(rows.items()): print(f'   {k[0]:8s}{k[1]:8s} {n:4d} sweeps, {w:4d} with a warning, {x} wrong')
print('===', sum(r[2] for r in rows.values()), 'wrong of', sum(r[0] for r in rows.values()))
