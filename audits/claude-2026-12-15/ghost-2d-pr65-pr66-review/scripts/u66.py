"""Independent unit-level checks of PR #66 (hierarchical inverse workspace). usage: u66.py GHOST_ROOT OUT.json [fast=1]
Runs unchanged in main and in the PR; digests allow bitwise comparison between revisions. In-memory stubs and patches only.
Parts: (1) compress_sampled through _RangeBlock: factors, accuracy, orthonormality, aliasing, read-only sources, SVD retry, zero rank, capacity rejection,
cancellation and MemoryError at every accounting step, the accounting trace itself, traced allocation peaks;
(2) CompressedSystem.factor: when the input buffer is consumed; (3) whole inverse of a synthetic hierarchical operator: forward, transpose and adjoint solves
against dense references, evidence, storage-cap enforcement, traced construction peak."""
import hashlib, json, sys, time, tracemalloc, warnings
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from scipy import linalg as la
root, out = sys.argv[1:3]; kw = dict(a.split('=', 1) for a in sys.argv[3:]); sys.path.insert(0, root)
from ghost_backend.compressed.hmatrix_factor import _RangeBlock, HMatrixSystem
from ghost_backend.compressed.hmatrix import HMatrixOperator
from ghost_backend.compressed.inverse import CompressedSystem
from ghost_backend.linalg import hierarchical as hf
rep = dict(owned_path=hasattr(_RangeBlock, 'project_adjoint'), compress=[], failures=[], factor=[], inverse=[])
def dg(*arrays):
    h = hashlib.sha256()
    for a in arrays: h.update(np.ascontiguousarray(a).tobytes()); h.update(str(a.shape).encode())
    return h.hexdigest()[:20]
def z(rng, m, n): return rng.normal(size=(m, n)) + 1j*rng.normal(size=(m, n))
class Operator:
    """Dense stand-in. Adjoint products are returned as views of one retained buffer, to expose any in-place use of them."""
    def __init__(self, value, view=True):
        self.value = value; self.view = view; self.buffer = None; self.copy = None
    def _within(self, *a): return {}
    def range_workspace_bytes(self, *a, **k): return 0
    def range_matmul(self, r0, r1, c0, c1, x, adjoint=False, **k):
        if not adjoint: return self.value @ x
        y = self.value.conj().T @ x
        if not self.view: return y
        self.buffer = np.zeros((y.shape[0]+3, y.shape[1]+2), complex); self.buffer[1:-2, 1:-1] = y; self.copy = self.buffer.copy()
        return self.buffer[1:-2, 1:-1]
class Guard:
    """Stand-in for the construction ledger: records every accounting step, can fail at a chosen one."""
    def __init__(self, fail_at=None, exc=MemoryError): self.steps = []; self.fail_at = fail_at; self.exc = exc
    @contextmanager
    def step(self, label, additional, *live):
        self.steps.append((label, int(additional), int(sum(a.nbytes for a in live if a is not None))))
        if self.fail_at is not None and len(self.steps)-1 == self.fail_at: raise self.exc('forced at step %d (%s)' % (self.fail_at, label))
        yield
def block_of(a, view=True, guard=None, checkpoint=None):
    b = _RangeBlock(Operator(a, view), 0, a.shape[0], 0, a.shape[1], checkpoint or (lambda: None))
    if guard is not None: b.construction = guard
    return b
def matrix(kind, m, n, rank, seed):
    rng = np.random.default_rng(seed)
    if kind == 'zero': return np.zeros((m, n), complex)
    if kind == 'real': return (rng.normal(size=(m, rank)) @ rng.normal(size=(rank, n))).astype(complex)
    if kind == 'graded':
        u = la.qr(z(rng, m, rank), mode='economic')[0]; v = la.qr(z(rng, n, rank), mode='economic')[0]; return (u*10.**(-np.linspace(0, 14, rank))) @ v.conj().T
    if kind == 'kernel':
        t = np.linspace(0, 1, m)[:, None]; s = 1.5+np.linspace(0, 1, n)[None, :]; return np.exp(-(2+25j)*abs(t-s))/np.sqrt(abs(t-s))*(1+.3j*t)
    return z(rng, m, rank) @ z(rng, rank, n)
