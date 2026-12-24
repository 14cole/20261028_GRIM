"""Moved data combined with a CSV copy of itself, or with a body that declares the vehicle frame: where is the point drawn?"""
import os
import numpy as np
from GRIM_Backend.datasets import transforms
from GRIM_Backend.datasets.constants import SENTRI_FAR_FIELD_METADATA
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.io.csv import load_flat_csv, write_flat_csv
from GRIM_Backend.plotting.modes.isar_mode import form_isar

POINT = np.array([.300, .120])
az, f = np.arange(20, 60.01, .5), np.linspace(8, 12, 41)


def point_at(x, y, **extra):
    a = np.radians(az)[:, None]
    field = np.exp(4j * np.pi * f * 1e9 / 299792458. * (x * np.cos(a) + y * np.sin(a)))
    return RcsGrid(az, [0.], f, ['VV'], rcs=field[:, None, :, None], extra=extra,
                   units=dict(azimuth='deg', elevation='deg', frequency='GHz'))


def moved(**extra):
    return transforms.translate_phase_center(point_at(*(POINT + [.1, .05]), **extra), x_m=.1, y_m=.05, z_m=0.)


def through_csv(grid):
    path = os.path.join(os.environ['WORK'], 'moved.csv')
    write_flat_csv(grid, path, include_phase=True)
    return load_flat_csv(path, RcsGrid, None)


def drawn(grid):
    band = form_isar(grid, aperture_mode='coherent', scene_half_extent_m=(.6, .6))[0][0]
    level = np.nan_to_num(np.abs(np.asarray(band['magnitude'])))
    i, j = np.unravel_index(level.argmax(), level.shape)
    axes = np.array([band['image_contract'][name][:2] for name in ('cross_range_basis', 'range_basis')])
    return np.round(np.array([band['x_range'][i], band['y_range'][j]]) @ axes, 2)


timed = moved(time_convention='exp(+jwt)')
body = point_at(*POINT, **{key: SENTRI_FAR_FIELD_METADATA[key] for key in ('phase_reference', 'time_convention') if key in SENTRI_FAR_FIELD_METADATA})
print('right: the point is drawn at [0.3 0.12] in every row')
for name, first, second in (('moved, and itself', moved(), moved()),
                            ('moved, and its CSV copy (no time convention stated)', moved(), through_csv(moved())),
                            ('moved with a time convention, and one without', timed, moved()),
                            ('moved, and a body that declares the vehicle frame', moved(), body)):
    print(f'{name:55s} added: {drawn(first.coherent_add(second))}   other order: {drawn(second.coherent_add(first))}')
