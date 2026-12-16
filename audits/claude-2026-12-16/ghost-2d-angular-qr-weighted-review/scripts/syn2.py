"""(Variant: the "support" column uses the supplied patch via factor.support_qr = True; run on a tree with the patch applied.)
Synthetic adversarial tests of the angular reconstruction (linalg.sweep.solve) with a dense LU factor; baseline QR against an in-memory zero-row-removal QR.
usage: syn.py GHOST_ROOT OUT.json"""
import json, sys, warnings, time
import numpy as np
root, out = sys.argv[1:3]; sys.path.insert(0, root)
from ghost_backend.linalg import sweep
from ghost_backend.linalg.dense import DenseFactor
base_qr = sweep._qr_basis; log = []
def support_qr(value, threshold, max_rank=None):
    rows = np.any(value != 0, axis=1)
    if rows.all() or not rows.any(): return base_qr(value, threshold, max_rank)
    q, rec = base_qr(np.ascontiguousarray(value[rows]), threshold, max_rank)
    if q is None: return None, None
    full = np.zeros((len(value), q.shape[1]), complex); full[rows] = q; return full, rec
rng = np.random.default_rng(3)
def cplx(*s): return rng.normal(size=s) + 1j*rng.normal(size=s)
def system(n, cond=1e2, row_scale=None):
    u, _ = np.linalg.qr(cplx(n, n)); v, _ = np.linalg.qr(cplx(n, n)); a = (u*np.logspace(0, -np.log10(cond), n)) @ v.conj().T
    return a if row_scale is None else a*row_scale[:, None]