CASES = [('lowrank', 215, 201, 47), ('lowrank', 600, 500, 1), ('lowrank', 300, 900, 60), ('lowrank', 900, 300, 60), ('lowrank', 700, 700, 130), ('lowrank', 520, 480, 200),
         ('real', 400, 380, 33), ('graded', 500, 450, 120), ('kernel', 640, 600, 0), ('zero', 300, 280, 0), ('lowrank', 40, 36, 5), ('lowrank', 1500, 1400, 384), ('lowrank', 64, 2000, 20)]
if 'fast' in kw: CASES = CASES[:11]
for kind, m, n, rank in CASES:
    a = matrix(kind, m, n, rank, 7*m+n+rank); a.flags.writeable = False
    scale = max(np.linalg.norm(a, 2) if a.any() else 1., 1e-300); threshold = 1e-10*scale
    entry = dict(kind=kind, shape=[m, n], rank=rank)
    for seed in (1, 2):
        guard = Guard(); blk = block_of(a, True, guard)
        tracemalloc.start(); t0 = time.perf_counter()
        try:
            left, right, error = hf.compress_sampled(blk, threshold, 2048, np.random.default_rng(seed)); status = 'ok'
        except Exception as exc:
            status = type(exc).__name__; left = right = None; error = None
        seconds = time.perf_counter()-t0; peak = tracemalloc.get_traced_memory()[1]; tracemalloc.stop()
        op = blk.operator
        if op.buffer is not None and not np.array_equal(op.buffer, op.copy): rep['failures'].append('%s %s: adjoint product buffer of the operator was modified' % (kind, entry['shape']))
        r = dict(status=status, seconds=seconds, traced_peak_mib=peak/2**20, steps=len(guard.steps), labels=sorted({s[0] for s in guard.steps}), accounted_max_mib=max(s[1]+s[2] for s in guard.steps)/2**20 if guard.steps else 0)
        if status == 'ok':
            k = left.shape[1]; dense_err = float(np.linalg.norm(left @ right - a, 2)/scale) if k else float(np.linalg.norm(a, 2)/scale)
            r.update(found_rank=k, digest=dg(left, right), error=float(error), relative_spectral_error=dense_err, orthonormality=float(np.linalg.norm(left.conj().T @ left - np.eye(k))) if k else 0.,
                     left_flags=[bool(left.flags.owndata or left.base is not None), bool(left.flags.writeable)], right_shape=list(right.shape), right_writeable=bool(right.flags.writeable),
                     shares=bool(np.shares_memory(left, right)))
            if dense_err > 50e-10: rep['failures'].append('%s %s seed %d: factorization error %.2e' % (kind, entry['shape'], seed, dense_err))
        entry['seed%d' % seed] = r
    # the borrowed-projection path (blocks without project_adjoint) must give the same factors as the block's own path
    other = SimpleNamespace(shape=a.shape, checkpoint=lambda: None, matmul=lambda x: a @ x, project=lambda q: q.conj().T @ a)
    try:
        l2, r2, e2 = hf.compress_sampled(other, threshold, 2048, np.random.default_rng(1)); entry['borrowed'] = dict(found_rank=l2.shape[1], digest=dg(l2, r2), relative_spectral_error=float(np.linalg.norm(l2 @ r2 - a, 2)/scale))
    except Exception as exc: entry['borrowed'] = dict(status=type(exc).__name__)
    rep['compress'].append(entry)
# capacity rejection: rank above the cap
a = matrix('lowrank', 400, 400, 150, 5); 
try: hf.compress_sampled(block_of(a), 1e-10*np.linalg.norm(a, 2), 64, np.random.default_rng(3)); rep['capacity'] = 'accepted'
except Exception as exc: rep['capacity'] = type(exc).__name__
# forced SVD retry (first driver fails)
a = matrix('lowrank', 500, 460, 90, 11); svd = la.svd; calls = []
def retry(*args, **k):
    calls.append(k.get('lapack_driver'))
    if k.get('lapack_driver') != 'gesvd': raise np.linalg.LinAlgError('forced')
    return svd(*args, **k)
