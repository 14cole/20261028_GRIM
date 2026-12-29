"""rounding_line.py CHECKOUT SEED SECONDS OUT.txt: random even sweeps, stored exactly, with 32 bits or rounded to few decimals (azimuth in degrees; frequency in GHz, MHz or Hz), some with a few looks missing, through form_isar (one image, Composite; three methods) and prepare_azimuth_range.
Checked: a note about rounding stands there only if that axis was rounded, with the right unit and the file's unit of frequency; no note if every step is the same. OUT.txt gets one checksum of the numbers of each image, so that two checkouts can be compared with diff."""
import sys, time, hashlib, re, warnings; warnings.simplefilter('ignore')
tree, seed, seconds, out = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]; sys.path[:0] = [tree, tree+'/tools/GHOST']
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.plotting.modes.isar_mode import form_isar
from GRIM_Backend.plotting.modes.az_vs_range_mode import prepare_azimuth_range
from GRIM_Backend.plotting.requests import PlotPlan, PlotRequest
rng = np.random.default_rng(seed); end = time.time()+seconds; count = notes_seen = quiet = wrong = 0; lines = []; C = 299792458.
while time.time() < end:
    n_az, n_f = int(rng.integers(12, 160)), int(rng.integers(12, 200)); start, span = rng.uniform(-170, 120), rng.uniform(2, 40); az = np.linspace(start, start+span, n_az); f0, band = rng.uniform(1, 12), rng.uniform(.3, 6); ghz = np.linspace(f0, f0+band, n_f)
    unit = ['GHz', 'MHz', 'Hz'][rng.integers(3)]; scale = dict(GHz=1., MHz=1e3, Hz=1e9)[unit]; kinds = [['exact', 'single', 'rounded'][rng.choice(3, p=[.2, .15, .65])] for _ in 'af']; digits = [int(rng.integers(0, 4)), int(rng.integers(1, 4))]; stored = [az.copy(), ghz.copy()]
    for k in (0, 1):
        if kinds[k] == 'rounded': stored[k] = np.round(stored[k], digits[k])
        if kinds[k] == 'single': stored[k] = stored[k].astype(np.float32).astype(float)
    if min(np.diff(stored[0]).min(), np.diff(stored[1]).min()) <= 0: continue
    if rng.random() < .25: keep = np.sort(rng.choice(n_az, n_az-int(rng.integers(1, 4)), replace=False)); az, stored[0] = az[keep], stored[0][keep]
    x, y = rng.uniform(-.3, .3, 2); f = ghz*1e9; a = np.radians(az)[:, None]; rcs = np.exp(-4j*np.pi*f/C*(x*np.sin(a)+y*np.cos(a)))[:, None, :, None].astype(np.complex64)
    grid = RcsGrid(stored[0], np.array([0.]), stored[1]*scale, ['VV'], rcs, units=dict(azimuth='deg', elevation='deg', frequency=unit, rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm'), extra=dict(time_convention='exp(+jwt)'))
    even = [np.ptp(np.diff(s)) < 1e-9*max(1., np.abs(s).max()) for s in stored]; true = {'azimuths': (kinds[0], digits[0], '°', 1.), 'frequencies': (kinds[1], digits[1], ' '+unit, scale)}
    ways = [('coherent', ['auto', 'fast', 'accurate'][rng.integers(3)])]+([('composite', 'auto')] if span > 12 else [])+[('range', '')]
    for mode, method in ways:
        try:
            if mode == 'range':
                panel = prepare_azimuth_range(PlotRequest('az_vs_range', grid, (PlotPlan('a', grid, (range(len(az)), [0], range(n_f), [0])),), options=dict(window='Hanning', unit_name='m', unit_scale=1.))).items[0]; notes, values = panel['metadata_notes'], np.asarray(panel['display'])
            else:
                bands, _ = form_isar(grid, azimuth_indices=range(len(az)), frequency_indices=range(n_f), reconstruction=method, aperture_mode=mode); notes, values = bands[0]['isar_metadata_notes'], np.asarray(bands[0]['magnitude'])
        except Exception as error: lines.append(f'{count} {mode} {method} {type(error).__name__}: {str(error)[:60]}'); continue
        said = [n for n in notes if 'rounded' in n]; lines.append(f'{count} {mode} {method} {values.shape} {hashlib.sha256(np.nan_to_num(values).tobytes()).hexdigest()[:16]}'); found = set()
        for note in said:
            m = re.fullmatch(r'(azimuths|frequencies) treated as even steps rounded to ([\d.]+)(°| GHz| MHz| Hz)', note); ok = False
            if m: axis = m[1]; found.add(axis); kind, digit, name, size = true[axis]; ok = kind == 'rounded' and m[3] == name and abs(float(m[2])/size/10.**-digit-1) < .01 and not even[axis == 'frequencies'] and not (mode == 'range' and axis == 'azimuths')
            notes_seen += 1
            if not ok: wrong += 1; print(f'WRONG {count} {mode} {method}: {note!r}; azimuth {kinds[0]} {digits[0]} step {np.diff(az).min():.4g}, frequency {kinds[1]} {digits[1]} step {np.diff(ghz).min():.4g} {unit}')
        for k, axis in enumerate(('azimuths', 'frequencies')):  # uneven only by rounding, and nothing is said: is it a coarse rounding?
            if kinds[k] == 'rounded' and not even[k] and axis not in found and not (mode == 'range' and k == 0): quiet += 1
    count += 1
open(out, 'w').write('\n'.join(lines)+'\n')
print(f'=== {tree.rsplit("/", 1)[-1]}: {count} sweeps, {notes_seen} notes, {wrong} wrong; {quiet} images of rounded uneven sweeps without a note (left as they are)')
