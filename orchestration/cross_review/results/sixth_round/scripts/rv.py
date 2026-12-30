"""Helpers of the sixth review: data of point targets by the plain formula, images from GRIM, and my own measures."""
import os, sys, time, warnings
warnings.simplefilter('ignore')
import numpy as np
C0 = 299_792_458.0


def field(az_deg, f_hz, points, el=0.0):
    a = np.deg2rad(np.asarray(az_deg, float))[:, None]
    c = np.cos(np.deg2rad(el))
    f = np.asarray(f_hz, float)[None, :]
    return sum(s * np.exp(-4j * np.pi / C0 * f * c * (x * np.sin(a) + y * np.cos(a))) for x, y, s in points)


def grid(az, f, samples, units=None, el=0.0, dtype=None, extra=None, pols=('VV',)):
    from GRIM_Backend.datasets.grid import RcsGrid
    u = dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm')
    u.update(units or {})
    z = samples[:, None, :, None]
    if dtype is not None:
        z = z.astype(dtype)
    return RcsGrid(az, [el], f, list(pols), z, units=u, extra=dict(time_convention='exp(+jwt)', **(extra or {})))


def isar(g, n=None, m=None, **options):
    from GRIM_Backend.plotting.modes.isar_mode import form_isar
    n = range(len(g.azimuths)) if n is None else n
    m = range(len(g.frequencies)) if m is None else m
    o = dict(azimuth_indices=n, frequency_indices=m, reconstruction='auto', aperture_mode='auto', window='Hanning')
    o.update(options)
    return form_isar(g, **o)[0]


def shown(band):
    from GRIM_Backend.isar.geometry import blank_unsupported
    m = np.array(band['magnitude'], float)
    return blank_unsupported(band, m)


def db(v):
    return 20 * np.log10(max(float(v), 1e-9)) if np.isfinite(v) else np.nan


def place(band, at):
    """Where the body place (x, y) of the image frame at azimuth 0 lies in this image."""
    con = band['image_contract']
    return float(np.dot(at, con['cross_range_basis'][:2])), float(np.dot(at, con['range_basis'][:2]))


def level_at(band, at, radius, m=None):
    """Highest level (dB) within ``radius`` of the place, nan if blank or outside, and the distance of that peak."""
    m = shown(band) if m is None else m
    x, y = np.asarray(band['x_range'], float), np.asarray(band['y_range'], float)
    px, py = place(band, at)
    d = np.hypot((x - px)[:, None], (y - py)[None])
    near = d <= max(radius, 1.01 * max(x[1] - x[0], y[1] - y[0]))
    v = np.where(near, m, np.nan)
    if not np.isfinite(v).any():
        return np.nan, np.nan
    i = np.nanargmax(v)
    return db(v.flat[i]), float(d.flat[i])


def false_return(band, places, cell, m=None):
    """Highest level (dB) away from all places, and where."""
    m = shown(band) if m is None else m
    x, y = np.asarray(band['x_range'], float), np.asarray(band['y_range'], float)
    away = np.ones(m.shape, bool)
    for at in places:
        px, py = place(band, at)
        away &= (((x - px) / cell[0])[:, None] ** 2 + ((y - py) / cell[1])[None] ** 2) > 1
    v = np.where(away, m, np.nan)
    if not np.isfinite(v).any():
        return np.nan, (np.nan, np.nan)
    i = np.unravel_index(np.nanargmax(v), v.shape)
    return db(v[i]), (float(x[i[0]]), float(y[i[1]]))


def tree():
    import GRIM_Backend
    return os.path.basename(os.path.dirname(list(GRIM_Backend.__path__)[0]))