with patch.object(hf.la, 'svd', retry): l, r, e = hf.compress_sampled(block_of(a), 1e-10*np.linalg.norm(a, 2), 2048, np.random.default_rng(4))
rep['svd_retry'] = dict(drivers=calls, digest=dg(l, r), relative_spectral_error=float(np.linalg.norm(l @ r - a, 2)/np.linalg.norm(a, 2)))
l0, r0, e0 = hf.compress_sampled(block_of(a), 1e-10*np.linalg.norm(a, 2), 2048, np.random.default_rng(4)); rep['svd_retry']['difference_from_default_driver'] = float(np.linalg.norm(l @ r - l0 @ r0, 2)/np.linalg.norm(a, 2))
# failure injection: MemoryError at every accounting step and KeyboardInterrupt at every checkpoint; the block and its sources must stay intact and reusable
a = matrix('lowrank', 420, 400, 70, 13); a.flags.writeable = False; thr = 1e-10*np.linalg.norm(a, 2)
g = Guard(); ref = hf.compress_sampled(block_of(a, True, g), thr, 2048, np.random.default_rng(5)); total = len(g.steps); rep['accounting_trace'] = [[s[0], s[1], s[2]] for s in g.steps]
inj = dict(steps=total, memory_error_propagated=0, other=0)
for i in range(total):
    blk = block_of(a, True, Guard(fail_at=i))
    try: hf.compress_sampled(blk, thr, 2048, np.random.default_rng(5)); inj['other'] += 1
    except MemoryError: inj['memory_error_propagated'] += 1
    except Exception as exc: inj['other'] += 1; rep['failures'].append('step %d raised %s' % (i, type(exc).__name__))
    blk.construction = Guard(); again = hf.compress_sampled(blk, thr, 2048, np.random.default_rng(5))
    if dg(again[0], again[1]) != dg(ref[0], ref[1]): rep['failures'].append('block not reusable after failure at step %d' % i)
count = [0]
def counting(): count[0] += 1
hf.compress_sampled(block_of(a, True, None, counting), thr, 2048, np.random.default_rng(5)); ncp = count[0]; inj.update(checkpoints=ncp, interrupts_propagated=0)
for i in range(ncp):
    seen = [0]
    def cp():
        seen[0] += 1
        if seen[0]-1 == i: raise KeyboardInterrupt
    try: hf.compress_sampled(block_of(a, True, None, cp), thr, 2048, np.random.default_rng(5))
    except KeyboardInterrupt: inj['interrupts_propagated'] += 1
rep['injection'] = inj
# ---- (2) CompressedSystem.factor ------------------------------------------------------------------------------
import inspect
has_consume = 'consume' in inspect.signature(CompressedSystem.factor).parameters; rep['factor_has_consume'] = has_consume
owner = SimpleNamespace(checkpoint=lambda: None, reserve=lambda n: None, check_storage=lambda n: None, construction=Guard())
rng = np.random.default_rng(21); base = z(rng, 60, 60) + 8*np.eye(60)
variants = dict(owned_F=lambda: np.array(base, order='F'), owned_C=lambda: np.array(base, order='C'), view_of_F=lambda: np.array(base, order='F')[:, :], slice_view=lambda: np.zeros((70, 70), complex, order='F')[:60, :60] + 0 if False else np.asfortranarray(np.pad(base, ((0, 5), (0, 5))))[:60, :60],
                readonly_F=lambda: (lambda x: (x.setflags(write=False), x)[1])(np.array(base, order='F')), complex64_F=lambda: np.array(base, dtype=np.complex64, order='F'), real_F=lambda: np.array(base.real, order='F'), one_by_one=lambda: np.array([[2.+1j]], order='F'), empty=lambda: np.zeros((0, 0), complex, order='F'))
for name, make in variants.items():
    for consume in ((False, True) if has_consume else (False,)):
        value = make(); before = value.copy()
        try:
            factors = CompressedSystem.factor(owner, value, consume=consume) if has_consume else CompressedSystem.factor(owner, value)
            want = before.astype(complex); x = la.lu_solve(factors, want) if want.size else want
            rep['factor'].append(dict(variant=name, consume=consume, input_unchanged=bool(np.array_equal(value, before)), result_shares_input=bool(np.shares_memory(factors[0], value)) if value.size else False,
                                      identity_error=float(np.linalg.norm(x - np.eye(len(want)))) if want.size else 0., lu_dtype=str(factors[0].dtype), digest=dg(factors[0], factors[1])))
        except Exception as exc: rep['factor'].append(dict(variant=name, consume=consume, error=type(exc).__name__))
for bad in ('nan', 'singular'):
    value = np.array(base, order='F')
    if bad == 'nan': value[3, 4] = np.nan
    else: value[:] = 0
    try: (CompressedSystem.factor(owner, value, consume=True) if has_consume else CompressedSystem.factor(owner, value)); rep['factor'].append(dict(variant=bad, error=None))
    except Exception as exc: rep['factor'].append(dict(variant=bad, error=type(exc).__name__))
