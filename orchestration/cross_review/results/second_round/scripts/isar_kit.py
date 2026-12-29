import sys, os, numpy as np
C0 = 299792458.0
def grid(az, el, f_ghz, F, pols=('VV',), units=None, extra=None, sigma=True, dtype=np.complex128):
    """F far field amplitude, sigma=4 pi |F|^2; V = sqrt(4 pi) F."""
    from GRIM_Backend.datasets.grid import RcsGrid
    F = np.asarray(F)
    if F.ndim == 2: F = F[:, None, :, None]
    u = dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm')
    if units: u.update(units)
    return RcsGrid(np.asarray(az, float), np.atleast_1d(np.asarray(el, float)), np.asarray(f_ghz, float), list(pols),
                   rcs=(np.sqrt(4*np.pi) * F).astype(dtype), units=u, extra=dict(extra or {}))
def field_canon(pts, az, f_ghz, el=0.):
    """S = sum A exp(-j 2k cos(el) (x sin b + y cos b)); pts = (x, y, sigma_dbsm, phase)."""
    a = np.radians(np.asarray(az, float))[:, None]; k = 2*np.pi*np.asarray(f_ghz)*1e9/C0
    out = np.zeros((len(az), len(k)), complex)
    for x, y, db, ph in pts:
        A = np.sqrt(10**(db/10)/(4*np.pi)) * np.exp(1j*ph)
        out += A*np.exp(-2j*k*np.cos(np.radians(el))*(x*np.sin(a) + y*np.cos(a)))
    return out
def field_vehicle(pts, az, f_ghz, el=0.):
    """S = sum A exp(+j 2k (d.r)), d = direction toward the radar; pts = (X, Y, sigma_dbsm, phase[, Z])."""
    a = np.radians(np.asarray(az, float))[:, None]; k = 2*np.pi*np.asarray(f_ghz)*1e9/C0; e = np.radians(el)
    out = np.zeros((len(az), len(k)), complex)
    for p in pts:
        X, Y, db, ph = p[:4]; Z = p[4] if len(p) > 4 else 0.
        A = np.sqrt(10**(db/10)/(4*np.pi)) * np.exp(1j*ph)
        out += A*np.exp(2j*k*(np.cos(e)*(X*np.cos(a) + Y*np.sin(a)) + Z*np.sin(e)))
    return out
VEH = dict(phase_reference='drawing origin (0,0,0), exp(+jwt), monostatic exp(+2jk d.r)', time_convention='exp(+jwt)')
def peak(band, x, y, r):
    """Largest level (dB) within r of (x, y) and its place."""
    X, Y = np.asarray(band['x_range']), np.asarray(band['y_range'])
    ix = np.flatnonzero(abs(X-x) <= r); iy = np.flatnonzero(abs(Y-y) <= r)
    if not len(ix) or not len(iy): return np.nan, np.nan, np.nan
    m = np.asarray(band['magnitude'])[np.ix_(ix, iy)]
    if not np.isfinite(m).any(): return np.nan, np.nan, np.nan
    i, j = np.unravel_index(np.nanargmax(m), m.shape)
    return 20*np.log10(m[i, j]), X[ix[i]], Y[iy[j]]
