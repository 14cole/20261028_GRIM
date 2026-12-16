"""Variant of the support-aware proposal without the 'fewer active rows than columns' exclusion (in memory). usage: syn5.py PATCHED_GHOST_ROOT OUT.json"""
import json, sys, warnings
import numpy as np
root, out = sys.argv[1:3]; sys.path.insert(0, root)
from ghost_backend.linalg import sweep
from ghost_backend.linalg.dense import DenseFactor
rng = np.random.default_rng(11)
def cplx(*s): return rng.normal(size=s) + 1j*rng.normal(size=s)
def waves(n, count, rows, phase=0., terms=5):
    b = np.zeros((n, count), complex); m = int(rows.sum()); t = np.linspace(0, 1, m)[:, None]; s = phase + np.linspace(0, 1, count)[None, :]
    b[rows] = sum(np.exp(1j*(j+1)*(3*t*np.cos(2*np.pi*s)+2*t**2*np.sin(2*np.pi*s)))/(j+1)**2 for j in range(terms)); return b
def no_exclusion(value, threshold, rank_limit, evidence, checkpoint):
    if rank_limit <= 0: return None, None
    active = np.any(value, axis=1); rows = int(np.count_nonzero(active))
    if rows == len(value) or rows == 0: return sweep._sweep_qr(value, threshold, rank_limit, evidence, checkpoint)
    evidence['support_qr_attempts'] = evidence.get('support_qr_attempts', 0) + 1
    small, coefficients = sweep._sweep_qr(value[active], threshold, rank_limit, evidence, checkpoint)
    if small is None: return None, None
    q = np.zeros((len(value), small.shape[1]), dtype=small.dtype, order='F'); q[active] = small; return q, coefficients
patched = sweep._support_qr; res = {}; warnings.simplefilter('ignore'); n = 1000
def system(scale):
    u, _ = np.linalg.qr(cplx(n, n)); v, _ = np.linalg.qr(cplx(n, n)); return ((u*np.logspace(0, -2, n)) @ v.conj().T)*scale[:, None]
cases = {}
for m, c, terms in ((100, 144, 2), (100, 256, 2), (40, 144, 9), (3, 144, 1), (1, 64, 1), (100, 144, 9)):
    rows = np.zeros(n, bool); rows[n-m:] = True; cases['%d active rows, %d columns, %d terms' % (m, c, terms)] = (system(np.where(rows, 1., 1e-8)), [waves(n, c, rows, p, terms) for p in (0, .3)])
for name, (a, blocks) in cases.items():
    row = {}
    for variant, fn in (('flag off', None), ('patch as written', patched), ('no exclusion', no_exclusion)):
        f = DenseFactor(a.copy()); f.support_qr = fn is not None; state = sweep.SweepBasis(256)
        if fn is not None: sweep._support_qr = fn
        worst = 0.
        try:
            for b in blocks:
                x = sweep.solve(f, b, state, 'on'); worst = max(worst, float(f.backward_errors_by_column(x, b, b - a @ x)[1].max()))
            ev = f.event.get('sweep_compression', {}); row[variant] = dict(equilibrated=worst, accepted=ev.get('accepted_batches'), fallback_columns=ev.get('fallback_columns'), solved=ev.get('solved_columns'), input=ev.get('input_columns'))
        except Exception as exc: row[variant] = dict(error='%s: %s' % (type(exc).__name__, exc))
        finally: sweep._support_qr = patched
    res[name] = row; print(name); [print('   %-17s' % k, v) for k, v in row.items()]
json.dump(res, open(out, 'w'), indent=1)
