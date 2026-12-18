"""Output-level frequency interpolation (research only). Input: a finely sampled solved sweep amp[f, angle, pol].
Keep every m-th frequency as 'solved', rebuild the others, compare with the solved truth.
 methods: spline  = cubic spline of the complex amplitude, each angle separately
          aaa     = vector-valued rational (AAA, common poles for all angles and both polarisations) on the uniform subset
          aaa_ad  = adaptive: greedy choice of which frequencies to solve (uses only already 'solved' samples + the
                    disagreement between two successive rational fits as error indicator; the truth is used for scoring only)
usage: fint.py NPZ OUT.json [extent_m]"""
import json, sys, numpy as np
from scipy.interpolate import CubicSpline
d = np.load(sys.argv[1], allow_pickle=True); A = d['amp']; f = d['freq'].astype(float); nf = len(f); F = A.reshape(nf, -1)
ext = float(sys.argv[3]) if len(sys.argv) > 3 else None
def vaaa(z, Y, tol=1e-9, mmax=None):
    """Set-valued AAA: Y[n, c]; returns evaluator."""
    z = np.asarray(z, float); n = len(z); mmax = mmax or n-1; mask = np.ones(n, bool); R = np.tile(Y.mean(axis=0), (n, 1)); sup = []; scale = np.max(abs(Y))
    w = None
    for _ in range(mmax):
        err = np.max(abs(Y-R), axis=1); err[~mask] = -1; j = int(np.argmax(err))
        if err[j] <= tol*scale: break
        sup.append(j); mask[j] = False
        if mask.sum() == 0: break
        zs = z[sup]; C = 1./(z[mask][:, None]-zs[None, :])                       # [n_rest, m]
        # Loewner blocks for every column, stacked
        L = np.concatenate([(Y[mask][:, c][:, None]-Y[sup][:, c][None, :])*C for c in range(Y.shape[1])], axis=0) if Y.shape[1] <= 16 else None
        if L is None:
            # many columns: random sketch of the columns keeps the stacked matrix small
            rng = np.random.default_rng(0); G = (rng.standard_normal((Y.shape[1], 16))+1j*rng.standard_normal((Y.shape[1], 16))); Ys = Y@G
            L = np.concatenate([(Ys[mask][:, c][:, None]-Ys[sup][:, c][None, :])*C for c in range(16)], axis=0)
        w = np.linalg.svd(L, full_matrices=False)[2][-1].conj()
        R = Y.copy(); R[mask] = (C@(w[:, None]*Y[sup]))/(C@w)[:, None]
    zs = z[sup]; Ysup = Y[sup]
    def ev(x):
        x = np.atleast_1d(np.asarray(x, float)); out = np.empty((len(x), Y.shape[1]), complex)
        for i, xv in enumerate(x):
            dz = xv-zs; hit = np.where(abs(dz) < 1e-14)[0]
            if len(hit): out[i] = Ysup[hit[0]]; continue
            if w is None: out[i] = Y.mean(axis=0); continue
            c = w/dz; out[i] = (c@Ysup)/c.sum()
        return out
    return ev, len(sup)
def score(G):
    e = abs(G-F); peak = np.max(abs(F), axis=1, keepdims=True); rel = e/peak
    db = abs(20*np.log10(np.maximum(abs(G), 1e-300)/np.maximum(abs(F), 1e-300)))[abs(F) > 0.0316*peak]       # samples within 30 dB of each frequency's peak
    return dict(max_rel_to_peak=float(rel.max()), p95_rel_to_peak=float(np.percentile(rel, 95)), max_db_within_30db=float(db.max()), p95_db_within_30db=float(np.percentile(db, 95)))
rep = dict(file=sys.argv[1].split('/')[-1], n_freq=nf, f_range=[float(f[0]), float(f[-1])], columns=int(F.shape[1]), extent_m=ext, rows=[])
if ext: rep['nyquist_like_samples_c_over_4D'] = float((f[-1]-f[0])*1e9/(299792458./(4*ext)))+1
for m in (2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 25):
    idx = sorted(set(list(range(0, nf, m))+[nf-1]))
    if len(idx) < 4: continue
    row = dict(stride=m, solved=len(idx), speedup=nf/len(idx))
    row['spline'] = score(CubicSpline(f[idx], F[idx], axis=0)(f))
    ev, order = vaaa(f[idx], F[idx]); row['aaa'] = dict(order=order, **score(ev(f)))
    rep['rows'].append(row); print(json.dumps(row), flush=True)
# adaptive greedy: start with 5 uniform samples; add the frequency where two fits of different order disagree most
solved = sorted(set(np.linspace(0, nf-1, 5).round().astype(int).tolist())); hist = []
while len(solved) < nf:
    ev1, o1 = vaaa(f[solved], F[solved]); ev2, o2 = vaaa(f[solved], F[solved], mmax=max(2, o1-2) if o1 > 3 else 1)
    G1 = ev1(f); ind = np.max(abs(G1-ev2(f)), axis=1)/np.max(abs(F[solved])); ind[solved] = -1
    # distance term keeps the search from stalling on one side
    gap = np.array([min(abs(i-s) for s in solved) for i in range(nf)], float); ind2 = ind*(1+gap/gap.max())
    s = score(G1); hist.append(dict(solved=len(solved), indicator=float(ind.max()), order=o1, **s))
    if ind.max() < 1e-4 and len(hist) > 2 and hist[-2]['indicator'] < 1e-4: break
    solved.append(int(np.argmax(ind2))); solved.sort()
rep['adaptive'] = hist; print('adaptive end', json.dumps(hist[-1])); 
for h in hist[::max(1, len(hist)//8)]: print('  ', json.dumps(h))
json.dump(rep, open(sys.argv[2], 'w'), indent=1)
