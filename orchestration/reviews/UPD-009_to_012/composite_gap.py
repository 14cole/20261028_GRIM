"""ISAR composite of one point, 0 dBsm at (0.3, -0.2) m, over a full turn with some azimuths stored without data.

The point must stay a point: far from it the image should read about -48 dB, as it does when the same azimuths are left out.
"""
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.plotting.modes.isar_mode import form_isar
f, az = np.linspace(9e9, 11e9, 21), np.arange(0, 360, .5)
look = np.radians(az)[:, None]
field = np.exp(-4j * np.pi * f / 299792458. * (.3 * np.sin(look) - .2 * np.cos(look)))


def far(first, count, method, leave_out=False):
    values, axis = field.copy(), az
    values[first:first + count] = np.nan
    if leave_out:
        keep = np.isfinite(values).all(1)
        values, axis = values[keep], az[keep]
    grid = RcsGrid(axis, [0.], f, ['VV'], rcs=values[:, None, :, None], units=dict(azimuth='deg', elevation='deg', frequency='Hz'))
    try:
        band = form_isar(grid, reconstruction=method, window='Hanning', aperture_mode='composite', scene_half_extent_m=(1., 1.), composite_side=128)[0][0]
    except Exception as error:
        return 'refused: ' + str(error)[:60]
    away = np.hypot(band['x_range'][:, None] - .3, band['y_range'][None] + .2) > .4
    return f'{20 * np.log10(np.nan_to_num(band["magnitude"])[away].max()):+.1f}'


print('highest level more than 0.4 m from the point, in dB')
print('no gap:', far(0, 0, 'fast'), '| 30 deg gap, azimuths left out:', far(100, 60, 'fast', True))
for width in (16, 30, 60):
    for method in ('fast', 'auto'):
        print(f'{width / 2:g} deg without data, {method}, from 50, 50.5, 51 ... deg:', [far(first, width, method) for first in range(100, 105)])
