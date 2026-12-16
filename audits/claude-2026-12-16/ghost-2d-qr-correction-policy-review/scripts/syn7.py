# Research prototype, in memory only: instead of discarding the retained basis when a silent row becomes active, give
# that row its scale now (its basis row is exactly zero, so the basis stays orthonormal and valid).  Compared with patch 01.
# usage: syn7.py GHOST_ROOT OUT.json
import json, sys, warnings, types
import numpy as np
root, out = sys.argv[1:3]; sys.path.insert(0, root)
from ghost_backend.linalg import sweep as base
from ghost_backend.linalg.dense import DenseFactor
src = open(base.__file__).read()
old = """    elif track and (state.inactive is None or (
            state.inactive.any() and np.any(state.inactive & np.any(rhs, axis=1)))):"""
new = """    elif track and state.inactive is not None and state.inactive.any() and np.any(state.inactive & np.any(rhs, axis=1)) and not np.any(state.q[state.inactive & np.any(rhs, axis=1)]):
        woke = state.inactive & np.any(rhs, axis=1)
        state.scale[woke] = np.max(abs(rhs[woke]), axis=1); state.inactive[woke] = False
        evidence['support_rescaled_rows'] = evidence.get('support_rescaled_rows', 0) + int(woke.sum())
    elif track and (state.inactive is None or (
            state.inactive.any() and np.any(state.inactive & np.any(rhs, axis=1)))):"""
assert src.count(old) == 1
proto = types.ModuleType('sweep_proto'); proto.__file__ = base.__file__; proto.__package__ = base.__package__
exec(compile(src.replace(old, new), 'sweep_proto', 'exec'), proto.__dict__)
rng = np.random.default_rng(11); log = {}; warnings.simplefilter('ignore')
def cplx(*s): return rng.normal(size=s) + 1j*rng.normal(size=s)
def system(n, weak=None, cond=1e2):
    u, _ = np.linalg.qr(cplx(n, n)); v, _ = np.linalg.qr(cplx(n, n)); a = (u*np.logspace(0, -np.log10(cond), n)) @ v.conj().T
    return a if weak is None else a*np.where(weak, 1e-8, 1.)[:, None]
def waves(n, count, rows, phase=0., terms=5):
    b = np.zeros((n, count), complex); m = int(rows.sum()); t = np.linspace(0, 1, m)[:, None]; s = phase + np.linspace(0, 1, count)[None, :]
    b[rows] = sum(np.exp(1j*(j+1)*(3*t*np.cos(2*np.pi*s)+2*t**2*np.sin(2*np.pi*s)))/(j+1)**2 for j in range(terms)); return b
def run(mod, a, blocks, on, capacity=256):
    f = DenseFactor(a.copy())
    if on: f.support_qr = True
    state = mod.SweepBasis(capacity); w = dict(equil=0., phys=0., zero_row_leak=0.)
    for b in blocks:
        x = mod.solve(f, b, state, 'on'); r = b - a @ x; p, s = f.backward_errors_by_column(x, b, r); w['equil'] = max(w['equil'], float(s.max())); w['phys'] = max(w['phys'], float(p.max()))
    ev = f.event.get('sweep_compression', {})
    w.update({k: ev.get(k, 0) for k in ('accepted_batches', 'fallback_batches', 'solved_columns', 'input_columns', 'support_restarts', 'support_rescaled_rows', 'basis_restarts')}); return w
def case(name, a, blocks, **k):
    row = dict(off=run(base, a, blocks, False, **k), patch01=run(base, a, blocks, True, **k), prototype=run(proto, a, blocks, True, **k)); log[name] = row
    print(name, flush=True); [print('   %-9s' % v, {q: ('%.1e' % z if isinstance(z, float) else z) for q, z in row[v].items()}) for v in row]
n = 1000; top = np.arange(n) < 400; bot = ~top; weak = system(n, top); half1 = np.arange(n) < 500; half2 = ~half1
case('C1 support alternates between two disjoint halves, 6 batches', system(n), [waves(n, 96, half1 if i % 2 == 0 else half2, .1*i) for i in range(6)])
case('C1w same, first half weak rows (1e-8)', system(n, half1), [waves(n, 96, half1 if i % 2 == 0 else half2, .1*i) for i in range(6)])
grow = [np.arange(n) >= n - 150*(i+1) for i in range(6)]
case('C2 support grows by 150 rows per batch', system(n, np.arange(n) < 100), [waves(n, 96, g, .02*i) for i, g in enumerate(grow)])
case('C3 support shrinks by 150 rows per batch', system(n, np.arange(n) < 100), [waves(n, 96, g, .02*i) for i, g in enumerate(grow[::-1])])
for t in (1e-3, 1e-10):
    b2 = waves(n, 144, bot, .3); b2[top] = t*waves(n, 144, top, .3)[top]
    case('B silent weak rows receive entries %g in batch 2, batch 3 same support' % t, weak, [waves(n, 144, bot), b2, np.roll(b2, 7, axis=1)])
b2 = waves(n, 144, bot, .3); b2[5, 7] = 1e-30
case('B one entry 1e-30 appears in one silent row in batch 2', weak, [waves(n, 144, bot), b2, waves(n, 144, bot, .6)])
case('A stable support (control)', weak, [waves(n, 144, bot, p) for p in (0, .3, .6)])
case('E capacity 40, 6 batches', weak, [waves(n, 72, bot, p, terms=4) for p in (0, .13, .31, .47, .64, .8)], capacity=40)
json.dump(log, open(out, 'w'), indent=1)
