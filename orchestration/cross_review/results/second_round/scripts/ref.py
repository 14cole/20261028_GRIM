"""My own reference: small dipoles, exact far field, exp(+jwt), F with sigma = 4 pi |F|^2.
Nothing here comes from GRIM. Axes are those of the mesh, +z up, azimuth from +x to +y."""
import json, struct
import numpy as np
C0 = 299792458.0

def looks(az, el):
    a, e = np.meshgrid(np.radians(az), np.radians(el), indexing='ij')
    d = np.stack([np.cos(e)*np.cos(a), np.cos(e)*np.sin(a), np.sin(e)], -1)
    v = np.stack([np.sin(e)*np.cos(a), np.sin(e)*np.sin(a), -np.cos(e)], -1)      # V down (theta-hat)
    h = np.stack([-np.sin(a), np.cos(a), 0*a], -1)
    return d, v, h

def dipoles(places, tensors, az, el, freqs, lit=None):
    """(az, el, f, [VV, HH, VH, HV]) of point dipoles at places (n,3) m with symmetric tensors (n,3,3) in m^3"""
    d, v, h = looks(az, el)
    out = np.zeros(d.shape[:2] + (len(freqs), 4), complex)
    for fi, f in enumerate(freqs):
        k = 2*np.pi*f*1e9/C0
        for r, P in zip(places, tensors):
            ph = k*k*np.exp(2j*k*(d @ r))
            if lit is not None: ph = ph*lit
            pv, ph_ = v @ P, h @ P
            out[..., fi, 0] += ph*np.sum(pv*v, -1)
            out[..., fi, 1] += ph*np.sum(ph_*h, -1)
            out[..., fi, 2] += ph*np.sum(pv*h, -1)
            out[..., fi, 3] += ph*np.sum(ph_*v, -1)
    return out

def write(path, az, el, freqs, field, pols=('VV', 'HH', 'VH', 'HV'), quantity='sigma_3d', **extra):
    """A plain .grim with power and phase in double precision and the raw amplitude"""
    order = [('VV', 'HH', 'VH', 'HV').index(p) for p in pols] if quantity == 'sigma_3d' else range(len(pols))
    amp = field[..., list(order)]
    scale = np.sqrt(4*np.pi) if quantity == 'sigma_3d' else (1/(2*np.sqrt(2*np.pi*np.asarray(freqs, float)*1e9/C0)))[None, None, :, None]
    units = {"azimuth": "deg", "elevation": "deg", "frequency": "GHz", "rcs_log_unit": "dBsm" if quantity == 'sigma_3d' else 'dBke',
             "rcs_linear_quantity": quantity}
    if 'units' in extra: units.update(extra.pop('units'))
    data = dict(azimuths=np.asarray(az, float), elevations=np.asarray(el, float), frequencies=np.asarray(freqs, float),
                polarizations=np.array(pols), rcs_power=np.abs(amp*scale)**2, rcs_phase=np.angle(amp),
                rcs_amp_real=amp.real, rcs_amp_imag=amp.imag, units=json.dumps(units), rcs_domain='power_phase', power_domain='linear_rcs')
    data.update({k: np.asarray(v) for k, v in extra.items()})
    with open(path, 'wb') as s: np.savez(s, **data)

def read(path):
    """az, el, f, pols, complex F of a result"""
    with np.load(path, allow_pickle=False) as a:
        pols = [str(p) for p in a['polarizations']]
        if 'rcs_complex' in a.files:
            F = np.array(a['rcs_complex'])
            if str(a['storage_domain']) == 'physical': F = F/np.sqrt(4*np.pi)
        elif 'rcs_amp_real' in a.files: F = a['rcs_amp_real'] + 1j*a['rcs_amp_imag']
        else: F = np.sqrt(a['rcs_power']/(4*np.pi))*np.exp(1j*a['rcs_phase'])
        return a['azimuths'], a['elevations'], a['frequencies'], pols, F

def stl(path, triangles):
    t = np.asarray(triangles, float)
    with open(path, 'wb') as s:
        s.write(b'\0'*80 + struct.pack('<I', len(t)))
        for q in t:
            n = np.cross(q[1]-q[0], q[2]-q[0]); n = n/max(np.linalg.norm(n), 1e-300)
            s.write(struct.pack('<12fH', *n, *q.ravel(), 0))

def facet(path, triangles):
    """ASCII facet with full double precision"""
    t = np.asarray(triangles, float).reshape(-1, 3)
    u, inv = np.unique(np.round(t, 12), axis=0, return_inverse=True); inv = inv.reshape(-1, 3)
    with open(path, 'w') as s:
        s.write(f"{len(u)} {len(inv)}\n")
        for i, p in enumerate(u, 1): s.write(f"{i} {p[0]:.15g} {p[1]:.15g} {p[2]:.15g}\n")
        for i, q in enumerate(inv, 1): s.write(f"{i} {q[0]+1} {q[1]+1} {q[2]+1}\n")

