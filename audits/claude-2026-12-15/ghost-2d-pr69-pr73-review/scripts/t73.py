"""Compact-sampling battery: cross_approximation with compact off/on must make the same queries, return the same bytes,
leave caller data untouched, refuse the same ranks and propagate cancellation identically.
usage: t73.py GHOST_ROOT OUT.json"""
import json, sys, hashlib, tracemalloc
import numpy as np
root, out = sys.argv[1:3]; sys.path.insert(0, root)
from ghost_backend.compressed import hmatrix
import scipy.linalg as la
rng0 = np.random.default_rng(7301)
def rnd(m, n): return rng0.normal(size=(m, n)) + 1j*rng0.normal(size=(m, n))
class Cancel(Exception): pass
rep = dict(cases=[], summary={})
def run(blocks, tol, start, compact, order, max_rank=None, dtype=None, cancel_at=None, with_columns=False, project=True, seed=2026):
    m, n = blocks[0].shape; visits, data, projected, calls = [], [], [], [0]
    probe = np.random.default_rng(5).normal(size=n) + 0j
    def shape(a, which):
        if order == 'C' or order == 'F': a = a.copy(order=order)
        elif order == 'mixed': a = a.copy(order='CF'[which % 2])
        elif order == 'view':                         # non-contiguous, non-owning view of a larger buffer
            big = np.zeros((2*a.shape[0], 2*a.shape[1]), a.dtype); big[::2, ::2] = a; data.append((big, big.tobytes())); a = big[::2, ::2]
        elif order == 'T': a = np.ascontiguousarray(a.T).T      # Fortran view of an owned C buffer (the production layout)
        if dtype is not None: a = a.astype(dtype)
        if order != 'writable': a.flags.writeable = False
        data.append((a, a.tobytes())); return a
    def fetch(i, j):
        calls[0] += 1
        if cancel_at is not None and calls[0] == cancel_at: raise Cancel('stop')
        visits.append((i.tobytes(), j.tobytes()))
        return [shape(a[np.ix_(i, j)], w) for w, a in enumerate(blocks)]
    kw = dict(submatrix=fetch) if not with_columns else {}
    cols = (lambda j: fetch(np.arange(m), j)) if with_columns else None
    try:
        factors, error = hmatrix.cross_approximation(lambda i: fetch(i, np.arange(n)), cols, (m, n), tol, start, np.random.default_rng(seed), max_rank,
                                                     compact=compact, projection=(probe, projected) if project else None, **kw)
        outcome = ('ok', error, [a.tobytes() for pair in factors for a in pair], [a.tobytes() for a in projected], [tuple(a.shape for a in pair) for pair in factors])
        alias = any(np.shares_memory(f, a) for pair in factors for f in pair for a, _ in data)
        accuracy = max(float(np.linalg.norm(b - (f[1].T @ f[0]) if (f[1].T @ f[0]).shape == b.shape else b - f[0].T @ f[1].T)) / float(np.linalg.norm(b)) if False else 0. for b, f in zip(blocks, factors))
    except (hmatrix.HMatrixRejected, Cancel) as e:
        outcome, alias = (type(e).__name__, str(e)), False
    untouched = all(a.tobytes() == before for a, before in data)
    return visits, outcome, untouched, alias
def case(name, blocks, tol, start, orders=('C', 'F', 'mixed', 'view', 'T', 'writable'), **kw):
    for order in orders:
        a = run(blocks, tol, start, False, order, **kw); b = run(blocks, tol, start, True, order, **kw)
        row = dict(name=name, order=order, outcome=a[1][0], same_queries=a[0] == b[0], same_result=a[1] == b[1], untouched=a[2] and b[2], aliases_input=a[3] or b[3],
                   queries=len(a[0]), ranks=[s[0] for pair in a[1][4] for s in pair][::2] if a[1][0] == 'ok' else None, message=a[1][1] if a[1][0] != 'ok' else None)
        rep['cases'].append(row); print(name, order, row['outcome'], row['queries'], row['same_result'], flush=True)
