"""MemoryError / cancellation injected inside the support-aware proposal, first batch and later batch. usage: syn4.py PATCHED_GHOST_ROOT OUT.json"""
import json, sys, warnings
import numpy as np
root, out = sys.argv[1:3]; sys.path.insert(0, root)
from ghost_backend.linalg import sweep
from ghost_backend.linalg.dense import DenseFactor
rng = np.random.default_rng(11)
def cplx(*s): return rng.normal(size=s) + 1j*rng.normal(size=s)
def waves(n, count, rows, phase=0., terms=5):
    b = np.zeros((n, count), complex); m = int(rows.sum()); t = np.linspace(0, 1, m)[:, None]; s = phase + np.linspace(0, 1, count)[None, :]
    b[rows] = sum(np.exp(1j*(j+1)*(3*t*np.cos(2*np.pi*s)+2*t**2*np.sin(2*np.pi*s)))/(j+1)**2 for j in range(terms)); return b
n = 1000; top = np.arange(n) < 400; bot = ~top
u, _ = np.linalg.qr(cplx(n, n)); v, _ = np.linalg.qr(cplx(n, n)); a = ((u*np.logspace(0, -2, n)) @ v.conj().T)*np.where(top, 1e-8, 1.)[:, None]
res = []
warnings.simplefilter('ignore')
for where in ('first batch', 'second batch (new content)'):
    for kind, target_name in (('MemoryError', '_sweep_qr'), ('MemoryError', '_qr_basis'), ('InterruptedError', '_sweep_qr'), ('InterruptedError', '_qr_basis'), ('ValueError', '_qr_basis')):
        f = DenseFactor(a.copy()); f.support_qr = True; state = sweep.SweepBasis(256); b1 = waves(n, 144, bot); b2 = waves(n, 144, bot, .37, terms=9)*np.linspace(1, 3, n)[:, None]
        if where.startswith('second'): sweep.solve(f, b1, state, 'on'); target = b2
        else: target = b1
        before = None if state.q is None else (state.q.copy(), state.x.copy(), state.scale.copy()); orig = getattr(sweep, target_name); hit = [0]
        def failing(*a_, **k_):
            hit[0] += 1; raise {'MemoryError': MemoryError, 'InterruptedError': InterruptedError, 'ValueError': ValueError}[kind]('injected')
        setattr(sweep, target_name, failing)
        try: x = sweep.solve(f, target, state, 'on'); raised = None
        except BaseException as exc: raised = type(exc).__name__; x = None
        finally: setattr(sweep, target_name, orig)
        if before is None: intact = state.q is None or state.q.shape[1] == 0
        else: intact = state.q is not None and state.q.shape == before[0].shape and np.array_equal(state.q, before[0]) and np.array_equal(state.x, before[1]) and np.array_equal(state.scale, before[2])
        ok = None
        if x is not None: ok = float(f.backward_errors_by_column(x, target, target - a @ x)[1].max())
        x2 = sweep.solve(f, target, state, 'on'); retry = float(f.backward_errors_by_column(x2, target, target - a @ x2)[1].max())
        row = dict(where=where, injected=kind, into=target_name, injection_reached=hit[0] > 0, propagated_as=raised, basis_unchanged=bool(intact), delivered_equilibrated_when_swallowed=ok, retry_equilibrated=retry,
                   scale_frozen_before_failure=state.scale is not None)
        res.append(row); print(row, flush=True)
json.dump(res, open(out, 'w'), indent=1)