def box(sx, sy, sz, n=1):
    """Outward triangles of a box with its middle at 0"""
    out = []
    for ax in range(3):
        for s in (-1, 1):
            b, c = (ax+1) % 3, (ax+2) % 3
            L = (sx, sy, sz)
            for i in range(n):
                for j in range(n):
                    q = []
                    for (u, w) in ((i, j), (i+1, j), (i+1, j+1), (i, j+1)):
                        p = np.zeros(3); p[ax] = s*L[ax]/2; p[b] = (u/n-.5)*L[b]; p[c] = (w/n-.5)*L[c]; q.append(p)
                    if s < 0: q = q[::-1]
                    out += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
    return np.array(out)

def rot(axis, deg):
    axis = np.asarray(axis, float)/np.linalg.norm(axis); a = np.radians(deg)
    K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + np.sin(a)*K + (1-np.cos(a))*K@K

SCALE = dict(inches=.0254, millimeters=1e-3, meters=1., feet=.3048, cm=.01)

# ---- lines: a metal wire of radius a beside the line, exact 2-D series, my own expansion along the line
from scipy.special import jv, hankel2, jvp, h2vp
def B2(freq, a, r0, phi, pol):
    """u_s = (j/4) B H0(2)(k rho) of a metal circle of radius a at r0 = (x, y), seen from phi (radians); freq may be an array like phi"""
    k = 2*np.pi*np.asarray(freq, float)*1e9/C0
    n = np.arange(-14, 15)
    x = np.multiply.outer(k*a, np.ones(len(n)))
    s = np.sum((-1.)**n*(jv(n, x)/hankel2(n, x) if pol == 'TM' else jvp(n, x)/h2vp(n, x)), -1)
    return 4j*s*np.exp(2j*k*(r0[0]*np.cos(phi) + r0[1]*np.sin(phi)))

def line_field(pieces, az, el, freqs, B, slant=True, turn=0.):
    """pieces: (start, end, outward) in m; B(freq, phi, pol). (az, el, f, [VV, HH, VH, HV]); all of a piece is lit or not"""
    d, v, h = looks(np.asarray(az, float)-turn, el)
    out = np.zeros(d.shape[:2] + (len(freqs), 4), complex)
    for p, q, n in pieces:
        L = np.linalg.norm(q-p); t = (q-p)/L; n = n - (n @ t)*t; n = n/np.linalg.norm(n); b = np.cross(t, n)
        up, side, along = d @ n, d @ b, d @ t
        lit = up > 1e-9; cos = np.hypot(up, side); phi = np.arctan2(up, side)
        tm = t - along[..., None]*d; tm /= np.maximum(np.linalg.norm(tm, axis=-1), 1e-12)[..., None]
        te = np.cross(tm, d)
        for fi, f in enumerate(freqs):
            k = 2*np.pi*f*1e9/C0
            way = np.exp(2j*k*(d @ ((p+q)/2)))*L*np.sinc(2*k*along*L/2/np.pi)
            seen = np.where(lit, f*cos if slant else f, f)
            m, e = -B(seen, phi, 'TM')/(4*np.pi)*way*lit, B(seen, phi, 'TE')/(4*np.pi)*way*lit
            for c, (x, y) in enumerate(((v, v), (h, h), (v, h), (h, v))):
                out[..., fi, c] += m*np.sum(tm*x, -1)*np.sum(tm*y, -1) + e*np.sum(te*x, -1)*np.sum(te*y, -1)
    return out

def write2(path, phi, freqs, B, **extra):
    f, p = np.meshgrid(freqs, np.radians(phi))
    F = np.stack([B(f, p, 'TE'), B(f, p, 'TM')], -1)[:, None]
    write(path, phi, [0.], freqs, F, pols=('VV', 'HH'), quantity='sigma_2d', **extra)

# the same exact series, with its coefficients from a dense table: fast for many looks
_X = np.linspace(1e-9, .5, 200001); _N = np.arange(0, 6)
_T = {'TM': [jv(n, _X)/hankel2(n, _X) for n in _N], 'TE': [jvp(n, _X)/h2vp(n, _X) for n in _N]}
def B2fast(freq, a, r0, phi, pol):
    k = 2*np.pi*np.asarray(freq, float)*1e9/C0; x = np.broadcast_to(k*a, np.broadcast(k, phi).shape)
    s = 0
    for n in _N:
        t = _T[pol][n]; s = s + (1 if n == 0 else 2)*(-1.)**n*(np.interp(x, _X, t.real) + 1j*np.interp(x, _X, t.imag))
    return 4j*s*np.exp(2j*k*(r0[0]*np.cos(phi) + r0[1]*np.sin(phi)))
