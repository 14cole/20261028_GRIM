"""Patch 01 (support-aware angular QR) through linalg.sweep.solve with the dense factor.  usage: syn6.py PATCH01_ROOT OUT.json
'off' = factor without the support_qr attribute (original behaviour inside the patched tree), 'on' = factor.support_qr = True."""
import json, sys, warnings, tracemalloc
import numpy as np
root, out = sys.argv[1:3]; sys.path.insert(0, root)
from ghost_backend.linalg import sweep
from ghost_backend.linalg.dense import DenseFactor
rng = np.random.default_rng(11); log = {}; warnings.simplefilter('ignore')
def cplx(*s): return rng.normal(size=s) + 1j*rng.normal(size=s)
def system(n, weak=None, cond=1e2):
    u, _ = np.linalg.qr(cplx(n, n)); v, _ = np.linalg.qr(cplx(n, n)); a = (u*np.logspace(0, -np.log10(cond), n)) @ v.conj().T
    return a if weak is None else a*np.where(weak, 1e-8, 1.)[:, None]
def waves(n, count, rows, phase=0., terms=5):
    b = np.zeros((n, count), complex); m = int(rows.sum()); t = np.linspace(0, 1, m)[:, None]; s = phase + np.linspace(0, 1, count)[None, :]
    b[rows] = sum(np.exp(1j*(j+1)*(3*t*np.cos(2*np.pi*s)+2*t**2*np.sin(2*np.pi*s)))/(j+1)**2 for j in range(terms)); return b
def sweep_run(a, blocks, on, capacity=256, keep=False):
    f = DenseFactor(a.copy())
    f.support_qr = bool(on)
    state = sweep.SweepBasis(capacity); w = dict(equil=0., phys=0.); xs = []
    for b in blocks:
        x = sweep.solve(f, b, state, 'on'); p, s = f.backward_errors_by_column(x, b, b - a @ x); w['equil'] = max(w['equil'], float(s.max())); w['phys'] = max(w['phys'], float(p.max()))
        if keep: xs.append(x)
    ev = f.event.get('sweep_compression', {})
    w.update({k: ev.get(k, 0) for k in ('accepted_batches', 'fallback_batches', 'fallback_columns', 'solved_columns', 'input_columns', 'support_qr_attempts', 'support_restarts', 'support_extensions', 'qr_memory_refusals', 'basis_restarts', 'reused_basis_batches')})
    return (w, xs) if keep else w
def case(name, a, blocks, **k):
    row = dict(off=sweep_run(a, blocks, False, **k), on=sweep_run(a, blocks, True, **k)); log.setdefault('cases', {})[name] = row
    print(name, flush=True); [print('   %-4s' % v, {q: ('%.1e' % z if isinstance(z, float) else z) for q, z in row[v].items()}) for v in row]
n = 1000; top = np.arange(n) < 400; bot = ~top; allr = np.ones(n, bool); plain = system(n); weak = system(n, top)
# A  weak zero rows, stable support
case('A1 stable support, 3 batches, zero-excitation rows weak (1e-8)', weak, [waves(n, 144, bot, p) for p in (0, .3, .6)])
case('A2 same, unit rows', plain, [waves(n, 144, bot, p) for p in (0, .3, .6)])
# B  previously silent rows become active
for t in (1e-3, 1e-6, 1e-10):
    b2 = waves(n, 144, bot, .3); b2[top] = t*waves(n, 144, top, .3)[top]
    case('B silent rows receive entries %g in batch 2 (weak rows), then batch 3 same support' % t, weak, [waves(n, 144, bot), b2, np.roll(b2, 7, axis=1)])
