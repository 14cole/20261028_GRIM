"""Bistatic null fixture: my solves vs the archived arrays vs an independently written series solution.
usage: python3 -I nullcheck.py MY_RUN.json ARCHIVE_RAW_DIR OUT.json"""
import json, sys, os
import numpy as np
from scipy.special import jv, jvp, hankel2, h2vp
run, raw, out = sys.argv[1:4]
d = json.load(open(run)); c = lambda v: (np.asarray(v)[:, 0]+1j*np.asarray(v)[:, 1]).reshape(-1, 2)
mine, dense = c(d['field_values']), c(d['reference_values'])
theta0 = 27.311329272204684; shifts = np.r_[0., np.geomspace(1.e-7, .02, 34), -np.geomspace(1.e-7, .02, 34)]
angles = np.unique(np.r_[np.arange(0., 360., 1.), theta0+shifts, 360.-theta0-shifts])
def level(f): return 20*np.log10(abs(f)/abs(f).max(axis=0))
def series(ka, eps, mu, phi_deg, terms=60):
    """Circular homogeneous cylinder, plane wave from phi = 0, exp(+jwt) convention; scattered far-field pattern sum_n c_n exp(j n phi).
    Column 0: E parallel to the axis, column 1: H parallel to the axis."""
    n = np.arange(-terms, terms+1); k1 = ka*np.sqrt(eps*mu); phi = np.deg2rad(phi_deg)[:, None]; cols = []
    for p in (mu, eps):          # E-parallel uses mu in the derivative condition, H-parallel uses eps
        eta = np.sqrt(eps*mu)/p
        num = jv(n, ka)*eta*jvp(n, k1) - jvp(n, ka)*jv(n, k1)
        den = h2vp(n, ka)*jv(n, k1) - hankel2(n, ka)*eta*jvp(n, k1)
        cols.append((np.exp(1j*n*phi)*(1j**(-n))*(1j**n)) @ (num/den))
    return np.array(cols).T
res = {}
ka = 2*np.pi*.14*float(d['freq'])*1e9/299792458.; res['ka'] = ka
exact = series(ka, 3.4-.08j, 1., angles)
res['samples'] = int(mine.shape[0]); res['angles_match'] = bool(len(angles) == mine.shape[0])
for name, f in (('my dense LU', dense), ('my compressed', mine)):
    L = level(f); res[name] = dict(min_db=[float(v) for v in L.min(axis=0)], below80=[int(v) for v in (L < -80).sum(axis=0)], below60=[int(v) for v in (L < -60).sum(axis=0)], angle_of_min=[float(angles[i]) for i in L.argmin(axis=0)])
# series: try both channel assignments and both observation conventions (phi and phi+180); report the best match of normalised magnitude patterns
best = None
for swap in (False, True):
    for shift in (0., 180.):
        e = series(ka, 3.4-.08j, 1., angles+shift); e = e[:, ::-1] if swap else e
        ratio = dense/e; scale = np.median(ratio, axis=0); mis = float(np.max(abs(dense-e*scale)/abs(dense).max(axis=0)))
        if best is None or mis < best[0]: best = (mis, swap, shift, e*scale, [complex(s) for s in scale])
mis, swap, shift, e, scale = best; L = level(e)
res['series'] = dict(channels_swapped=swap, observation_shift_deg=shift, complex_scale=[[s.real, s.imag] for s in scale], peak_normalised_difference_from_dense=mis, min_db=[float(v) for v in L.min(axis=0)], below80=[int(v) for v in (L < -80).sum(axis=0)],
    dense_minus_series_at_null=[float(v) for v in (abs(dense-e)/abs(dense).max(axis=0))[level(dense).argmin(axis=0), [0, 1]]])
# criteria for compressed vs dense
peak = abs(dense).max(axis=0); amp = abs(dense)/peak; err = abs(mine-dense)/peak; above = amp >= 1e-4; LIMIT = float(np.sin(np.deg2rad(1e-5)))
with np.errstate(all='ignore'): db = abs(20*np.log10(abs(mine)/abs(dense))); ph = abs(np.degrees(np.angle(mine*np.conj(dense))))
res['compressed_vs_dense'] = dict(field=float(err.max()), complex=float((err/np.maximum(amp, 1e-4)).max()), limit=LIMIT, db_above=float(db[above].max()), phase_above=float(ph[above].max()), db_all=float(db.max()), phase_all=float(ph.max()),
    abs_below_over_peak=float(err[~above].max()), below=int((~above).sum()))
# discretisation: dense vs series through the null
rel = abs(dense-e)/np.maximum(abs(e), 1e-300)
res['discretisation'] = dict(peak_normalised=mis, complex_criterion_value=float((abs(dense-e)/abs(dense).max(axis=0)/np.maximum(amp, 1e-4)).max()), relative_at_deepest=float(rel[level(e).argmin(axis=0)[0], 0]))
for tag in ('null.ref', 'null.b-s', 'null.c-s'):
    p = os.path.join(raw, tag+'.npy')
    if os.path.exists(p):
        a = np.load(p, allow_pickle=False); L = level(a)
        res['archive '+tag] = dict(shape=list(a.shape), min_db=[float(v) for v in L.min(axis=0)], below80=int((L < -80).sum()), max_abs_difference_from_my_dense_over_peak=float((abs(a-dense)/peak).max()) if a.shape == dense.shape else None)
json.dump(res, open(out, 'w'), indent=1); print(json.dumps(res, indent=1))
