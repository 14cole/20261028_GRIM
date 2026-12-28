"""Are cuts on ISAR images the same as in the version before? The same masks, on images of every method, with and without declared body axes. (UPD-182)

    python same_cuts.py CHECKOUT OUT.npz
    python same_cuts.py OLD.npz NEW.npz
"""
import os
import sys
from collections import Counter

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(name, '1')
import numpy as np

if sys.argv[1].endswith('.npz'):
    old, new = map(np.load, sys.argv[1:3])
    found = Counter()
    for name in sorted(new):
        if name.endswith('azimuths') and name in old:
            same = np.array_equal(old[name], new[name])
            found[f'azimuths of a cut, {"body axes" if "True" in name else "plain axes"}: ' + ('the same' if same else 'in the opposite order' if np.array_equal(old[name][::-1], new[name]) else 'OTHERS')] += 1
        elif name in old and old[name].dtype.kind == new[name].dtype.kind == 'c':
            found['values of a cut: ' + ('identical' if np.array_equal(old[name], new[name]) else f'DIFFERENT by up to {np.nanmax(abs(old[name] - new[name])):.2g}')] += 1
        elif name in old:
            found[f'Composite, the version before: {old[name] if old[name].dtype.kind == "U" else "a cut"}; now: {new[name] if new[name].dtype.kind == "U" else "a cut"}'] += 1
    for text, count in sorted(found.items()):
        print(f'{count:4d}  {text}')
    sys.exit()

sys.path.insert(0, sys.argv[1])
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.isar import masking
from GRIM_Backend.isar.source_frame import VEHICLE_FRAME
from GRIM_Backend.scripting import api
C = 299_792_458.
kept = {}
for case in range(4):
    rng = np.random.default_rng([91, case])
    span, looks, steps = rng.uniform(8, 30), int(rng.integers(61, 121)), int(rng.integers(31, 62))
    az = np.linspace(-span / 2, span / 2, looks) + rng.uniform(-90, 90)
    f = np.linspace(8, rng.uniform(9, 11), steps) * 1e9
    k, a = 4 * np.pi * f / C, np.radians(az)[:, None]
    for declared in (False, True):
        whole = 0
        for x, y, v in [(.1, .2, 1.), (-.3, -.15, .6j), (.25, -.3, .4)]:
            path = -(x * np.cos(a) + y * np.sin(a)) if declared else x * np.sin(a) + y * np.cos(a)
            whole = whole + v * np.exp(-1j * k * path)
        grid = RcsGrid(az, [0.], f / 1e9, ['VV'], rcs=whole[:, None, :, None], units=dict(azimuth='deg', elevation='deg', frequency='GHz'),
                       extra=dict(imaging_coordinate_convention=VEHICLE_FRAME) if declared else {})
        for method in ('auto', 'fast', 'accurate', 'backprojection'):
            for flips in ((False, False), (True, False)):
                label = f'{case} {declared} {method} {flips[0]:d}'
                try:
                    band, = api.form_isar(grid, reconstruction=method, retain_complex=True, flip_x=flips[0], flip_y=flips[1])[0]
                    recipe = dict(dataset=grid, bands=[list(range(looks))], freq_indices_sorted=list(range(steps)), freq_hz=f, elev_idx=0, pol_idx=0, elevation_deg=0.,
                                  window_name='Hanning', recon=method, unit_name='m', flip_x=flips[0], flip_y=flips[1])
                    image = masking.image_from_band(band, recipe)
                    (_, inner), (_, outer) = masking.comparison_cuts(image, np.array([[-.05, .05], [.3, .05], [.3, .4], [-.05, .4]]), name='cut')
                except Exception as problem:
                    kept[label] = np.array(f'{type(problem).__name__}: {problem}'[:200])
                    continue
                order = np.argsort(inner.azimuths)
                kept[label] = np.concatenate([np.asarray(r.rcs)[order, 0, :, 0].ravel() for r in (inner, outer)])
                kept[label + ' azimuths'] = np.asarray(inner.azimuths)
np.savez(sys.argv[2], **kept)
print(len([n for n in kept if not n.endswith('azimuths')]), 'cuts kept')
