import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.plotting import sweep_analysis as sw
ax = np.arange(0, 361.); g = RcsGrid(ax, [0.], [10.], ['VV'], np.ones((361, 1, 1, 1), complex), units=dict(azimuth='deg', elevation='deg', frequency='GHz')); print(sw.sector_text(g, [*range(11), 360]), '|', sw.sector_text(g, [*range(350, 361), *range(11)]))
