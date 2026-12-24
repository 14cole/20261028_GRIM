"""Random crops, written to a file so that two versions can be compared. Usage: crops.py OUT SEED N"""
import sys, json, warnings
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.transforms import crop_dataset
out, seed, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
rng = np.random.default_rng(seed); found = []
for k in range(count):
    span = float(rng.choice([30, 90, 180, 300, 359, 360, 360, 361, 370, 450, 720, 1080])); step = float(rng.choice([.5, 1, 1, 2, 2.5, 3, 5, 7]))
    start = float(rng.choice([0, 0, -180, -180, -10, -1, -360, int(rng.integers(-360, 360))]))
    v = np.arange(0, span+1e-9, step)
    if rng.random() < .7 and v[-1] != span: v = np.r_[v, span]
    v = v+start
    how = rng.choice(['up', 'up', 'down', 'pieces', 'mixed'])
    if how == 'down': v = v[::-1]
    if how == 'pieces': c = np.sort(rng.integers(0, len(v)+1, 2)); v = np.r_[v[c[0]:c[1]], v[:c[0]], v[c[1]:]]
    if how == 'mixed': v = rng.permutation(v)
    unit = str(rng.choice(['deg', 'deg', 'rad'])); f = np.pi/180 if unit == 'rad' else 1.
    lo = float(rng.choice([int(rng.integers(-400, 400)), rng.choice(v), 0, -10, 350, 170])); hi = float(rng.choice([lo, lo+int(rng.integers(-360, 360)), int(rng.integers(-400, 400)), 10, 190, rng.choice(v)]))
    st = int(rng.choice([1, 2, 2, 3, 4]))
    g = RcsGrid(v*f, [0.], [9.], ['HH'], rcs_power=np.arange(1., len(v)+1).reshape(-1, 1, 1, 1), units=dict(azimuth=unit, elevation='deg', frequency='GHz'))
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        try: got = (crop_dataset(g, azimuth_range=(lo*f, hi*f), azimuth_stride=st).power.ravel().astype(int)-1).tolist()
        except Exception as e: got = f'{type(e).__name__}: {e}'
    found.append(dict(how=str(how), unit=unit, lo=lo, hi=hi, step=st, span=float(np.ptp(v)), got=got, v=np.round(v, 3).tolist() if len(v) < 1500 else None))
json.dump(found, open(out, 'w'))
