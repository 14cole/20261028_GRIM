import sys, json, numpy as np
from types import SimpleNamespace
sys.path.insert(0, sys.argv[1])
from ghost_backend.compressed import hmatrix as hm
L = hm.OPERATOR_ERROR_LIMIT
def simulate(bad, z, trials=20000, total=128, seed=5):
    # product row selection: leaves as a flat tree
    k = len(z['leaf_start']); tree = SimpleNamespace(left=-np.ones(k+1, int), start=np.r_[0, z['leaf_start']], stop=np.r_[len(bad), z['leaf_stop']])
    tree.left[0] = 1; rng = np.random.default_rng(seed); hit = 0
    for _ in range(trials):
        hit += bad[hm._validation_rows(tree, total, rng)].any()
    return hit/trials
for f in sys.argv[2:]:
    z = np.load(f); m = z['meta']; n = len(z['tot_p'])
    phys = (z['tot_p']+z['tail'])/float(z['operator_norm']); scal = (z['tot_s']+z['tail']*z['cc'].max())*z['cr']/float(z['compression_norm'])
    bad = (phys > L) | (scal > L)
    print(f, 'n', n, 'far lists', len(m), 'leaves', len(z['leaf_start']))
    print(' all-row max phys %.3e scaled %.3e ; rows over limit: phys %d scaled %d either %d' % (phys.max(), scal.max(), (phys > L).sum(), (scal > L).sum(), bad.sum()))
    print(' sampled-draw max in file %.3e ; census at sampled rows %.3e' % (z['sampled'].max(), phys[z['sample_rows']].max()))
    print(' P(reject per 128-row draw, this polarization) = %.4f' % simulate(bad, z))
    off = np.r_[0, np.cumsum(m[:, 2]-m[:, 1])]; per = []
    for k in range(len(m)):
        a, b = off[k], off[k+1]; s = z['fs'][a:b]*z['cr'][m[k, 1]:m[k, 2]]/float(z['compression_norm']); p = z['fp'][a:b]/float(z['operator_norm'])
        per.append((max(s.max(), p.max()), int((np.maximum(s, p) > L).sum()), k))
    per.sort(reverse=True)
    print(' lists whose own contribution exceeds the limit on some row:', sum(1 for q in per if q[0] > L))
    for q in per[:8]:
        k = q[2]; print('   node %d rows %d cols %d rank %d  max own row error %.3e  rows over %d' % (m[k, 0], m[k, 2]-m[k, 1], m[k, 3], m[k, 4], q[0], q[1]))
    # greedy exact replacement of lists: rows still over the limit
    rem_p = z['tot_p'].copy(); rem_s = z['tot_s'].copy(); ent = 0
    for j, q in enumerate(per[:6]):
        k = q[2]; a, b = off[k], off[k+1]; rem_p[m[k, 1]:m[k, 2]] -= z['fp'][a:b]; rem_s[m[k, 1]:m[k, 2]] -= z['fs'][a:b]; ent += (m[k, 2]-m[k, 1])*m[k, 3]
        p2 = (rem_p+z['tail'])/float(z['operator_norm']); s2 = (rem_s+z['tail']*z['cc'].max())*z['cr']/float(z['compression_norm']); b2 = (p2 > L) | (s2 > L)
        print('   after replacing top %d list(s) [%d entries]: rows over %d, max %.3e, P(reject) %.4f' % (j+1, ent, b2.sum(), max(p2.max(), s2.max()), simulate(b2, z, 5000) if b2.any() else 0))
        if not b2.any(): break
    # dominance rule over all bad rows: share of the largest list on each bad row
    share = np.zeros(n); 
    for k in range(len(m)):
        a, b = off[k], off[k+1]; sl = slice(m[k, 1], m[k, 2]); share[sl] = np.maximum(share[sl], z['fp'][a:b]/np.maximum(z['tot_p'][sl]+z['tail'][sl], 1e-300))
    if bad.any(): print(' bad rows: min/median top-list share %.3f / %.3f ; rows with share below 0.8: %d' % (share[bad].min(), np.median(share[bad]), (share[bad] < .8).sum()))
    print(' histogram of scaled row error (decades):', {('%.0e' % e): int(((scal >= e) & (scal < 10*e)).sum()) for e in (1e-14, 1e-13, 1e-12, 1e-11, 1e-10)})
