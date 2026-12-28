"""The table of Assembly's Results page with All, against Plotting's own statistics of the same built file.

    PYTHONPATH=CHECKOUT:CHECKOUT/tools/GHOST python same_as_plotting.py BUILT.grim
"""
import sys

import numpy as np

from GRIM_Backend.assembly.response_comparison import range_statistics, read_response_cuts
from GRIM_Backend.datasets.grid import RcsGrid

grid = RcsGrid.load(sys.argv[1])
cuts = [(float(frequency), float(elevation)) for elevation in grid.elevations for frequency in grid.frequencies]
print(f'{len(grid.azimuths)} azimuths, {len(grid.elevations)} elevations, {len(grid.frequencies)} frequencies')
wrong = 0
for channel, polarization in enumerate(map(str, grid.polarizations)):
    azimuths, power = read_response_cuts(sys.argv[1], cuts=cuts, polarization=polarization)
    table = range_statistics(azimuths, power, np.ones(len(azimuths), dtype=bool))
    for statistic, key in (('mean', 'average'), ('median', 'median'), ('max', 'peak')):
        reduced = grid.statistics_dataset(statistic, axes=('azimuth', 'elevation', 'frequency'))
        other = float(10 * np.log10(np.asarray(reduced.power).reshape(-1, len(grid.polarizations))[0, channel]))
        right = abs(table[key] - other) < 1e-4
        wrong += not right
        print('right' if right else 'WRONG', f'{polarization} {key}: Results {table[key]:.4f} dBsm, Plotting {other:.4f} dBsm')
print(f'=== {wrong} WRONG')