b2 = waves(n, 144, bot, .3); b2[5, 7] = 1e-30
case('B one entry 1e-30 appears in one silent row in batch 2', weak, [waves(n, 144, bot), b2, waves(n, 144, bot, .6)])
# C  support alternates every batch: A, B, A, B, A, B (each batch excites rows silent in the previous reset)
half1 = np.arange(n) < 500; half2 = ~half1; weak2 = system(n, None)
case('C1 support alternates between two disjoint halves, 6 batches', weak2, [waves(n, 96, half1 if i % 2 == 0 else half2, .1*i) for i in range(6)])
grow = [np.arange(n) >= n - 150*(i+1) for i in range(6)]
case('C2 support grows by 150 rows per batch, 6 batches (same angular content)', system(n, np.arange(n) < 100), [waves(n, 96, g, .02*i) for i, g in enumerate(grow)])
case('C3 support shrinks by 150 rows per batch, 6 batches', system(n, np.arange(n) < 100), [waves(n, 96, g, .02*i) for i, g in enumerate(grow[::-1])])
# D  fewer active rows than columns
for m, c, terms in ((100, 144, 2), (100, 256, 2), (40, 144, 9), (3, 144, 1), (1, 64, 1)):
    rows = np.zeros(n, bool); rows[n-m:] = True; case('D %d active rows, %d columns' % (m, c), system(n, ~rows), [waves(n, c, rows, p, terms) for p in (0, .3)])
# E  restart of the retained basis
case('E capacity 40, 6 batches, weak zero rows', weak, [waves(n, 72, bot, p, terms=4) for p in (0, .13, .31, .47, .64, .8)], capacity=40)
# F  near-zero rows
b = waves(n, 144, bot); b[top] = np.nextafter(0., 1.)*(1+1j); case('F denormal entries in otherwise-zero rows', weak, [b, np.roll(b, 5, axis=1)])
# G  full support: results must be bit-identical with and without the attribute
(wo, xo), (wn, xn) = sweep_run(plain, [waves(n, 144, allr, p) for p in (0, .3, .6)], False, keep=True), sweep_run(plain, [waves(n, 144, allr, p) for p in (0, .3, .6)], True, keep=True)
log['full_support_bit_identical'] = bool(all(np.array_equal(p, q) for p, q in zip(xo, xn))); print('G full support bit-identical:', log['full_support_bit_identical'], wn)
(wo, xo), (wn, xn) = sweep_run(plain, [waves(n, 256, allr, p) for p in (0, .3)], False, keep=True), sweep_run(plain, [waves(n, 256, allr, p) for p in (0, .3)], True, keep=True)
log['full_support_bit_identical_256'] = bool(all(np.array_equal(p, q) for p, q in zip(xo, xn))); print('G full support, 256 columns (sampled proposal) bit-identical:', log['full_support_bit_identical_256'])
# H  injections: where, what, into which routine
class Ledger:
    def __init__(self, fail_at): self.calls = 0; self.fail_at = fail_at; self.requests = []
    def require_additional(self, nbytes, what):
        self.calls += 1; self.requests.append((int(nbytes), what))
        if self.calls == self.fail_at: raise MemoryError('injected refusal: '+what)
