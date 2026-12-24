"""Crop with a step on sweeps longer than one turn: one stored in pieces, not in rising order, and one with two passes."""
import warnings
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.transforms import crop_dataset
warnings.simplefilter('ignore')
for name, azimuths, bounds, right in (
        ('180 to 359, 0 to 179, 360 to 540', np.r_[180:360, 0:180, 360:541], (170., 190.), 'none outside 170 to 190'),
        ('-180 to 540', np.arange(-180, 541), (350., 10.), 'the same directions in both passes')):
    grid = RcsGrid(azimuths.astype(float), [0.], [10.], ['VV'], rcs_power=np.ones((len(azimuths), 1, 1, 1)),
                   units=dict(azimuth='deg', elevation='deg', frequency='GHz'))
    kept = crop_dataset(grid, azimuth_range=bounds, azimuth_stride=2).azimuths
    print(f'stored {name}, crop {bounds[0]:g} to {bounds[1]:g} with step 2. Right: {right}\n  ', np.sort(kept).astype(int).tolist())
