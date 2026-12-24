"""How far out does an ISAR image keep the level of a point? Accurate and Fast PFA against the exact sum.

    python edge_levels.py CHECKOUT

A point of level 0 dB moves outwards in cross-range. The azimuth step supports +-c/(4 f step), so the highest
frequency has the smallest range and the lowest frequency the largest.
"""
import sys
import warnings

sys.path.insert(0, sys.argv[1])
warnings.simplefilter('ignore')
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.plotting.modes.isar_mode import form_isar

C = 299792458.


def field(azimuth, frequency, x):
    k = 2 * np.pi * frequency / C
    return np.exp(-2j * k[None] * x * np.sin(np.radians(azimuth))[:, None])


def dataset(azimuth, frequency, samples):
    return RcsGrid(azimuth, [0.], frequency, ['VV'], rcs=samples[:, None, :, None],
                   units={'azimuth': 'deg', 'elevation': 'deg', 'frequency': 'Hz'})


def level(x_axis, y_axis, magnitude, x, reach):
    near = np.flatnonzero(abs(x_axis - x) <= reach)
    if not len(near):
        return np.nan
    rows = np.flatnonzero(abs(y_axis) <= .3)
    return 20 * np.log10(max(float(magnitude[np.ix_(near, rows)].max()), 1e-9))


def text(value):
    return '     -' if np.isnan(value) else f'{value:6.1f}'


for band in (.05, .10, .20, .40):
    azimuth, frequency = np.linspace(-5, 5, 101), 10e9 * np.linspace(1 - band / 2, 1 + band / 2, 61)
    step = np.radians(.1)
    low, mid, high = (C / (4 * f * step) for f in (frequency[0], frequency.mean(), frequency[-1]))
    print(f'\n{frequency[0] / 1e9:g} to {frequency[-1] / 1e9:g} GHz, 0.1 degree steps. The step supports '
          f'+-{high:.2f} m at the highest, {mid:.2f} m at the middle and {low:.2f} m at the lowest frequency.')
    places = [round(q * high, 3) for q in (.5, .9, .95, 1.)] + [mid, (mid + low) / 2, .99 * low]
    print('   point at        ', ' '.join(f'{x:6.2f}' for x in places), 'm')
    for name in ('fast', 'accurate', 'backprojection'):
        out, shown, stated, said = [], None, None, ()
        for x in places:
            scene = dict(scene_half_extent_m=(low, 1.)) if name == 'backprojection' else {}
            image = form_isar(dataset(azimuth, frequency, field(azimuth, frequency, x)), reconstruction=name,
                              aperture_mode='coherent', **scene)[0][0]
            out.append(level(image['x_range'], image['y_range'], image['magnitude'], x, .25))
            shown, stated, said = (float(abs(image['x_range']).max()), image['sampling']['cross_half_extent'],
                                   image['accuracy_plan']['warnings'])
        print(f'   {name:16s}', ' '.join(text(v) for v in out), f'dB | shows +-{shown:.2f} m, states +-{stated:.2f} m')
print('\nmessages for Accurate, without a scene size:')
image = form_isar(dataset(azimuth, frequency, field(azimuth, frequency, 4.)), reconstruction='accurate', aperture_mode='coherent')[0][0]
for line in image['accuracy_plan']['warnings']:
    print('   ', line)
