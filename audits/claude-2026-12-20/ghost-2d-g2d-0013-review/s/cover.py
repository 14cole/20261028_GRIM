"""Reviewer's independent coverage analysis of a dumped layout (no study code).
For each case: which blocks belong to which loop (by coordinates), the minimum number of rows that touch every leaf and every block
(own augmenting-path matching, cross-checked by brute-force over block subsets), the share of rows each block gets under a leaf-midpoint sample,
and the probability that R uniformly random extra rows hit a block of size m.  usage: cover.py LAYDIR case..."""
import sys, json, itertools, numpy as np
d, *names = sys.argv[1:]
for name in names:
    z = np.load('%s/%s.npz' % (d, name)); n = int(z['n']); order, start, stop, xy = z['order'], z['start'], z['stop'], z['coordinates']
    keys = [json.loads(k) for k in z['keys']]; rng = z['ranges']; idx = np.argsort(rng[:, 0]); keys = [keys[i] for i in idx]; rng = rng[idx]
    assert rng[0, 0] == 0 and (rng[1:, 0] == np.cumsum(rng[:, 1])[:-1]).all() and rng[:, 1].sum() == n     # blocks are contiguous and exhaustive
    ends = np.cumsum(rng[:, 1]); D = len(ends); L = len(start); budget = int(max(1, min(max(int(z['min_rows']), L), int(z['sample_bytes'])//(16*n), n)))
    assert start[0] == 0 and stop[-1] == n and (stop[:-1] == start[1:]).all() and sorted(order) == list(range(n))
    blk = np.searchsorted(ends, order, side='right'); leaf = np.searchsorted(stop, np.arange(n), side='right')      # per tree position
    present = np.zeros((D, L), bool); present[blk, leaf] = True
    # own maximum matching (Kuhn) blocks -> leaves
    mate = {}
    def aug(i, seen):
        for j in np.flatnonzero(present[i]):
            if j in seen: continue
            seen.add(j)
            if j not in mate or aug(mate[j], seen): mate[j] = i; return True
        return False
    M = sum(aug(i, set()) for i in range(D)); minimum = L + D - M
    brute = L + max(0, max(len(s) - int(present[list(s)].any(axis=0).sum()) for r in range(1, D + 1) for s in itertools.combinations(range(D), r)))
    mid = (start + stop)//2; occ = np.bincount(blk[mid], minlength=D); alt = mid.copy(); alt[1::2] = np.maximum(start[1::2], alt[1::2] - 1); occ2 = np.bincount(blk[alt], minlength=D)
    print('\n%s n %d leaves %d blocks %d budget %d matching %d minimum %d (brute %d) leaf sizes %d..%d' % (name, n, L, D, budget, M, minimum, brute, (stop - start).min(), (stop - start).max()))
    inv = np.empty(n, int); inv[order] = np.arange(n)
    for b in range(D):
        ids = np.arange(rng[b, 0], rng[b, 0] + rng[b, 1]); c = xy[ids]; ctr = c.mean(0); ext = np.ptp(c, axis=0).max()
        lv = np.unique(leaf[inv[ids]]); fill = 1 - (1 - rng[b, 1]/n)**max(0, budget - L)
        share = [float(np.mean(blk[start[l]:stop[l]] == b)) for l in lv]
        print('  block %d %s size %d centre (%.4f, %.4f) extent %.4f leaves %d %s midpoint rows %d shifted %d  P(random fill hits) %.3f  max share of a leaf %.2f' % (b, keys[b], rng[b, 1], ctr[0], ctr[1], ext, len(lv), list(lv[:4]), occ[b], occ2[b], fill, max(share)))
    missing = [b for b in range(D) if occ[b] == 0]; print('  blocks with no midpoint row:', missing, ' with shifted midpoints:', [b for b in range(D) if occ2[b] == 0], ' free random rows:', budget - min(L, budget))
