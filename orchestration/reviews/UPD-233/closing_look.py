"""closing_look.py CHECKOUT SEED SECONDS: ISAR and Composite of whole turns that store 0 and 360 degrees, against the same sweep that stores each direction once.
The closing look reads another level, has another phase, or fills what the first one lacks. Expected: exactly the image of the sweep whose first look is completed by hand."""
import sys, time, warnings
from pathlib import Path
import numpy as np
TREE = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(TREE), str(TREE/'tools/GHOST')]
warnings.simplefilter('ignore')
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.plotting.modes.isar_mode import form_isar
C = 299_792_458.0; rng = np.random.default_rng(int(sys.argv[2])); end = time.time()+float(sys.argv[3])
UNITS = dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm')
def grid(az, f, s, body): return RcsGrid(az, [0.], f/1e9, ['VV'], s[:, None, :, None].astype(np.complex64), units=dict(UNITS), extra=dict(time_convention='exp(+jwt)', **({'imaging_coordinate_convention': 'vehicle_coming_from_cos_sin_v1'} if body else {})))
def image(g, rows, **o):
    bands, _ = form_isar(g, azimuth_indices=list(rows), scene_half_extent_m=(.35, .35), composite_side=64, **o); return bands[0]
count, wrong, worst, kinds = 0, [], 0., {}
while time.time() < end:
    step = rng.choice([1., 2., 1.5]); az = np.arange(0, 360.+step/2, step); f = np.linspace(8.5e9, 8.5e9+rng.choice([1.5e9, 2.5e9]), int(rng.integers(21, 41)))
    n = len(az); s = np.zeros((n, len(f)), complex)
    for _ in range(3):
        x, y = rng.uniform(-.25, .25, 2); s += rng.uniform(.3, 1)*np.exp(-4j*np.pi/C*np.multiply.outer(x*np.sin(np.deg2rad(az))+y*np.cos(np.deg2rad(az)), f))
    s[-1] = s[0]; kind = rng.choice(['another level', 'another phase', 'first look lacks samples', 'first look empty', 'closing look lacks samples', 'closing look empty', 'both lack samples'])
    some = lambda: rng.permutation(len(f))[:int(rng.integers(1, len(f)-3))]
    s[-1] *= {'another level': 10**(rng.uniform(-20, 12)/20), 'another phase': np.exp(1j*rng.uniform(1, 5))}.get(kind, rng.choice([1., 2.]))
    if kind in ('first look lacks samples', 'both lack samples'): s[0, some()] = np.nan
    if kind == 'first look empty': s[0] = np.nan
    if kind in ('closing look lacks samples', 'both lack samples'): s[-1, some()] = np.nan
    if kind == 'closing look empty': s[-1] = np.nan
    if rng.random() < .3: s[int(rng.integers(3, n-3))] = np.nan
    once = s[:-1].copy(); hole = ~np.isfinite(once[0]); once[0, hole] = s[-1, hole]
    body, mode = bool(rng.random() < .5), rng.choice(['coherent', 'composite']); recon = rng.choice(['auto', 'backprojection']); flip = bool(rng.random() < .3)
    kind2 = rng.choice(['whole turn', 'sector from 0', 'sector across the seam', 'sector up to 360'])
    k = max(4, int(rng.integers(6, 40)//step)); others = {}
    if kind2 == 'whole turn': rows, rows1 = range(n), range(n-1)
    elif kind2 == 'sector from 0': rows = rows1 = range(k)                                     # 360 isn't selected: it still fills the gaps of 0
    elif kind2 == 'sector across the seam': rows, rows1 = [*range(k), *range(n-k, n)], [*range(k), *range(n-k, n-1)]
    else: rows, rows1 = range(n-k, n), None                                                    # only the closing look is selected: it stands for the direction
    o = dict(aperture_mode=mode, reconstruction=recon, flip_x=flip, window=rng.choice(['Hanning', 'Rectangular']))
    if kind2 == 'sector up to 360': alone = np.concatenate([s[n-k:n-1], s[-1:]]); reference = grid(az[n-k:], f, alone, body); rows1 = range(k)
    else: reference = grid(az[:-1], f, once, body)
    try: a = image(grid(az, f, s, body), rows, **o)
    except Exception as e: a = f'{type(e).__name__}: {e}'
    try: b = image(reference, rows1, **o)
    except Exception as e: b = f'{type(e).__name__}: {e}'
    count += 1; kinds[kind2, mode] = kinds.get((kind2, mode), 0)+1; name = f'{kind2}, {kind}, {mode}, {recon}, {"body frame, " if body else ""}{"flipped, " if flip else ""}{n} looks of {step} deg'
    if isinstance(a, str) or isinstance(b, str):
        if str(a) != str(b): wrong.append(f'{name}: {a if isinstance(a, str) else "image"} / {b if isinstance(b, str) else "image"}')
        continue
    p, q = np.asarray(a['magnitude'], float), np.asarray(b['magnitude'], float)
    if p.shape != q.shape or not np.allclose(a['x_range'], b['x_range']): wrong.append(f'{name}: other pixels {p.shape} {q.shape}'); continue
    if (np.isfinite(p) != np.isfinite(q)).any(): wrong.append(f'{name}: other shown pixels'); continue
    off = np.nanmax(abs(p-q))/np.nanmax(q); worst = max(worst, off if off < 1e-4 else 0)
    if off >= 1e-4: wrong.append(f'{name}: differs by {20*np.log10(np.nanmax(p)/np.nanmax(q)):+.2f} dB at the peak, at most {off:.3f} of the peak')
print(f'{TREE.name}: {count} images {kinds}; {len(wrong)} differ from the sweep with each direction once; the others by at most {worst:.1e} of the peak')
for line in wrong[:14]: print('   ', line)
