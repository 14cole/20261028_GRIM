"""Implementation-risk tests of the support-aware QR research patch, through linalg.sweep.solve with a dense LU factor.
usage: syn3.py PATCHED_GHOST_ROOT OUT.json
Variants: base (flag off), patch (factor.support_qr = True), patch+rescale (in-memory prototype: before each batch, rows whose retained
basis entries are all exactly zero take the current batch's row maximum as their scale)."""
import json, sys, warnings, tracemalloc
import numpy as np
root, out = sys.argv[1:3]; sys.path.insert(0, root)
from ghost_backend.linalg import sweep
from ghost_backend.linalg.dense import DenseFactor
rng = np.random.default_rng(11); log = {}
def cplx(*s): return rng.normal(size=s) + 1j*rng.normal(size=s)
def system(n, cond=1e2, row_scale=None):
    u, _ = np.linalg.qr(cplx(n, n)); v, _ = np.linalg.qr(cplx(n, n)); a = (u*np.logspace(0, -np.log10(cond), n)) @ v.conj().T
    return a if row_scale is None else a*row_scale[:, None]
def waves(n, count, rows, phase=0., terms=5):
    b = np.zeros((n, count), complex); m = int(rows.sum()); t = np.linspace(0, 1, m)[:, None]; s = phase + np.linspace(0, 1, count)[None, :]
    b[rows] = sum(np.exp(1j*(j+1)*(3*t*np.cos(2*np.pi*s)+2*t**2*np.sin(2*np.pi*s)))/(j+1)**2 for j in range(terms)); return b
def rescale(state, b):
    if state.scale is None or state.q is None: return 0
    peak = np.max(abs(b), axis=1); rows = (peak > 0) & ~np.any(state.q, axis=1) & (state.scale != peak)
    state.scale[rows] = peak[rows]; return int(rows.sum())
def sweep_run(a, blocks, variant, setting='on', capacity=256):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore'); f = DenseFactor(a.copy()); f.support_qr = variant != 'base'; state = sweep.SweepBasis(capacity)
        w = dict(phys=0., equil=0., fwd=0., rescaled=0)
        for b in blocks:
            if variant == 'patch+rescale': w['rescaled'] += rescale(state, b)
            x = sweep.solve(f, b, state, setting); ref = np.linalg.solve(a, b); p, s = f.backward_errors_by_column(x, b, b - a @ x)
            nz = np.linalg.norm(ref, axis=0) > 0
            w['phys'] = max(w['phys'], float(p.max())); w['equil'] = max(w['equil'], float(s.max()))
            w['fwd'] = max(w['fwd'], float(np.max(np.linalg.norm((x-ref)[:, nz], axis=0)/np.linalg.norm(ref[:, nz], axis=0))))
        ev = f.event.get('sweep_compression', {})
        w.update(accepted=ev.get('accepted_batches'), fallback_batches=ev.get('fallback_batches'), fallback_columns=ev.get('fallback_columns'), solved=ev.get('solved_columns'), input=ev.get('input_columns'),
                 support_attempts=ev.get('support_qr_attempts', 0), restarts=ev.get('basis_restarts', 0)); return w
def case(name, a, blocks, **k):
    row = {v: sweep_run(a, blocks, v, **k) for v in ('base', 'patch', 'patch+rescale')}; log.setdefault('cases', {})[name] = row
    print(name, flush=True); [print('   %-14s' % v, {q: ('%.2e' % z if isinstance(z, float) else z) for q, z in row[v].items()}) for v in row]
n = 1000; top = np.arange(n) < 400; bot = ~top; allr = np.ones(n, bool); a = system(n); small = system(n, row_scale=np.where(top, 1e-8, 1.))
# 1 frozen row scale
for t in (1e-3, 1e-6, 1e-10):
    b2 = waves(n, 144, bot, .3); b2[top] = t*waves(n, 144, top, .3)[top]
    case('frozen scale: batch 2 has entries %g in rows zero in batch 1; unit matrix rows' % t, a, [waves(n, 144, bot), b2])
    case('frozen scale: same, those matrix rows x 1e-8 (entries %g)' % t, small, [waves(n, 144, bot), b2])
