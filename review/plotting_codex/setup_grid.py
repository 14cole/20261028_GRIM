from reference import C, point, direct, db, k, limits
import numpy as np
import os
import sys
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.plotting.modes import isar_mode as im
from GRIM_Backend.plotting.modes import az_vs_range_mode as ar


def grid(a, f, z=None, el=0., extra=None, ghz=False, rad=False, units=None):
    unit = 'rad' if rad else 'deg'
    u = dict(azimuth=unit, elevation=unit, frequency='GHz' if ghz else 'Hz')
    u.update(units or {})
    data = np.ones((len(a), len(f)), complex) if z is None else np.asarray(z, complex)
    return RcsGrid(np.radians(a) if rad else a, [np.radians(el) if rad else el],
                   f/1e9 if ghz else f, ['HH'], rcs=data[:, None, :, None], units=u, extra=extra)


def form(d, mode='coherent', recon='auto', window='Hanning', half=None, **kwargs):
    b, _ = im.form_isar(d, aperture_mode=mode, reconstruction=recon, retain_complex=True,
                        window=window, scene_half_extent_m=half, **kwargs)
    assert len(b) == 1, len(b)
    return b[0]


def axes(b):
    return b['x_range'], b['y_range']


def peak(b):
    x, y = axes(b)
    z = b['magnitude']
    i, j = np.unravel_index(np.nanargmax(z), z.shape)
    return np.array([x[i], y[j], db(z[i, j])])

from GRIM_Backend.plotting.requests import PlotPlan, PlotRequest


def request(d, mode='az_vs_range', **opts):
    plan = PlotPlan('synthetic', d, (np.arange(len(d.azimuths)), [0], np.arange(len(d.frequencies)), [0]))
    return PlotRequest(mode, d, (plan,), options=dict(window='Hanning', unit_scale=1., **opts))
