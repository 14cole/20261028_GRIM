import sys, numpy as np
S = sys.argv[1]; lo = 12282
zs = {p: np.load(f'{S}/r43/o/A-{p}.npz') for p in ('TE', 'TM')}
n = 22794; L = 1e-11
rng = np.random.default_rng(36091); pieces = np.array_split(np.arange(n), 8); cols = np.array([rng.choice(p) for p in pieces]); sizes = np.array([len(p) for p in pieces], float)
print('screen columns', cols.tolist())
def est(err, z, c, rows):
    p = (err[:, c]@sizes)/float(z['operator_norm']); q = (err[:, c]@(sizes*z['cc'][c]))*z['cr'][rows]/float(z['compression_norm']); return np.maximum(p, q)
rows = np.arange(lo, 12638); out = []
for p in ('TE', 'TM'):
    err = np.load(f'{S}/r46/o/W8-{p}-err.npy').astype(float); z = zs[p]
    full = np.maximum(err.sum(1)/float(z['operator_norm']), (err@z['cc'])*z['cr'][rows]/float(z['compression_norm']))
    bad = full > L; e = est(err, z, cols, rows)
    print(p, 'rows in window over limit (no tail)', int(bad.sum()), 'max %.3e' % full.max(), '; screen estimate max over window %.3e, over bad rows %.3e' % (e.max(), e[bad].max()))
    # where does the error of bad rows live
    w = err[bad]; cs = w.sum(0); o = np.argsort(-cs); cum = np.cumsum(cs[o])/cs.sum()
    k90 = int(np.searchsorted(cum, .9))+1; sel = np.sort(o[:k90]); print('  90%% of bad-row error lies in %d columns spanning %d..%d ; screen columns inside that set: %d' % (k90, sel[0], sel[-1], np.isin(cols, sel).sum()))
    rg = np.random.default_rng(3); T = 20000; hit = 0; anyrow = 0
    for t in range(T):
        c = np.array([rg.choice(q) for q in pieces]); e = est(err, z, c, rows); hit += (e[bad] > L).any()
    print('  over %d random stratified column draws the screen nominates a truly bad row in %.4f' % (T, hit/T))
