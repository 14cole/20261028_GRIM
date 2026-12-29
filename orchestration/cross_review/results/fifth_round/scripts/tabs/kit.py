import numpy as np
C0 = 299792458.0
def grid(az, el, f_ghz, F, units=None, extra=None, dtype=np.complex128):
    from GRIM_Backend.datasets.grid import RcsGrid
    F = np.asarray(F)
    if F.ndim == 2: F = F[:, None, :, None]
    u = dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm')
    if units: u.update(units)
    e = dict(time_convention='exp(+jwt)')
    if extra is not None: e = dict(extra)
    return RcsGrid(np.asarray(az), np.atleast_1d(np.asarray(el, float)), np.asarray(f_ghz), ['VV'],
                   rcs=F.astype(dtype), units=u, extra=e)
def field(pts, az, f_ghz, el=0.):
    """points (x cross-range, y range, sigma dBsm); S = sum sqrt(sigma) exp(-j 2k cos(el)(x sin a + y cos a)) -- GRIM's canonical image frame."""
    a = np.radians(np.asarray(az, float))[:, None]; k = 2*np.pi*np.asarray(f_ghz, float)*1e9/C0
    out = np.zeros((len(a), len(k)), complex)
    for x, y, db in pts:
        out += 10**(db/20)*np.exp(-2j*k*np.cos(np.radians(el))*(x*np.sin(a) + y*np.cos(a)))
    return out
def level(band, x, y, r):
    X, Y = np.asarray(band['x_range']), np.asarray(band['y_range'])
    ix = np.flatnonzero(abs(X-x) <= r); iy = np.flatnonzero(abs(Y-y) <= r)
    if not len(ix) or not len(iy): return np.nan, np.nan, np.nan
    m = np.asarray(band['magnitude'])[np.ix_(ix, iy)]
    if not np.isfinite(m).any(): return np.nan, np.nan, np.nan
    i, j = np.unravel_index(np.nanargmax(m), m.shape)
    return 20*np.log10(m[i, j]), X[ix[i]], Y[iy[j]]
def highest_elsewhere(band, places, r, ry=None):
    """largest level inside the supported area away from the true targets"""
    from GRIM_Backend.isar.support import is_supported
    ry = r if ry is None else ry
    X, Y = np.asarray(band['x_range']), np.asarray(band['y_range']); m = np.array(band['magnitude'], float)
    area = band.get('supported_area')
    if area: m[~is_supported(X, Y, area['limits'], area['sector_degrees'])] = np.nan
    for x, y in places:
        m[np.ix_(abs(X-x) <= r, abs(Y-y) <= ry)] = np.nan
    i, j = np.unravel_index(np.nanargmax(m), m.shape)
    return 20*np.log10(m[i, j]), X[i], Y[j]
def image(d, **kw):
    from GRIM_Backend.plotting.modes.isar_mode import form_isar
    kw.setdefault('reconstruction', 'auto'); kw.setdefault('aperture_mode', 'auto'); kw.setdefault('window', 'Hanning')
    b, s = form_isar(d, **kw)
    return b
