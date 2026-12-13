"""Fault injection into the sampled operator validation, on a synthetic smooth kernel (no solver involved).
usage: fault.py ROOT OUT.json [n=3072] [trials=24] [modes=standard,weighted]
A 2-D Hankel kernel on two neighbouring closed curves is the true matrix.  One fault is added to the oracle:
  entry  - one isolated far coefficient            row - one whole far row segment of a block (smooth pattern)
  rank1  - a smooth rank-one term over one block   scale - the far block multiplied by (1+value)
Outcome per trial: 'exact' (operator reproduces the faulty oracle, i.e. the fit found it), 'rejected' (validation raised),
'missed' (accepted while the largest entry error exceeds 1e-9 of the largest coefficient)."""
import json, os, sys, numpy as np
root, out = sys.argv[1:3]; kw = dict(a.split('=', 1) for a in sys.argv[3:]); sys.path.insert(0, root)
from scipy.special import hankel2
n = int(kw.get('n', 3072)); trials = int(kw.get('trials', 24)); modes = kw.get('modes', 'standard,weighted').split(',')
t = 2*np.pi*np.arange(n//2)/(n//2)
a = np.column_stack((np.cos(t) + .3*np.cos(2*t), 1.4*np.sin(t))); b = .8*np.column_stack((np.cos(t), np.sin(t) + .2*np.sin(3*t))) + [2.6, .3]
xy = np.vstack((a, b)); r = np.linalg.norm(xy[:, None] - xy[None], axis=2); np.fill_diagonal(r, 1.)
base = hankel2(0, 9.*r)*(2*np.pi/(n//2)); np.fill_diagonal(base, 1.)
class Oracle:
    def __init__(self, m): self.matrix = m; self.n = len(m)
    def get_with_error(self, rows, cols):
        block = self.matrix[np.ix_(rows, cols)]; return block, np.zeros(block.shape)
def maxerr(h, m):
    return float(max(np.max(abs(h.get(ids[i:i+256], ids) - m[i:i+256])) for i in range(0, n, 256)))
results = []
for mode in modes:
    os.environ['GHOST_HMATRIX_EXPERIMENT'] = mode
    import ghost_backend.compressed.hmatrix as hm
    clean = hm.HMatrixOperator(Oracle(base), xy); tree = clean.tree; far, _ = tree.partition(clean.eta); order = clean.order
    ids = np.arange(n); err0 = maxerr(clean, base)
    blocks = [(k, c) for k in far for c in far[k]]; sizes = [(tree.stop[k]-tree.start[k])*(tree.stop[c]-tree.start[c]) for k, c in blocks]
    results.append(dict(mode=mode, kind='clean', max_entry_error=err0, direct_svd_lists=int(clean.direct_svd_lists), lists=len(far), blocks=len(blocks),
                        largest_block=int(max(sizes)), sample_rows=int(len(clean.sample_rows)), far_max_rank=int(max(row.rank for row in clean.far))))
    for kind, value in (('entry', 1e-2), ('entry', 1e-6), ('entry', 1e-9), ('row', 1e-4), ('row', 1e-9), ('rank1', 1e-6), ('rank1', 1e-9), ('scale', 1e-6)):
        tally = dict(exact=0, rejected=0, missed=0); worst = 0.
        for trial in range(trials):
            rng = np.random.default_rng(1000*trial + 7); k, c = blocks[rng.choice(len(blocks), p=np.array(sizes)/sum(sizes))]
            rows = order[tree.start[k]:tree.stop[k]]; cols = order[tree.start[c]:tree.stop[c]]; m = base.copy()
            if kind == 'entry': m[rng.choice(rows), rng.choice(cols)] += value
            elif kind == 'row': m[rng.choice(rows), cols] += value*np.exp(1j*np.linspace(0, 3, len(cols)))
            elif kind == 'rank1': m[np.ix_(rows, cols)] += value*np.outer(np.hanning(len(rows)), np.exp(1j*np.linspace(0, 2, len(cols))))
            else: m[np.ix_(rows, cols)] *= 1 + value
            try:
                h = hm.HMatrixOperator(Oracle(m), xy); e = maxerr(h, m); worst = max(worst, e if e > 1e-9 else 0.)
                tally['missed' if e > 1e-9 else 'exact'] += 1
            except hm.HMatrixRejected: tally['rejected'] += 1
        results.append(dict(mode=mode, kind=kind, value=value, trials=trials, worst_missed_entry_error=worst, **tally)); print(results[-1], flush=True)
open(out, 'w').write(json.dumps(results, indent=1))
