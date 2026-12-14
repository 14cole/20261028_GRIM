"""Property tests of the PR 60 projection comparison on synthetic lists (product functions, no solver).
usage: proj60.py ROOT OUT.json
 1. false rejections of legitimate recompressions: size, rank decay, tolerance down to rounding, scale dynamic range, ill-conditioned skeleton fits
 2. detection probability against the size of an injected change, by kind, compared with the prediction
 3. equal-and-opposite pairs: continuous phases against a four-phase alphabet
"""
import sys, json, math
import numpy as np
root, out = sys.argv[1:3]; sys.path.insert(0, root)
import ghost_backend.compressed.hmatrix as hm
rng = np.random.default_rng(60)
def cplx(*shape): return rng.standard_normal(shape) + 1j*rng.standard_normal(shape)
def make(m, w, decay, cond):
    """Transposed fit of a scaled list: basis (w x r) holds skeleton columns, coeff (r x m) the interpolation; cond inflates the coefficients"""
    r = min(m, w, int(rng.integers(4, 60)))
    q1, _ = np.linalg.qr(cplx(w, r)); q2, _ = np.linalg.qr(cplx(m, r)); s = decay**np.arange(r)
    target = (q1*s) @ q2.conj().T                        # the scaled, transposed list (w x m)
    mix = cplx(r, r); uu, ss, vv = np.linalg.svd(mix); mix = (uu*np.geomspace(1., 1./cond, r)) @ vv     # ill-conditioned change of basis
    basis = (q1*s) @ mix; coeff = np.linalg.solve(mix, q2.conj().T)
    return basis, coeff, float(np.linalg.norm(s))
def assembled(basis, coeff, tol, rows, cols):
    vt, ut = hm.recompress(basis, coeff, tol)
    u = np.ascontiguousarray(ut.T); v = np.ascontiguousarray(vt.T); u /= rows[:, None]; v /= cols[None, :]
    return u, v
def check(u, v, vector, expected, rows, cols, tol):
    row = hm.BlockRow(0, 0, len(u), [(0, v.shape[1])], u, v, 1)
    try: hm._verify_list_action(row, vector, expected, (rows, cols), tol); return False
    except hm.HMatrixRejected: return True
def unit(m): return np.exp(2j*np.pi*rng.random(m))/math.sqrt(m)
report = {}
# ---- 1. clean lists ----
clean = []
for reltol in (1e-6, 1e-10, 1e-12, 1e-13, 1e-14, 1e-15, 1e-16):
    for cond in (1., 1e4, 1e8, 1e12):
        for dyn in (1., 1e3, 1e6, 1e12):
            rejected = trials = 0; worst = 0.
            for _ in range(60):
                m = int(rng.integers(8, 700)); w = int(rng.integers(8, 1500)); basis, coeff, norm = make(m, w, float(rng.choice([.3, .6, .85])), cond)
                rows = np.exp(rng.uniform(0, math.log(dyn), m)) if dyn > 1 else np.ones(m); cols = np.exp(rng.uniform(-math.log(dyn), 0, w)) if dyn > 1 else np.ones(w)
                tol = reltol*norm; vector = unit(m); expected = basis @ (coeff @ vector)
                u, v = assembled(basis, coeff, tol, rows, cols)
                left = vector*rows; action = ((left @ u) @ v)*cols
                bound = tol + 32*np.finfo(float).eps*max(m, u.shape[1], 1)*np.linalg.norm(expected)
                worst = max(worst, float(np.linalg.norm(action-expected)/bound)); trials += 1; rejected += check(u, v, vector, expected, rows, cols, tol)
            clean.append(dict(reltol=reltol, skeleton_condition=cond, scale_range=dyn, trials=trials, rejected=rejected, worst_ratio=worst))
report['clean'] = clean
# zero rank and tiny lists
z = []
for m, w in ((1, 1), (1, 40), (40, 1), (3, 3), (200, 2)):
    basis, coeff, norm = make(m, w, .5, 1.); vector = unit(m); expected = basis @ (coeff @ vector)
    for tol in (10*norm, norm*1e-13):
        u, v = assembled(basis, coeff, tol, np.ones(m), np.ones(w)); z.append(dict(m=m, w=w, rank=int(u.shape[1]), tol_over_norm=tol/norm, rejected=bool(check(u, v, vector, expected, np.ones(m), np.ones(w), tol))))