# ---- (3) whole inverse of a synthetic hierarchical operator ---------------------------------------------------
def operator(n, leaf, seed, kwave):
    r = np.random.default_rng(seed); t = np.sort(r.random(n))*2*np.pi; t = t[r.permutation(n)]
    xy = np.column_stack([np.cos(t)*(1+.3*np.cos(3*t)), .6*np.sin(t)]); d = np.linalg.norm(xy[:, None]-xy[None, :], axis=2)
    m = np.exp(-(.2+1j*kwave)*d)/np.sqrt(d+.05)*(1+.5*np.sin(t)[:, None]) + np.diag(40+10*np.cos(t))
    def fetch(rows, columns):
        raw = m[np.ix_(rows, columns)]; return raw, np.zeros(raw.shape)
    return m, xy, HMatrixOperator(SimpleNamespace(n=n, get_with_error=fetch), xy, leaf=leaf)
SYS = [(1500, 48, 2, 7.), (2603, 64, 3, 30.), (4000, 96, 4, 60.)]
if 'fast' in kw: SYS = SYS[:2]
for n, leaf, seed, kwave in SYS:
    m, xy, op = operator(n, leaf, seed, kwave); rng = np.random.default_rng(seed+50); b = z(rng, n, 9)
    for tol in (1e-8, 1e-10):
        tracemalloc.start(); t0 = time.perf_counter()
        system = HMatrixSystem(op, xy, tol, 2*1024**3, None); seconds = time.perf_counter()-t0; peak = tracemalloc.get_traced_memory()[1]; tracemalloc.stop()
        ev = system.evidence; e = dict(n=n, leaf=leaf, tolerance=tol, seconds=seconds, traced_peak_mib=peak/2**20, bytes=ev['bytes'], max_rank=ev['max_rank'], leaves=ev['leaves'], range_blocks=ev['range_blocks'],
                                       direct_qr_blocks=ev['direct_qr_blocks'], ranks=dg(np.array(system.ranks)), rank_sum=int(sum(system.ranks)), checks=ev['construction']['checks'],
                                       largest_increment_mib=ev['construction']['largest_increment_bytes']/2**20, peak_accounted_mib=ev['construction']['peak_accounted_build_bytes']/2**20, apply={})
        for trans, ref in ((0, m), (1, m.T), (2, m.conj().T)):
            x = system.apply(b, solve=True, trans=trans); exact = np.linalg.solve(ref, b)
            e['apply']['trans%d' % trans] = dict(digest=dg(x), relative_error=float(np.linalg.norm(x-exact)/np.linalg.norm(exact)), residual=float(np.linalg.norm(ref @ x - b)/np.linalg.norm(b)))
        xv = system.apply(b[:, 0].copy(), solve=True); e['vector_equals_column'] = bool(np.array_equal(xv, system.apply(b[:, :1], solve=True)[:, 0]))
        rep['inverse'].append(e)
    # retained-storage cap: the first budget that is too small must raise MemoryError, never return a truncated inverse
    need = system.evidence['bytes']; caps = {}
    for frac in (.25, .6, .9, .999, 1.0, 1.2):
        try: s2 = HMatrixSystem(op, xy, 1e-10, int(need*frac), None); caps[str(frac)] = 'built %d bytes' % s2.evidence['bytes']
        except MemoryError as exc: caps[str(frac)] = 'MemoryError'
        except Exception as exc: caps[str(frac)] = type(exc).__name__
    rep['inverse'][-1]['storage_cap'] = caps
json.dump(rep, open(out, 'w'), indent=1)
print(json.dumps(dict(owned_path=rep['owned_path'], failures=rep['failures'][:8], n_fail=len(rep['failures']), capacity=rep['capacity'], svd=rep['svd_retry'], injection=rep['injection'],
      compress=[(c['kind'], c['shape'], c['seed1'].get('found_rank'), c['seed1']['status'], '%.1e' % c['seed1'].get('relative_spectral_error', -1), round(c['seed1']['traced_peak_mib'], 1), round(c['seed1']['seconds'], 3)) for c in rep['compress']],
      inverse=[(e['n'], e['tolerance'], e['max_rank'], round(e['traced_peak_mib'], 1), round(e['seconds'], 2), {k: '%.1e' % v['relative_error'] for k, v in e['apply'].items()}, e.get('storage_cap')) for e in rep['inverse']]), indent=1))
