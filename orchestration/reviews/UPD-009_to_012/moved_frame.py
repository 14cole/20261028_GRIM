"""Data without a declared frame, moved with Phase Center and then cropped, wrapped, regridded or saved as CSV: where is the point drawn?"""
import os
import tempfile
import numpy as np
from GRIM_Backend.datasets import transforms
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.isar.geometry import image_axis_labels
from GRIM_Backend.plotting.modes.isar_mode import form_isar
az, f = np.linspace(29, 45, 81), np.linspace(8, 12, 41)
look = np.radians(az)[:, None]
field = np.exp(4j * np.pi / 299792458. * f * 1e9 * (.4 * np.cos(look) + .17 * np.sin(look)))
grid = RcsGrid(az, [0.], f, ['VV'], rcs=field[:, None, :, None], units=dict(azimuth='deg', elevation='deg', frequency='GHz'))
moved = transforms.translate_phase_center(grid, x_m=.1, y_m=.05, z_m=0)
print('the point is at body X 0.300, Y 0.120 after the move')
for name, data in (('moved', moved), ('moved, then cropped', moved.axis_crop(azimuth_min=30, azimuth_max=44)),
                   ('moved, then wrapped', moved.wrap_azimuth('-180_180')), ('moved, then regridded', moved.interpolate_axis('azimuth', np.linspace(29, 45, 161)))):
    band = form_isar(data, aperture_mode='coherent', scene_half_extent_m=(.6, .6))[0][0]
    level = np.nan_to_num(np.abs(np.asarray(band['magnitude'])))
    i, j = np.unravel_index(level.argmax(), level.shape)
    at = np.array([band['x_range'][i], band['y_range'][j]])
    frame = band['image_contract']
    body = at @ np.array([frame['cross_range_basis'][:2], frame['range_basis'][:2]])
    print(f'{name:22s} drawn at cross-range {at[0]:+.3f} m, body X {body[0]:+.3f}, Y {body[1]:+.3f}; axis "{image_axis_labels(band, "m", 0.)[0]}"')
