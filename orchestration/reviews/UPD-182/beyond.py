"""What does a cut on a Composite hold if the mask lies farther out than the azimuth steps support? (UPD-182)

    python beyond.py CHECKOUT [distance / supported distance ...]

A target of 0 dB at every azimuth stands ahead of the center (azimuth 0), another one near the center. The samples are a full circle in
steps of 1 degree from 2 to 3 GHz. The mask is drawn around the target ahead. Printed: its level on the Composite before the cut, the
level of Include over azimuth, which should be 0 dB, and the same for a cut of only those azimuths at which the looks support the place.
"""
import os
import sys
import time

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(name, '1')
sys.path.insert(0, sys.argv[1])
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.isar import masking
from GRIM_Backend.scripting import api

C = 299_792_458.
STEP = 1.
az, f = np.arange(-180, 180, STEP), np.linspace(2, 3, 41) * 1e9
k, a = 4 * np.pi * f / C, np.radians(az)[:, None]
limit = C / (4 * f[-1] * np.radians(STEP))                      # what every look supports across its line of sight at the highest frequency
print(f'{len(az)} looks in steps of {STEP:g} deg, {f[0] / 1e9:g} to {f[-1] / 1e9:g} GHz in {len(f)}: {limit:.2f} m to each side, {C / (4 * (f[1] - f[0])):.2f} m along')


def field(x, y):
    return np.exp(-1j * k * (x * np.sin(a) + y * np.cos(a)))


def cut(whole, rows, r):
    """Level of Include over azimuth in dB, and the level of the target on the Composite."""
    grid = RcsGrid(az, [0.], f / 1e9, ['VV'], rcs=whole[:, None, :, None], units=dict(azimuth='deg', elevation='deg', frequency='GHz'))
    band, = api.form_isar(grid, azimuth_indices=rows, aperture_mode='composite', retain_complex=True)[0]
    near = np.ix_(abs(band['x_range']) < .05, abs(band['y_range'] - r) < .05)
    image = masking.image_from_band(band, dict(dataset=grid, bands=[rows], freq_indices_sorted=list(range(len(f))), freq_hz=f, elev_idx=0, pol_idx=0, elevation_deg=0.,
                                               window_name='Hanning', recon='auto', unit_name='m', flip_x=False, flip_y=False))
    begun = time.time()
    (_, inner), _ = masking.comparison_cuts(image, np.array([[-.35, r - .35], [.35, r - .35], [.35, r + .35], [-.35, r + .35]]), name='cut')
    power = np.mean(abs(inner.rcs[:, 0, len(f) // 5:-(len(f) // 5), 0]) ** 2, axis=1)
    return np.asarray(inner.azimuths), power, 20 * np.log10(np.nanmax(band['magnitude'][near])), time.time() - begun


def level(azimuths, power, center):
    return 10 * np.log10(np.mean(power[abs((azimuths - center + 180) % 360 - 180) <= 5]))


for ratio in [float(text) for text in sys.argv[2:]] or [.6, .9, 1.05, 1.2, 1.5, 2.]:
    r = ratio * limit
    whole = field(0., r) + field(.2, -.1)
    azimuths, power, shown, seconds = cut(whole, list(range(len(az))), r)
    line = f'target {r:.2f} m ahead = {ratio:.2f} times: {shown:5.1f} dB on the Composite; Include reads ' + ', '.join(f'{level(azimuths, power, c):.1f}' for c in (0, 30, 60, 90)) + ' dB at 0, 30, 60, 90 deg'
    if ratio > 1:
        half = np.degrees(np.arcsin(.8 / ratio)) - 5            # where the target and its mask are within what a look supports
        rows = [int(i) for i in np.flatnonzero(abs(az) <= half)]
        azimuths, power, shown, _ = cut(whole, rows, r)
        inner = abs(azimuths) < .6 * half
        line += f'; cut from +/-{half:.0f} deg alone: {10 * np.log10(power[inner].min()):.1f} to {10 * np.log10(power[inner].max()):.1f} dB within +/-{.6 * half:.0f} deg'
    print(line, flush=True)
