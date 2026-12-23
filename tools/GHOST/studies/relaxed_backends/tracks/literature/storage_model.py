"""Modelled bytes per unknown from measured kernel ranks (rank_*.json). A MODEL, not a solver measurement.

HODLR operator:  leaf n_leaf + 2*sum_levels r_l            words per unknown (U and V, non-nested)
HODLR inverse :  the same again (Woodbury factors / leaf LU) - kept separately by the present design
RS-LU         :  per box  r^2 + 4 r k,  r = active - k (both IDs, both couplings, LU of the redundant block)
                 active = n_leaf at the leaf, 2 k_child above; root: dense LU of its active set
RS peak       :  factor discarded, depth-first: per level two active squares are alive at once
Ranks: mean of the sampled boxes, larger of row/column. Extrapolated to N_real by adding leaves of the
same kind at the bottom (leaf-level rank reused), which overestimates nothing at the top."""
import json, math, sys
def model(rep, e, N):
    j = [abs(v-e) < 1e-30 for v in rep['eps']].index(True)
    L = [(d['size'], max(d['col_mean'][j], d['row_mean'][j])) for d in rep['levels']]
    n = rep['unknowns']; extra = max(0, round(math.log2(N/n)))
    leaf, kl = L[-1]
    sizes = [(s*N/n, k) for s, k in L]
    while sizes[-1][0] > 1.5*leaf: sizes.append((sizes[-1][0]/2, kl))
    hodlr = sizes[-1][0]+2*sum(k for _, k in sizes)
    rs, active, peak = 0., sizes[-1][0], 0.
    for s, k in reversed(sizes):
        k = min(k, active); r = active-k
        rs += (r*r+4*r*k)/s; peak += 2*active*active; active = 2*k
    rs += active*active/N; peak += active*active
    return hodlr, rs, peak
out = []
for name in sys.argv[1:]:
    rep = json.load(open(name)); g = rep['ghz']; N = {1: 2996, 3: 8666, 10: 28887}[int(g)]
    for e in (1e-12, 1e-8, 1e-7, 1e-6, 1e-5):
        h, r, p = model(rep, e, N); row = dict(ghz=g, N=N, eps=e, model_unknowns=rep['unknowns'],
            hodlr_z16_kB=h*16/1e3, rs_z16_kB=r*16/1e3, hodlr_c8_kB=h*8/1e3, rs_c8_kB=r*8/1e3,
            hodlr_c8_MB=h*8*N/1e6, rs_c8_MB=r*8*N/1e6, rs_z16_MB=r*16*N/1e6, rs_discard_peak_z16_MB=p*16/1e6)
        out.append(row); print(' '.join('%s=%.4g' % kv for kv in row.items()))
json.dump(out, open('storage_model.json', 'w'), indent=1)
