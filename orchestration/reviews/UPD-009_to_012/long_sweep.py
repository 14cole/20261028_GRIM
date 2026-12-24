"""Azimuth axes a little or much longer than one turn. Truth: NumPy over every stored sample, or over every direction in the sector."""
import numpy as np
from GRIM_Backend.datasets import periodic_azimuth
from GRIM_Backend.datasets.grid import RcsGrid
db = lambda x: 10 * np.log10(x)


def grid(az, level):
    return RcsGrid(az, [0.], [9., 10.], ['HH'], rcs=np.repeat(10 ** (level / 20), 2).reshape(len(az), 1, 2, 1).astype(complex),
                   units=dict(azimuth='deg', elevation='deg', frequency='GHz'))


print('statistics over azimuth')
for title, az, where, value in (('0 to 370, +10 dBsm at 365', np.arange(0, 371.), 365, 10), ('0 to 720, +10 dBsm at 500', np.arange(0, 721.), 500, 10),
                                ('0 to 360, +3 dBsm at 360 only', np.arange(0, 361.), 360, 3), ('0 to 359, +10 dBsm at 200', np.arange(0, 360.), 200, 10)):
    level = np.where(az == where, value, -20.)
    shown = {name: float(np.ravel(db(grid(az, level).statistics_dataset(name, 'azimuth').rcs_power))[0]) for name in ('mean', 'max')}
    power = 10 ** (level / 10)
    print(f'   {title:30s} mean {shown["mean"]:7.2f}, max {shown["max"]:7.2f}   all samples: mean {db(power.mean()):7.2f}, max {db(power.max()):7.2f}')
print('sector -10 to 10 deg on -1 to 361, 0 dBsm from 0 to 10 and -20 dBsm from 350 to 360')
az = np.arange(-1., 362.)
turned = (az + 180) % 360 - 180
print('   directions used:', sorted({int(v) for v in turned[periodic_azimuth.in_interval(az, -10., 10.)]}))
print('   right:          ', list(range(-10, 11)))
