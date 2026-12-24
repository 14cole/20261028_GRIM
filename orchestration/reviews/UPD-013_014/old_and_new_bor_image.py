"""Compare the ISAR image of a body solved before UPD-013 with one solved after it. Only the new tag differs."""
import os, sys
sys.path[:0] = [os.environ['TREE']]
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.isar.artifact import build_isar_manifest
from GRIM_Backend.scripting import api
az, f = np.arange(-5., 5.1, .5), np.linspace(9., 11., 21)
look = np.radians(az)[:, None]
values = np.exp(4j * np.pi * f * 1e9 / 299792458. * (.3 * np.cos(look) + .1 * np.sin(look)))[:, None, :, None]


def image(**tags):
    grid = RcsGrid(az, [0.], f, ['VV'], rcs=values, units=dict(azimuth='deg', elevation='deg', frequency='GHz'), extra=tags)
    used = list(range(len(az)))
    result, _ = api.form_isar(grid, azimuth_indices=used, elevation_index=0, polarization_index=0, retain_complex=True,
                              reconstruction='backprojection', aperture_mode='coherent')
    settings = dict(bands=[used], freq_indices_sorted=list(range(len(f))), elev_idx=0, pol_idx=0, freq_hz=f * 1e9, elevation_deg=0.,
                    recon='backprojection', window_name='Hanning', unit_name='m', flip_x=False, flip_y=False, aperture_mode='coherent')
    return build_isar_manifest(grid, settings, result, _), result[0]


old, new = image(), image(polarization_basis='earth V/H')
for name, second in (('old and old', old), ('old and new', new)):
    try:
        print(name, 'compared:', float(np.abs(api.compare_images(old[0], old[1], second[0], second[1])['delta_db']).max()), 'dB')
    except ValueError as error:
        print(name, 'refused:', error)
