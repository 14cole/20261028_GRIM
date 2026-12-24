"""Composite of one 0 dBsm point where some azimuths hold no data: highest level far away from the point."""
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.plotting.modes.isar_mode import form_isar

UNITS = dict(azimuth='deg', elevation='deg', frequency='GHz')


def field(az, f):
    a = np.radians(az)[:, None]
    return np.exp(-4j * np.pi * f / .299792458 * (.3 * np.sin(a) - .2 * np.cos(a)))


def far(grid, **options):
    try:
        band = form_isar(grid, aperture_mode='composite', scene_half_extent_m=(1., 1.), composite_side=128, **options)[0][0]
    except ValueError as problem:
        return f'refused: {problem}'
    away = np.hypot(band['x_range'][:, None] - .3, band['y_range'][None] + .2) > .4
    return f"{20 * np.log10(np.nan_to_num(band['magnitude'])[away].max()):6.1f} dB"


def gaps(az, empty):
    f = np.linspace(9., 11., 21); v = field(az, f)
    v[np.isin(np.round(az, 3), np.round(empty, 3))] = np.nan
    return far(RcsGrid(az, [0.], f, ['VV'], rcs=v[:, None, :, None], units=UNITS))


circle = np.arange(0, 360, .5)
print('without a gap, right:                   ', gaps(circle, []))
print('100, 100.5, 102.5 and 103 deg empty:    ', gaps(circle, [100, 100.5, 102.5, 103]))
print('100 to 103 and 106 to 109 deg empty:    ', gaps(circle, [*np.arange(100, 103, .5), *np.arange(106, 109, .5)]))
print('sector 0 to 60, 1 and 1.5 deg empty:    ', gaps(np.arange(0, 60.1, .5), [1., 1.5]))
keep = (circle < 100) | (circle >= 130)
low, high = np.linspace(8, 10, 21), np.linspace(10, 12, 21)
joined = RcsGrid.join_many(
    RcsGrid(circle, [0.], low, ['VV'], rcs=field(circle, low)[:, None, :, None], units=UNITS),
    RcsGrid(circle[keep], [0.], high, ['VV'], rcs=field(circle[keep], high)[:, None, :, None], units=UNITS))
f = np.asarray(joined.frequencies)
print('two bands joined at 10 GHz, gap of 30 deg in the upper one. Image of 10.1 to 12 and of 10 to 12 GHz:')
for name in ('fast', 'auto'):
    print(f'   {name}:', *(far(joined, frequency_indices=np.flatnonzero(f > limit).tolist(), reconstruction=name) for limit in (10.05, 9.99)))