from ghost_backend.execution import memory_budget
inj = []
for where in ('first batch', 'later batch'):
    for kind in ('MemoryError in _sweep_qr', 'InterruptedError in _sweep_qr', 'ValueError in _qr_basis', 'ledger refusal 1 (active rows)', 'ledger refusal 2 (basis expansion)'):
        f = DenseFactor(weak.copy()); f.support_qr = True; state = sweep.SweepBasis(256); b1 = waves(n, 144, bot); b2 = waves(n, 144, bot, .37, terms=9)*np.linspace(1, 3, n)[:, None]
        if where == 'later batch': sweep.solve(f, b1, state, 'on'); target = b2
        else: target = b1
        before = None if state.q is None else (state.q.copy(), state.x.copy(), state.scale.copy()); hit = [0]; restore = []
        if kind.startswith('ledger'):
            led = Ledger(int(kind.split()[2])); orig = memory_budget.current; memory_budget.current = lambda: led; restore.append(lambda: setattr(memory_budget, 'current', orig))
        else:
            name = kind.split()[-1]; orig_fn = getattr(sweep, name); exc = dict(MemoryError=MemoryError, InterruptedError=InterruptedError, ValueError=ValueError)[kind.split()[0]]
            def failing(*a_, **k_): hit[0] += 1; raise exc('injected')
            setattr(sweep, name, failing); restore.append(lambda name=name, orig_fn=orig_fn: setattr(sweep, name, orig_fn))
        try: x = sweep.solve(f, target, state, 'on'); raised = None
        except BaseException as e: raised = type(e).__name__; x = None
        finally: [r() for r in restore]
        if kind.startswith('ledger'): hit[0] = led.calls
        intact = (state.q is None or state.q.shape[1] == 0) if before is None else (state.q is not None and state.q.shape == before[0].shape and np.array_equal(state.q, before[0]) and np.array_equal(state.x, before[1]) and np.array_equal(state.scale, before[2]))
        ok = None if x is None else float(f.backward_errors_by_column(x, target, target - weak @ x)[1].max())
        x2 = sweep.solve(f, target, state, 'on'); retry = float(f.backward_errors_by_column(x2, target, target - weak @ x2)[1].max())
        ev_ = f.event.get('sweep_compression', {}); row = dict(refusals=ev_.get('qr_memory_refusals', 0), last_refusal=ev_.get('qr_last_refusal'), fallback_batches=ev_.get('fallback_batches'), solved=ev_.get('solved_columns'), where=where, injected=kind, reached=hit[0], propagated_as=raised, basis_unchanged=bool(intact), delivered_equilibrated_if_absorbed=ok, retry_equilibrated=retry, ledger_requests=led.requests if kind.startswith('ledger') else None)
        inj.append(row); print('H', {k: v for k, v in row.items() if k != 'ledger_requests'}, row['ledger_requests'], flush=True)
log['injection'] = inj
# I  failed first batch followed by a DIFFERENT batch (other support)
f = DenseFactor(weak.copy()); f.support_qr = True; state = sweep.SweepBasis(256); orig_fn = sweep._sweep_qr
def failing(*a_, **k_): raise MemoryError('injected')
sweep._sweep_qr = failing
try: sweep.solve(f, waves(n, 144, bot), state, 'on')
except MemoryError: pass
finally: sweep._sweep_qr = orig_fn
b = waves(n, 144, allr, .2); b[top] *= 1e-6; x = sweep.solve(f, b, state, 'on'); ev = f.event['sweep_compression']
log['failed_first_then_other_support'] = dict(equilibrated=float(f.backward_errors_by_column(x, b, b - weak @ x)[1].max()), support_restarts=ev.get('support_restarts', 0), fallback_columns=ev.get('fallback_columns'), solved=ev.get('solved_columns'))
print('I', log['failed_first_then_other_support'])
# J  live workspace of one call in units of one batch
def workspace(on, rows, n=4000, c=256):
    a4 = system(n); f = DenseFactor(a4.copy())
    f.support_qr = bool(on)
    state = sweep.SweepBasis(256); peaks = []
    for ph in (0., .3):
        b = waves(n, c, rows, ph); tracemalloc.start(); sweep.solve(f, b, state, 'on'); peaks.append(round(tracemalloc.get_traced_memory()[1]/(16*n*c), 2)); tracemalloc.stop()
    return peaks
