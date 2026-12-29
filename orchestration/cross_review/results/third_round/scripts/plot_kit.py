"""My own kit: exact point sums, images, cuts."""
import os, sys, time
W = __import__('os').getcwd()
os.environ['TMPDIR'] = W + '/tmp'
import tempfile; tempfile.tempdir = W + '/tmp'
import numpy as np
C0 = 299792458.0
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.plotting.modes import isar_mode
from GRIM_Backend.isar import masking, support

def field(pts, az, f_ghz, el=0.0, sign=-1):
    """sum A exp(sign*2jk cos(el)(x sin a + y cos a)), pts = (x, y, dBsm, phase); amplitude sqrt(sigma)."""
    a = np.radians(np.asarray(az, float))[:, None]; k = 2*np.pi*np.asarray(f_ghz, float)*1e9/C0
    out = np.zeros((len(az), len(k)), complex)
    for x, y, db, ph in pts:
        out += 10**(db/20)*np.exp(1j*ph)*np.exp(sign*2j*k*np.cos(np.radians(el))*(x*np.sin(a)+y*np.cos(a)))
    return out

def grid(az, f, V, units=None, extra=None, el=0., pol='VV', dtype=np.complex128):
    u = dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm')
    if units: u.update(units)
    V = np.asarray(V)
    if V.ndim == 2: V = V[:, None, :, None]
    return RcsGrid(np.asarray(az), np.atleast_1d(np.asarray(el, float)), np.asarray(f), [pol], rcs=V.astype(dtype), units=u, extra=dict(extra or {}))

def image(ds, **kw):
    bands, sec = isar_mode.form_isar(ds, **kw)
    return bands

def level_at(band, x, y, r=0.05):
    X, Y = np.asarray(band['x_range']), np.asarray(band['y_range'])
    ix = np.flatnonzero(abs(X-x) <= r); iy = np.flatnonzero(abs(Y-y) <= r)
    if not len(ix) or not len(iy): return np.nan, np.nan, np.nan
    m = np.asarray(band['magnitude'])[np.ix_(ix, iy)]
    if not np.isfinite(m).any(): return np.nan, np.nan, np.nan
    i, j = np.unravel_index(np.nanargmax(m), m.shape)
    return 20*np.log10(max(m[i, j], 1e-30)), X[ix[i]], Y[iy[j]]

def box(x, y, hx, hy=None):
    hy = hx if hy is None else hy
    return [(x-hx, y-hy), (x+hx, y-hy), (x+hx, y+hy), (x-hx, y+hy)]

def cut(ds, vertices, **kw):
    """Include and Exclude datasets of a Mask Cut on the first image."""
    bands = image(ds, retain_complex=True, **kw)
    src = masking.image_from_band(bands[0], dict(dataset=ds, pol_idx=0, unit_name='m'))
    res = masking.comparison_cuts(src, vertices, name='c')
    return bands, src, res[0][1], res[1][1]

def db(v): return 20*np.log10(np.maximum(abs(v), 1e-30))
def rms_db(v): v = np.asarray(v); v = v[np.isfinite(v)]; return 10*np.log10(max(np.mean(abs(v)**2), 1e-60))
def samples(ds): return np.asarray(ds.rcs_slice(np.ix_(range(len(ds.azimuths)), [0], range(len(ds.frequencies)), [0])))[:, 0, :, 0]