for trial in range(6):
    m, n = int(rng0.integers(60, 500)), int(rng0.integers(40, 400)); r = sorted(int(x) for x in rng0.integers(2, min(m, n)//3, 2))
    case('lowrank_%d' % trial, [rnd(m, k) @ rnd(k, n) for k in r], [1e-9, 1e-9], 3)
    case('lowrank_tol_%d' % trial, [rnd(m, k) @ rnd(k, n) for k in r], [1e-6, 1e-11], 8)
case('single_block', [rnd(300, 20) @ rnd(20, 250)], [1e-9], 3)
case('three_blocks', [rnd(200, k) @ rnd(k, 150) for k in (5, 17, 30)], [1e-8, 1e-9, 1e-10], 3)
case('decaying', [(rnd(400, 120) * (.6**np.arange(120))) @ rnd(120, 300) for _ in range(2)], [1e-7, 1e-7], 3)           # no sharp rank: several passes
case('wide_sketch', [rnd(900, 12) @ rnd(12, 60) for _ in range(2)], [1e-9, 1e-9], 200)                                 # large first sample: Gaussian sketch branch
case('tall_many_passes', [rnd(900, 60) @ rnd(60, 500) for _ in range(2)], [1e-10, 1e-10], 2)
case('zero', [np.zeros((80, 70), complex), np.zeros((80, 70), complex)], [1e-9, 1e-9], 3)
case('rank_one', [np.outer(rnd(90, 1), rnd(1, 50)), np.outer(rnd(90, 1), rnd(1, 50))], [1e-9, 1e-9], 3)
case('columns_callback', [rnd(250, k) @ rnd(k, 180) for k in (9, 21)], [1e-9, 1e-9], 3, with_columns=True)
case('no_projection', [rnd(250, k) @ rnd(k, 180) for k in (9, 21)], [1e-9, 1e-9], 3, project=False)
case('refused_rank', [rnd(300, 80) @ rnd(80, 260) for _ in range(2)], [1e-10, 1e-10], 3, max_rank=20)
case('full_rank_refused', [rnd(120, 120), rnd(120, 120)], [1e-10, 1e-10], 3, max_rank=30)
case('complex64_inputs', [rnd(200, 10) @ rnd(10, 150) for _ in range(2)], [1e-4, 1e-4], 3, dtype=np.complex64)       # compact must switch itself off
for at in (1, 2, 3, 5, 8):
    case('cancel_at_call_%d' % at, [rnd(400, 60) @ rnd(60, 300) for _ in range(2)], [1e-10, 1e-10], 2, cancel_at=at, orders=('C', 'F'))
# _leading_columns directly: consume may destroy only its own argument; skeleton identical with and without, with and without an earlier skeleton
lead = []
for order in ('C', 'F'):
    for keep in (None, np.array([3, 7, 11])):
        a = np.array(rnd(70, 12) @ rnd(12, 90), order=order); b = a.copy(order=order); ref = a.copy()
        s0 = hmatrix._leading_columns(a, 1e-9, keep); same_after_plain = np.array_equal(a, ref)
        s1 = hmatrix._leading_columns(b, 1e-9, keep, consume=True)
        lead.append(dict(order=order, keep=keep is not None, same_skeleton=bool(np.array_equal(s0, s1)), plain_input_untouched=bool(same_after_plain), consumed_input_changed=bool(not np.array_equal(b, ref))))
rep['leading_columns'] = lead
c = rep['cases']; rep['summary'] = dict(cases=len(c), same_queries=sum(r['same_queries'] for r in c), same_result=sum(r['same_result'] for r in c), untouched=sum(r['untouched'] for r in c),
                                        aliases_input=sum(r['aliases_input'] for r in c), outcomes={o: sum(r['outcome'] == o for r in c) for o in sorted({r['outcome'] for r in c})})
json.dump(rep, open(out, 'w'), indent=1); print(rep['summary']); print(lead)
print([(r['name'], r['order'], r['outcome'], r['queries'], r['ranks'], r['message']) for r in c if r['order'] == 'F'])