n4 = 4000; ws = {}
for label, rows in (('full support', np.ones(n4, bool)), ('one zero row', np.arange(n4) != 0), ('one third zero rows', np.arange(n4) >= n4//3), ('90% zero rows', np.arange(n4) >= int(.9*n4))):
    ws[label] = dict(off=workspace(False, rows), on=workspace(True, rows)); print('J workspace [first, later] batch units:', label, ws[label], flush=True)
log['workspace_batch_units'] = ws

# K  real allocation failure inside the support path (gather of active rows, or the zero-filled expansion), and cancellation at each checkpoint
class NP:
    def __init__(self, fail): self.fail = fail; self.count = 0
    def __getattr__(self, name): return getattr(np, name)
    def zeros(self, *a_, **k_):
        if k_.get('order') == 'F' and self.fail == 'expansion': self.count += 1; raise MemoryError('injected allocation failure (expansion)')
        return np.zeros(*a_, **k_)
alloc = []
for where in ('first batch', 'later batch'):
    for kind in ('expansion', 'cancel@1', 'cancel@2', 'cancel@3', 'cancel@4'):
        f = DenseFactor(weak.copy()); f.support_qr = True; state = sweep.SweepBasis(256); b1 = waves(n, 144, bot); b2 = waves(n, 144, bot, .37, terms=9)*np.linspace(1, 3, n)[:, None]
        if where == 'later batch': sweep.solve(f, b1, state, 'on'); target = b2
        else: target = b1
        before = None if state.q is None else (state.q.copy(), state.x.copy(), state.scale.copy()); calls = [0]
        if kind == 'expansion': sweep.np = NP('expansion')
        else:
            at = int(kind.split('@')[1]); orig_cp = f.checkpoint
            def cp(): 
                calls[0] += 1
                if calls[0] == at: raise InterruptedError('injected cancellation')
            f.checkpoint = cp
        try: x = sweep.solve(f, target, state, 'on'); raised = None
        except BaseException as e: raised = type(e).__name__
        finally: sweep.np = np
        if kind != 'expansion': f.checkpoint = orig_cp
        intact = (state.q is None or state.q.shape[1] == 0) if before is None else (state.q is not None and state.q.shape == before[0].shape and np.array_equal(state.q, before[0]) and np.array_equal(state.x, before[1]) and np.array_equal(state.scale, before[2]))
        x2 = sweep.solve(f, target, state, 'on'); retry = float(f.backward_errors_by_column(x2, target, target - weak @ x2)[1].max())
        row = dict(where=where, injected=kind, checkpoints_seen=calls[0], propagated_as=raised, basis_unchanged=bool(intact), retry_equilibrated=retry); alloc.append(row); print('K', row, flush=True)
log['allocation_and_cancellation'] = alloc
# L  every optional reservation refused for a whole sweep: must equal direct solves, no abort
class Refuse:
    def __init__(self): self.calls = 0
    def require_additional(self, nbytes, what): self.calls += 1; raise MemoryError('refused '+what)
f = DenseFactor(weak.copy()); f.support_qr = True; state = sweep.SweepBasis(256); worst = 0.
led = Refuse(); orig = memory_budget.current; memory_budget.current = lambda: led
try:
    for p in (0, .3, .6):
        b = waves(n, 144, bot, p); x = sweep.solve(f, b, state, 'on'); worst = max(worst, float(f.backward_errors_by_column(x, b, b - weak @ x)[1].max()))
    ev = f.event['sweep_compression']; log['all_reservations_refused'] = dict(equilibrated=worst, refusals=ev.get('qr_memory_refusals'), solved=ev.get('solved_columns'), input=ev.get('input_columns'), fallback_batches=ev.get('fallback_batches'), basis_restarts=ev.get('basis_restarts', 0), ledger_calls=led.calls, events={k: v for k, v in ev.items() if 'batches' in k})
finally: memory_budget.current = orig
print('L', log['all_reservations_refused'])
# M  rescale correctness: a silent row becomes active with a very different magnitude than the retained scale convention (1.0), huge and tiny
rs = {}
for mag in (1e-200, 1e-12, 1e12, 1e150):
    f = DenseFactor(plain.copy()); f.support_qr = True; state = sweep.SweepBasis(256); worst = 0.; blocks = [waves(n, 144, bot), None, None]
    b2 = waves(n, 144, bot, .3); b2[top] = mag*waves(n, 144, top, .3)[top]; blocks[1] = b2; blocks[2] = np.roll(b2, 9, axis=1)
    for b in blocks:
        x = sweep.solve(f, b, state, 'on'); p, s_ = f.backward_errors_by_column(x, b, b - plain @ x); worst = max(worst, float(s_.max()))
        # componentwise residual on the newly active rows relative to their own right-hand side
    rr = b - plain @ x; act = np.abs(b[top]).max(); ev = f.event['sweep_compression']
    rs['%g' % mag] = dict(equilibrated=worst, top_rows_residual_over_top_rhs=float(np.abs(rr[top]).max()/act), extensions=ev.get('support_extensions', 0), solved=ev.get('solved_columns'), fallback_batches=ev.get('fallback_batches'))
    print('M', mag, rs['%g' % mag], flush=True)
log['rescale_magnitudes'] = rs
json.dump(log, open(out, 'w'), indent=1)