def waves(n, count, rank, rows, phase=0.):
    """rank-limited 'plane-wave like' block supported on the given rows"""
    b = np.zeros((n, count), complex); m = int(rows.sum()); t = np.linspace(0, 1, m)[:, None]; s = phase + np.linspace(0, 1, count)[None, :]
    b[rows] = sum(np.exp(1j*(j+1)*(3*t*np.cos(2*np.pi*s)+2*t**2*np.sin(2*np.pi*s)))/(j+1)**2 for j in range(max(1, rank//8))); return b
def run(name, a, blocks, setting='on', capacity=256):
    row = dict(case=name)
    for label, qr in (('base', base_qr), ('support', base_qr)):
        sweep._qr_basis = qr
        with warnings.catch_warnings():
            warnings.simplefilter('ignore'); f = DenseFactor(a.copy()); f.support_qr = (label == 'support'); state = sweep.SweepBasis(capacity); worst = dict(phys=0., equil=0., fwd=0., zero_leak=0., rhs_leak=0.)
            try:
                for b in blocks:
                    x = sweep.solve(f, b, state, setting); ref = np.linalg.solve(a, b); r = b - a @ x
                    p, s = f.backward_errors_by_column(x, b, r); zr = ~np.any(b != 0, axis=1)
                    worst['phys'] = max(worst['phys'], float(p.max())); worst['equil'] = max(worst['equil'], float(s.max()))
                    nz = np.linalg.norm(ref, axis=0) > 0
                    worst['fwd'] = max(worst['fwd'], float(np.max(np.linalg.norm((x-ref)[:, nz], axis=0)/np.linalg.norm(ref[:, nz], axis=0))) if nz.any() else 0.)
                    if state.q is not None and state.q.shape[1] and zr.any(): worst['zero_leak'] = max(worst['zero_leak'], float(abs(state.q[zr]).max()))
                ev = f.event.get('sweep_compression', {}); worst.update(accepted=ev.get('accepted_batches'), fallback=ev.get('fallback_batches'), fallback_columns=ev.get('fallback_columns'),
                    solved=ev.get('solved_columns'), input=ev.get('input_columns'), retained=ev.get('retained_basis_columns'), restarts=ev.get('basis_restarts', 0), recon_be=ev.get('max_reconstructed_backward_error'))
            except Exception as exc: worst['error'] = '%s: %s' % (type(exc).__name__, str(exc)[:120])
        row[label] = worst
    sweep._qr_basis = base_qr; log.append(row)
    print(name, flush=True); [print('   %-8s' % k, {a_: ('%.2e' % v if isinstance(v, float) else v) for a_, v in row[k].items()}) for k in ('base', 'support')]
n = 1000; top = np.arange(n) < 400; bot = ~top; allr = np.ones(n, bool)
a = system(n)
run('full support, 3 batches', a, [waves(n, 144, 40, allr, p) for p in (0, .3, .6)])
run('zero rows first (400 of 1000), 3 batches', a, [waves(n, 144, 40, bot, p) for p in (0, .3, .6)])
run('zero rows last, 3 batches', a, [waves(n, 144, 40, top, p) for p in (0, .3, .6)])
for s in (1e-4, 1e-8, 1e-12):
    rs = np.where(top, s, 1.); run('zero rows first; those matrix rows scaled by %g' % s, system(n, row_scale=rs), [waves(n, 144, 40, bot, p) for p in (0, .3, .6)])
run('support grows: batch 2 fills rows that were zero in batch 1', a, [waves(n, 144, 40, bot, 0), waves(n, 144, 40, allr, .3), waves(n, 144, 40, bot, .6)])
run('support shrinks: full then half', a, [waves(n, 144, 40, allr, 0), waves(n, 144, 40, bot, .3)])
run('support moves: disjoint halves', a, [waves(n, 144, 40, bot, 0), waves(n, 144, 40, top, .3), waves(n, 144, 40, bot, .1)])
for t in (1e-6, 1e-10, 1e-14, 1e-17):
    b2 = waves(n, 144, 40, bot, .3); b2[top] = t*waves(n, 144, 40, top, .3)[top]
    run('tiny nonzero entries (%g) in rows that were zero in batch 1' % t, a, [waves(n, 144, 40, bot, 0), b2])
    rs = np.where(top, 1e-8, 1.); run('same, with those matrix rows scaled 1e-8 (tiny %g)' % t, system(n, row_scale=rs), [waves(n, 144, 40, bot, 0), b2])
b = waves(n, 144, 40, bot); b[:, 10:20] = 0; b[:, 30] = b[:, 31]; b[:, 40] = b[:, 41]*(1+1e-13); b[:, 50] = b[:, 51] + 1e-9*b[:, 52]
run('zero, duplicate and nearly dependent columns', a, [b, b[:, ::-1].copy()])
b = waves(n, 144, 40, bot); perm = rng.permutation(144)
run('angular permutation of the same batch', a, [b, b[:, perm].copy()])
run('all-zero batch then data', a, [np.zeros((n, 64), complex), waves(n, 144, 40, bot)])
run('one nonzero row only', a, [np.where((np.arange(n) == 700)[:, None], cplx(1, 144), 0)])
for w in (32, 33, 64, 105, 256, 300):
    run('batch width %d, zero rows first' % w, a, [waves(n, w, 40, bot, p) for p in (0, .4)])
for c in (1e6, 1e10, 1e13):
    run('condition %.0e, zero rows first' % c, system(n, c), [waves(n, 144, 40, bot, p) for p in (0, .3)])
    rs = np.where(top, 1e-6, 1.); run('condition %.0e, zero rows first with matrix rows scaled 1e-6' % c, system(n, c, rs), [waves(n, 144, 40, bot, p) for p in (0, .3)])
bw = waves(n, 144, 40, bot); bw[bot] *= np.logspace(0, -12, int(bot.sum()))[:, None]
run('RHS rows spanning 12 decades, zero rows first', a, [bw, np.roll(bw, 7, axis=1)])
run('auto setting, n 1000, width 100 (LU factor)', a, [waves(n, 100, 40, bot, p) for p in (0, .3)], setting='auto')
for amp in (1e-4, 1e-8, 1e-12):
    run('zero rows first, whole RHS amplitude %g' % amp, a, [amp*waves(n, 144, 40, bot, p) for p in (0, .3)])
b = waves(n, 320, 40, bot); extra = np.zeros(n, bool); extra[:50] = True; cols = np.setdiff1d(np.arange(320), np.linspace(0, 319, 64).astype(int))[::7]
b[np.ix_(extra, cols)] = cplx(50, len(cols))
run('width 320: rows nonzero only in columns the 64-column proposal does not sample', a, [b])
b = waves(n, 320, 40, bot); b[np.ix_(extra, cols)] = 1e-9*cplx(50, len(cols))
run('same with amplitude 1e-9 in those rows', a, [b])
run('repeat identical batch 4 times', a, [waves(n, 144, 40, bot)]*4)
run('capacity 48 with wide sweep (restarts)', a, [waves(n, 96, 200, bot, p) for p in (0, .2, .4, .6, .8)], capacity=48)
json.dump(log, open(out, 'w'), indent=1)
