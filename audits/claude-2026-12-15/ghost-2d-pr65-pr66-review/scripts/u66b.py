"""Does each accounted step of the inverse construction really stay inside what it declares? And where is the allocation peak?
usage: u66b.py GHOST_ROOT OUT.json
For every ledger step (Construction.step / the block-level stand-in), tracemalloc measures the growth of traced memory inside the step
and compares it with the declared `additional` bytes. Runs unchanged on main and on the PR. In-memory patches only.
Part 1: compress_sampled through _RangeBlock, dense stand-in operator (its matrix is allocated before tracing starts): whole-call peak,
        peak of the final phase (from 'projected inverse block' on), per-step measured/declared.
Part 2: whole HMatrixSystem on a synthetic operator of adjustable rank: per-label worst measured/declared ratio, traced construction peak."""
import json, sys, time, tracemalloc
from contextlib import contextmanager
from types import SimpleNamespace
import numpy as np
root, out = sys.argv[1:3]; sys.path.insert(0, root)
from ghost_backend.compressed.hmatrix_factor import _RangeBlock, HMatrixSystem
from ghost_backend.compressed.hmatrix import HMatrixOperator
from ghost_backend.compressed import construction as cons
from ghost_backend.linalg import hierarchical as hf
def z(rng, m, n): return rng.normal(size=(m, n)) + 1j*rng.normal(size=(m, n))
class Operator:
    def __init__(self, value): self.value = value
    def _within(self, *a): return {}
    def range_workspace_bytes(self, *a, **k): return 0
    def range_matmul(self, r0, r1, c0, c1, x, adjoint=False, **k): return self.value.conj().T @ x if adjoint else self.value @ x
class Meter:
    """Ledger stand-in. Measures traced growth inside every step; nested steps propagate their peak outwards."""
    def __init__(self): self.rows = []; self.stack = []; self.final_from = None; self.final_peak = 0
    @contextmanager
    def step(self, label, additional, *live):
        if label == 'projected inverse block' and self.final_from is None: self.final_from = tracemalloc.get_traced_memory()[0]
        start = tracemalloc.get_traced_memory()[0]; tracemalloc.reset_peak(); self.stack.append(0)
        try: yield
        finally:
            peak = max(tracemalloc.get_traced_memory()[1], self.stack.pop()); tracemalloc.reset_peak()
            if self.stack: self.stack[-1] = max(self.stack[-1], peak)
            if self.final_from is not None: self.final_peak = max(self.final_peak, peak)
            self.rows.append((label, int(additional), int(peak-start)))
rep = dict(owned_path=hasattr(_RangeBlock, 'project_adjoint'), compress=[], system=[])
for m, n, rank in [(1500, 1400, 384), (3000, 3000, 384), (3000, 3000, 800), (2000, 6000, 300), (6000, 2000, 300), (4000, 4000, 100), (1200, 1200, 600)]:
    rng = np.random.default_rng(m+n+rank); a = z(rng, m, rank) @ z(rng, rank, n); scale = np.linalg.norm(a, 2)
    blk = _RangeBlock(Operator(a), 0, m, 0, n, lambda: None); meter = Meter(); blk.construction = meter
    tracemalloc.start(); t0 = time.perf_counter(); c0 = time.process_time()
    left, right, error = hf.compress_sampled(blk, 1e-10*scale, 2048, np.random.default_rng(3))
    seconds = time.perf_counter()-t0; cpu = time.process_time()-c0; current, _ = tracemalloc.get_traced_memory(); tracemalloc.stop()
    whole = max(r[2] for r in meter.rows)  # largest growth inside any single step
    worst = max(meter.rows, key=lambda r: r[2]/max(r[1], 1))
    by = {}
    for label, add, got in meter.rows: by[label] = max(by.get(label, (0, 0)), (got, add))
    rep['compress'].append(dict(shape=[m, n], rank=rank, found=int(left.shape[1]), seconds=seconds, cpu=cpu, retained_mib=(left.nbytes+right.nbytes)/2**20,
        final_phase_peak_mib=(meter.final_peak-meter.final_from)/2**20, per_label_mib={k: [v[0]/2**20, v[1]/2**20] for k, v in by.items()},
        worst_ratio=worst[2]/max(worst[1], 1), worst_label=worst[0], exceeded=[r for r in meter.rows if r[2] > r[1]+16384], max_excess_bytes=max(r[2]-r[1] for r in meter.rows),
        relative_error=float(np.linalg.norm(a-left @ right, 2)/scale)))
    print(json.dumps(rep['compress'][-1])[:600], flush=True)
