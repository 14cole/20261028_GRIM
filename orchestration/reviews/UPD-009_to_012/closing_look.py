"""A sweep from 0 to 360 whose closing look differs from the first: sectors and RF Compare."""
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.statistics_bands import band_statistics_dataset
from GRIM_Backend.plotting.modes import compare_mode

db = lambda power: 10 * np.log10(power)
az = np.arange(361.)


def dataset(power):
    return RcsGrid(az, [0.], [10.], ['HH'], rcs_power=np.reshape(power, (-1, 1, 1, 1)),
                   units=dict(azimuth='deg', elevation='deg', frequency='GHz'))


def statistic(power, name, start, stop):
    return f'{db(band_statistics_dataset(dataset(power), statistic=name, azimuth_band=(start, stop)).power[0, 0, 0, 0]):7.2f}'


power = np.full(361, .01); power[360] = 2.
print('0 at -20 dBsm, 360 at +3.01. Maximum, right: 3.01 for every sector')
for sector in ((-10, 10), (350, 10), (0, 10), (0, 360)):
    print(f'   {sector[0]:4} to {sector[1]:3}:', statistic(power, 'max', *sector))
power[0] = np.nan
print(f'0 missing, 360 at +3.01. Mean, right: {db((20 * .01 + 2) / 21):.2f} for both')
for sector in ((-10, 10), (350, 10)):
    print(f'   {sector[0]:4} to {sector[1]:3}:', statistic(power, 'mean', *sector))

print('RF Compare: which of the two looks counts? Right: 0, the first')
sector = getattr(compare_mode, '_azimuth_sector', None)
for start, stop in ((350, 10), (300, 60), (0, 360)):
    if sector:
        chosen = sector(start, stop, 360.)
    else:
        chosen = compare_mode.common.Sector(start, 360. if stop - start >= 360 else (stop - start) % 360., 360.)
    positions = compare_mode._sector_sample_order(az, chosen, tolerance=1e-6)[0]
    print(f'   {start:4} to {stop:3}: 0 {"counts" if 0 in positions else "is left out"}, 360 {"counts" if 360 in positions else "is left out"}')
