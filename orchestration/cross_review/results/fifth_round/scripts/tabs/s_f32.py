"""Does GRIM itself keep 32-bit axes? Load of files and what the axis type is."""
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from kit import *
az = np.arange(345.35, 348, .01135).round(2).astype(np.float32); f = np.linspace(9, 11, 11).astype(np.float32)
d = grid(az, 0., f, np.ones((len(az), 11), complex)); print('axis types', d.azimuths.dtype, d.frequencies.dtype, float(d.azimuths[1]))
d.save('tmp/x.grim'); e = RcsGrid.load('tmp/x.grim'); print('after saving and loading', e.azimuths.dtype, float(e.azimuths[1]))