def synth(n, leaf, kwave, seed):
    """Points on a lobed closed curve in scrambled order; oscillatory kernel, block ranks grow with kwave."""
    r = np.random.default_rng(seed); t = np.sort(r.random(n))*2*np.pi; t = t[r.permutation(n)]
    xy = np.column_stack([np.cos(t)*(1+.3*np.cos(3*t)), .6*np.sin(t)]); d = np.linalg.norm(xy[:, None]-xy[None, :], axis=2)
    m = np.exp(-(.2+1j*kwave)*d)/np.sqrt(d+.05)*(1+.5*np.sin(t)[:, None]) + np.diag(40+10*np.cos(t)); del d
    def fetch(rows, columns):
        raw = m[np.ix_(rows, columns)]; return raw, np.zeros(raw.shape)
    return m, xy, HMatrixOperator(SimpleNamespace(n=n, get_with_error=fetch), xy, leaf=leaf)
real_step = cons.Construction.step
records = []
@contextmanager
def measured(self, label, additional, *live):
    with real_step(self, label, additional, *live):
        start = tracemalloc.get_traced_memory()[0]; tracemalloc.reset_peak(); stack.append(0)
        try: yield
        finally:
            peak = max(tracemalloc.get_traced_memory()[1], stack.pop()); tracemalloc.reset_peak()
            if stack: stack[-1] = max(stack[-1], peak)
            grand[0] = max(grand[0], peak); records.append((label, int(additional), int(peak-start)))
cons.Construction.step = measured
for n, leaf, width in [(2400, 64, 7.), (2400, 64, 120.), (4000, 96, 60.), (4000, 96, 300.), (6000, 128, 300.)]:
    try:
        m, xy, op = synth(n, leaf, width, n+leaf)
    except Exception as exc:
        rep['system'].append(dict(n=n, error='%s: %s' % (type(exc).__name__, str(exc)[:200]))); continue
    records.clear(); stack = []; grand = [0]
    tracemalloc.start(); base = tracemalloc.get_traced_memory()[0]; t0 = time.perf_counter(); c0 = time.process_time()
    try:
        system = HMatrixSystem(op, xy, 1e-10, 4*1024**3, None); err = None
    except Exception as exc:
        system = None; err = '%s: %s' % (type(exc).__name__, str(exc)[:200])
    seconds = time.perf_counter()-t0; cpu = time.process_time()-c0; tracemalloc.stop()
    by = {}
    for label, add, got in records:
        cur = by.setdefault(label, dict(count=0, max_measured=0, max_declared=0, worst_ratio=0., exceeded=0, exceeded_by_more_than_16k=0, max_excess_bytes=0))
        cur['count'] += 1; cur['max_measured'] = max(cur['max_measured'], got); cur['max_declared'] = max(cur['max_declared'], add)
        cur['worst_ratio'] = max(cur['worst_ratio'], got/max(add, 1)); cur['exceeded'] += got > add; cur['exceeded_by_more_than_16k'] += got > add+16384; cur['max_excess_bytes'] = max(cur['max_excess_bytes'], got-add)
    e = dict(n=n, leaf=leaf, kwave=width, error=err, seconds=seconds, cpu=cpu, steps=len(records), traced_peak_above_start_mib=(grand[0]-base)/2**20, labels=by)
    if system is not None:
        ev = system.evidence; b = np.random.default_rng(1).normal(size=(n, 3))+0j
        x = system.apply(b, solve=True); e.update(bytes=ev.get('bytes'), max_rank=ev.get('max_rank'), range_blocks=ev.get('range_blocks'), direct_qr_blocks=ev.get('direct_qr_blocks'),
            peak_accounted_mib=ev.get('construction', {}).get('peak_accounted_build_bytes', 0)/2**20, residual=float(np.linalg.norm(m @ x-b)/np.linalg.norm(b)))
    rep['system'].append(e); print(json.dumps({k: v for k, v in e.items() if k != 'labels'}), flush=True)
json.dump(rep, open(out, 'w'), indent=1)
