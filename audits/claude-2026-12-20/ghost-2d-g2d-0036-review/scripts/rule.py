"""Replay the cloud eight-row rule and eight-column screen on my own all-row census data.
usage: rule.py TREE TAGPREFIX (expects PREFIX-TE.npz and PREFIX-TM.npz) [held-out seed]"""
import sys, numpy as np
from types import SimpleNamespace
sys.path.insert(0, sys.argv[1])
from ghost_backend.compressed import hmatrix as hm
L = hm.OPERATOR_ERROR_LIMIT
zs = [np.load(sys.argv[2]+'-'+p+'.npz') for p in ('TE', 'TM')]
def score(z):
    phys = (z['tot_p']+z['tail'])/float(z['operator_norm']); scal = (z['tot_s']+z['tail']*z['cc'].max())*z['cr']/float(z['compression_norm'])
    return np.maximum(phys, scal)
sc = np.maximum(score(zs[0]), score(zs[1])); n = len(sc); z = zs[0]
a, b = z['leaf_start'], z['leaf_stop']; mid = (a+b)//2; bad = sc > L
print('n', n, 'leaves', len(a), 'rows over limit (either channel)', int(bad.sum()), 'max %.3e' % sc.max())
leafbad = np.array([bad[i:j].sum() for i, j in zip(a, b)]); print('leaves holding bad rows:', [(int(a[k]), int(b[k]), int(leafbad[k])) for k in np.flatnonzero(leafbad)])
order = np.argsort(-sc[mid]); top = order[0]
print('calibration rows = leaf middles; top leaf by calibration score: [%d,%d) score %.3e; next %.3e' % (a[top], b[top], sc[mid[top]], sc[mid[order[1]]]))
print('rank of each bad leaf by calibration score:', [(int(a[k]), int(np.flatnonzero(order == k)[0])+1, '%.2e' % sc[mid[k]]) for k in np.flatnonzero(leafbad)])
k = len(a); tree = SimpleNamespace(left=-np.ones(k+1, int), start=np.r_[0, a], stop=np.r_[n, b]); tree.left[0] = 1
def stock(seed): return hm._validation_rows(tree, len(a), np.random.default_rng(seed))
def eight(hold, seed=34001):
    pool = np.setdiff1d(np.arange(a[top], b[top]), np.r_[mid, hold]); rng = np.random.default_rng(seed)
    return np.array([rng.choice(p) for p in np.array_split(pool, 8)])
if len(sys.argv) > 3:
    h = stock(int(sys.argv[3])); e = eight(h)
    print('seed', sys.argv[3], 'stock max %.3e reject %s ; eight rows %s max %.3e trigger %s' % (sc[h].max(), bad[h].any(), e.tolist(), sc[e].max(), bad[e].any()))
if bad.any():
    rng = np.random.default_rng(1); T = 20000; st = ei = un = both = 0
    for t in range(T):
        h = stock(rng.integers(2**62)); s1 = bad[h].any(); st += s1
        if not s1:
            e = eight(h, rng.integers(2**62)); ei += bad[e].any()
            free = np.setdiff1d(np.arange(n), np.r_[mid, h]); un += bad[rng.choice(free, 8, replace=False)].any()
    print('over %d random held-out draws: stock rejects %.4f; of the accepted, eight-row rule (random strata picks) catches %.4f, eight uniform rows catch %.4f' % (T, st/T, ei/(T-st), un/(T-st)))
    print('overall escape with eight-row rule %.5f' % ((T-st-ei)/T))