report['small'] = z
# ---- 2. detection probability ----
det = []
for kind in ('entry', 'pair', 'row', 'col', 'rank1', 'multi8'):
    for factor in (.1, .5, 1., 2., 5., 20., 100., 1e3, 1e4):     # Frobenius norm of the scaled change over the truncation allowance
        hits = trials = 0; pred = 0.
        for _ in range(400):
            m = int(rng.integers(40, 700)); w = int(rng.integers(40, 1500)); basis, coeff, norm = make(m, w, .6, 1.); tol = 1e-12*norm
            rows = np.ones(m); cols = np.ones(w); vector = unit(m); expected = basis @ (coeff @ vector); u, v = assembled(basis, coeff, tol, rows, cols)
            a = np.zeros(m, complex); b = np.zeros(w, complex); i, i2 = rng.choice(m, 2, replace=False); j = int(rng.integers(w))
            if kind == 'entry': a[i] = 1; b[j] = 1
            elif kind == 'pair': a[i] = 1; a[i2] = -1; b[j] = 1
            elif kind == 'row': a[i] = 1; b = np.exp(2j*np.pi*rng.random(w))
            elif kind == 'col': a = np.exp(2j*np.pi*rng.random(m)); b[j] = 1
            elif kind == 'rank1': a = np.exp(2j*np.pi*rng.random(m)); b = np.exp(2j*np.pi*rng.random(w))
            elif kind == 'multi8':
                e = np.zeros((m, w), complex); e[rng.integers(m, size=8), rng.integers(w, size=8)] = np.exp(2j*np.pi*rng.random(8))
                uu, ss, vv = np.linalg.svd(e, full_matrices=False); a = uu[:, :8]*ss[:8]; b = vv[:8]
            a = np.atleast_2d(a.T).T if a.ndim == 1 else a; b = np.atleast_2d(b)
            e_norm = np.linalg.norm(a @ b) if a.shape[1] > 1 else np.linalg.norm(a)*np.linalg.norm(b)
            a = a*(factor*tol/e_norm)
            u2 = np.ascontiguousarray(np.column_stack((u, a))); v2 = np.ascontiguousarray(np.vstack((v, b)))
            hits += check(u2, v2, vector, expected, rows, cols, tol); trials += 1
        det.append(dict(kind=kind, change_over_allowance=factor, trials=trials, detected=hits))
report['detection'] = det
# ---- 3. equal and opposite pairs, continuous against four phases ----
pairs = {}
for name in ('continuous', 'four'):
    hits = 0; n = 4096
    for _ in range(n):
        m = int(rng.integers(8, 400)); w = 30
        vector = (np.exp(2j*np.pi*rng.random(m)) if name == 'continuous' else 1j**rng.integers(0, 4, m))/math.sqrt(m)
        i, i2 = rng.choice(m, 2, replace=False); a = np.zeros((m, 1), complex); a[i] = 1e-4; a[i2] = -1e-4; b = np.zeros((1, w), complex); b[0, 3] = 1
        row = hm.BlockRow(0, 0, m, [(0, w)], a, b, 1)
        try: hm._verify_list_action(row, vector, np.zeros(w), (np.ones(m), np.ones(w)), 1e-12)
        except hm.HMatrixRejected: hits += 1
    pairs[name] = dict(trials=n, detected=hits)
report['pairs'] = pairs
open(out, 'w').write(json.dumps(report, indent=1))
bad = [c for c in clean if c['rejected']]
print('clean combos', len(clean), 'with rejections', len(bad)); [print(' ', c) for c in bad[:40]]
print('worst clean ratio without rejection', max(c['worst_ratio'] for c in clean if not c['rejected']) if any(not c['rejected'] for c in clean) else None)
print(z)
for d in det: print(d)
print(pairs)