b2 = waves(n, 144, allr, .3); b2[top] *= 1e6
case('frozen scale: batch 2 has entries 1e6 in rows zero in batch 1', a, [waves(n, 144, bot), b2])
case('three batches: zero-row set A, then B, then A+B, matrix rows x 1e-8 on top block', small, [waves(n, 144, bot), waves(n, 144, top, .2)*1e-4, waves(n, 144, allr, .5)])
# 2 fewer active rows than columns (patch defers to the original routine)
few = np.zeros(n, bool); few[500:600] = True
case('100 active rows, 144 columns, rank 20', a, [waves(n, 144, few, p, terms=2) for p in (0, .3)])
fz = np.zeros(n, bool); fz[900:] = True
case('100 active rows (last), zero rows first, those matrix rows x 1e-8, 144 columns', system(n, row_scale=np.where(np.arange(n) < 900, 1e-8, 1.)), [waves(n, 144, fz, p, terms=2) for p in (0, .3)])
case('100 active rows, 96 columns (rows >= columns), zero-row matrix rows x 1e-8', system(n, row_scale=np.where(np.arange(n) < 900, 1e-8, 1.)), [waves(n, 96, fz, p, terms=2) for p in (0, .3)])
# 3 restart of the retained basis
case('capacity 40: basis exhausted and restarted, zero-row matrix rows x 1e-8', small, [waves(n, 72, bot, p, terms=4) for p in (0, .13, .31, .47, .64, .8)], capacity=40)
# 4 near-zero support
b = waves(n, 144, bot); b[top] = np.nextafter(0., 1.)*(1+1j)
case('denormal entries in the otherwise-zero rows', small, [b, np.roll(b, 5, axis=1)])
b = waves(n, 144, bot); b[5, 7] = 1e-30
case('one entry 1e-30 in one otherwise-zero row', small, [b, np.roll(b, 5, axis=1)])
# 5 cancellation and MemoryError at every checkpoint / allocation inside the proposal
def inject(kind):
    res = []
    for target in range(0, 12):
        f = DenseFactor(small.copy()); f.support_qr = True; state = sweep.SweepBasis(256); b1 = waves(n, 144, bot); b2 = waves(n, 144, bot, .3)
        sweep.solve(f, b1, state, 'on'); q0, x0, s0 = state.q.copy(), state.x.copy(), state.scale.copy(); calls = [0]
        if kind == 'cancel':
            def cp():
                calls[0] += 1
                if calls[0] == target + 1: raise InterruptedError('cancel')
            f.checkpoint = cp
        else:
            orig = sweep._sweep_qr
            def failing(*a_, **k_):
                calls[0] += 1
                if calls[0] == target + 1: raise MemoryError('injected')
                return orig(*a_, **k_)
            sweep._sweep_qr = failing
        try:
            sweep.solve(f, b2, state, 'on'); raised = None
        except (InterruptedError, MemoryError) as exc: raised = type(exc).__name__
        finally:
            f.checkpoint = lambda: None
            if kind != 'cancel': sweep._sweep_qr = orig
        intact = state.q is not None and state.q.shape == q0.shape and np.array_equal(state.q, q0) and np.array_equal(state.x, x0) and np.array_equal(state.scale, s0)
        x = sweep.solve(f, b2, state, 'on'); p, s = f.backward_errors_by_column(x, b2, b2 - small @ x)
        res.append(dict(point=target, raised=raised, basis_unchanged_after_exception=bool(intact) if raised else None, retry_equilibrated=float(s.max()), retry_physical=float(p.max())))
        if raised is None: break
    return res
log['cancel'] = inject('cancel'); log['memory_error'] = inject('memory')
for k in ('cancel', 'memory_error'): print(k, [(r['point'], r['raised'], r['basis_unchanged_after_exception'], '%.1e' % r['retry_equilibrated']) for r in log[k]])
# 6 live workspace of one reconstruction call, in units of one batch (16 n c bytes); factor solves excluded by subtraction of a direct solve
def workspace(variant, rows, n=4000, c=256):
    a4 = system(n); f = DenseFactor(a4.copy()); f.support_qr = variant == 'patch'; state = sweep.SweepBasis(256); b = waves(n, c, rows)
    tracemalloc.start(); sweep.solve(f, b, state, 'on'); _, peak1 = tracemalloc.get_traced_memory(); tracemalloc.stop()
    b2 = waves(n, c, rows, .3); tracemalloc.start(); sweep.solve(f, b2, state, 'on'); _, peak2 = tracemalloc.get_traced_memory(); tracemalloc.stop()
    return round(peak1/(16*n*c), 2), round(peak2/(16*n*c), 2)
n4 = 4000; ws = {}
for label, rows in (('full support', np.ones(n4, bool)), ('one zero row', np.arange(n4) != 0), ('one third zero rows', np.arange(n4) >= n4//3), ('90% zero rows', np.arange(n4) >= int(.9*n4))):
    ws[label] = dict(base=workspace('base', rows), patch=workspace('patch', rows)); print('workspace (first batch, second batch) in batch units:', label, ws[label], flush=True)
log['workspace_in_batch_units'] = ws
json.dump(log, open(out, 'w'), indent=1)
