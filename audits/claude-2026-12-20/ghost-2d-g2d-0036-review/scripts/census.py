"""Independent review driver (research only, disposable process).
census.py TREE KITSRC OUTDIR TAG
env: SEED, FREQ(8), CENSUS(0/1), MEMMAP(path, TM exact matrix in permuted positions), REPAIR(0/1),
     STOP(1 = stop after the held-out validation), EXTRA(comma seeds), INJECT(dir with dense TM solutions),
     CAP(max replacement entries, default 524288), SHARE(default .8), SAVE(1 = save rhs and solutions)
"""
import sys, os, json, time, hashlib, resource
tree, kit, out, tag = sys.argv[1:5]
sys.path[:0] = [tree, kit]; os.environ['G'] = tree; os.environ['GHOST_2D_MIRROR_LU'] = '0'
from types import SimpleNamespace
from pathlib import Path
import numpy as np
from run import setup, solver, execution_scope, automatic_options, compact_samples
from ghost_backend.compressed import hmatrix as hm
from ghost_backend.linalg import sweep
E = os.environ.get
seed = int(E('SEED')); freq = float(E('FREQ', '8')); out = Path(out)
log = dict(tag=tag, seed=seed, freq=freq, hm=hashlib.sha256(Path(hm.__file__).read_bytes()).hexdigest(), checks=[], solves=[])
def save(): (out/(tag+'.json')).write_text(json.dumps(log, default=float))
class Stop(BaseException): pass
orig = hm.HMatrixOperator._validate
hm.secrets = SimpleNamespace(randbits=lambda _: seed)

def exact_rows(op, rows):
    n = op.n; step = max(1, hm.QUERY_ENTRIES//n)
    val = np.empty((len(rows), n), complex); tails = np.zeros(len(rows)); starts = list(range(0, len(rows), step))
    def part(s, check):
        ch = rows[s:s+step]; f = hm._Fetcher(op.oracle, op.order, check, tail_rows=ch)
        return f(ch, np.arange(n)), f.tails
    def store(i, res):
        v, t = res; val[starts[i]:starts[i]+step] = v[0]; tails[starts[i]:starts[i]+step] = t[0]
    hm._run([lambda check, s=s: part(s, check) for s in starts], store, op.checkpoint)
    return val, tails

def census(op, name):
    t0 = time.perf_counter(); n = op.n; cc = op.compression_columns; cr = op.compression_rows
    far = sorted(op.far, key=lambda b: (b.start, b.row))
    meta = np.array([[b.row, b.start, b.stop, len(b.columns), b.rank, b.nbytes] for b in far], np.int64)
    fp = [np.zeros(b.stop-b.start) for b in far]; fs = [np.zeros(b.stop-b.start) for b in far]; fm = [np.zeros(b.stop-b.start) for b in far]
    tot_p = np.zeros(n); tot_s = np.zeros(n); norm = np.zeros(n); tail = np.zeros(n)
    mm = None
    if E('MEMMAP') and op.oracle.pol == 'TM':
        mm = np.lib.format.open_memmap(E('MEMMAP'), mode='w+', dtype=complex, shape=(n, n))
    sub = max(1, hm.VALIDATION_CHUNK_BYTES//(16*n)); big = 16*max(1, hm.QUERY_ENTRIES//n)
    cols = np.arange(n)
    lo_, hi_ = [int(v) for v in E('ROWS', '0:%d' % n).split(':')]; keep = []
    for r0 in range(lo_, hi_, big):
        rows = np.arange(r0, min(hi_, r0+big)); val, tl = exact_rows(op, rows)
        if mm is not None: mm[r0:r0+len(rows)] = val
        tail[rows] = tl; norm[rows] = abs(val).sum(1)
        for a in range(0, len(rows), sub):
            rr = rows[a:a+sub]; err = abs(val[a:a+sub] - op._get_positions(rr, cols))
            tot_p[rr] = err.sum(1); tot_s[rr] = err @ cc
            if E('SAVEROWS') == '1': keep.append(err.astype(np.float32))
            for k, b in enumerate(far):
                lo, hi = max(b.start, rr[0]), min(b.stop, rr[-1]+1)
                if lo >= hi: continue
                e = err[lo-rr[0]:hi-rr[0]][:, b.columns]
                fp[k][lo-b.start:hi-b.start] = e.sum(1); fs[k][lo-b.start:hi-b.start] = e @ cc[b.columns]; fm[k][lo-b.start:hi-b.start] = e.max(1)
    if mm is not None: mm.flush(); del mm
    if keep: np.save(out/(tag+'-'+name+'-err.npy'), np.concatenate(keep))
    tr = op.tree; leaves = np.flatnonzero(tr.left < 0)
    np.savez(out/(tag+'-'+name+'.npz'), meta=meta, fp=np.concatenate(fp), fs=np.concatenate(fs), fm=np.concatenate(fm), tot_p=tot_p, tot_s=tot_s,
             norm=norm, tail=tail, cr=cr, cc=cc, order=op.order, operator_norm=op.operator_norm, compression_norm=op.compression_norm,
             row_norm_max=float(op.row_norm.max()), leaf_start=tr.start[leaves], leaf_stop=tr.stop[leaves], sample_rows=op.sample_rows,
             sampled=op.sampled_row_errors)
    return time.perf_counter()-t0

def record(op, label, **kw):
    r = dict(label=label, pol=op.oracle.pol, seed=op.validation_seed, n=op.n, rows=len(op.sample_rows), phys=op.sampled_row_error,
             scaled=op.scaled_sampled_row_error, worst=int(op.order[op.sample_rows[int(op.sampled_row_errors.argmax())]]),
             far=len(op.far), dense_far=len(op.dense_far), near=len(op.near), bytes=op.bytes, ledger=op.ledger.bytes, budget=op.budget, **kw)
    log['checks'].append(r); print(r, flush=True); save()

def repair(op, pos=None):
    t0 = time.perf_counter()
    op.verify_integrity('review: before repair')
    if pos is None:
        i = int(op.sampled_row_errors.argmax()); pos = int(op.sample_rows[i]); rowv = op.sample_values[i]; base = op.sampled_row_error; key = 'repair'
    else:
        f = hm._Fetcher(op.oracle, op.order, op.checkpoint, tail_rows=np.array([pos])); rowv = f(np.array([pos]), np.arange(op.n))[0][0]
        base = float(abs(rowv-op._get_positions(np.array([pos]), np.arange(op.n))[0]).sum()/op.operator_norm); key = 'repair_'+op.oracle.pol
    cand = []
    for b in op.far:
        if b.start <= pos < b.stop:
            d = abs(rowv[b.columns] - b.values(np.array([pos-b.start]))[0])
            cand.append((float(d.sum()/op.operator_norm), b))
    cand.sort(key=lambda z: -z[0]); share, b = cand[0]; entries = (b.stop-b.start)*len(b.columns)
    info = dict(row=int(op.order[pos]), position=pos, node=int(b.row), shape=[b.stop-b.start, len(b.columns)], rank=b.rank, entries=entries, row_error=base,
                share=share/base, shares=[[int(c.row), s/base] for s, c in cand], old_bytes=b.nbytes,
                bytes_before=op.bytes, ledger_before=op.ledger.bytes)
    log[key] = info; save()
    if E('TIGHT'): op.ledger.budget = op.ledger.bytes + int(E('TIGHT'))
    if entries > int(E('CAP', '524288')) or share < float(E('SHARE', '.8'))*base:
        info['refused'] = True; save(); return False
    with hm._cross_allocation(96*entries + 2**20):
        f = hm._Fetcher(op.oracle, op.order, op.checkpoint); ex, = f(np.arange(b.start, b.stop), b.columns)
        low = b.values(); info['block_max_abs_error'] = float(abs(ex-low).max()); info['block_fro_rel'] = float(np.linalg.norm(ex-low)/np.linalg.norm(ex))
        sv = np.linalg.svd(ex, compute_uv=False); info['exact_sv'] = sv[:40].tolist(); del low
        z = hm.BlockRow(b.row, b.start, b.stop, b.ranges, ex, None, 2)
        assert np.array_equal(z.columns, b.columns)
        op._reserve(z.nbytes)
        op.verify_integrity('review: before replacement')
        op.far.remove(b); op.dense_far.append(z); op.dense_far_rows += 1
        op._block_layout = op._layout(); op._index(); op._norms()
        op.verify_integrity('review: after replacement')
    info.update(new_bytes=z.nbytes, bytes_after=op.bytes, ledger_after=op.ledger.bytes, seconds=time.perf_counter()-t0); save()
    return True

def validate(op):
    rejected = None
    if E('DAMAGE') and op.validation_seed is not None and op.oracle.pol == 'TM' and 'damage' not in log:
        log['damage'] = []
        for item in E('DAMAGE').split(','):
            j, lev, target = item.split(':'); pos = int(op.sample_rows[int(j)])
            cover = sorted([b for b in op.far if b.start <= pos < b.stop], key=lambda b: b.stop-b.start); b = cover[int(lev)]
            rowsum = float(abs(b.values(np.array([pos-b.start]))[0]).sum()/op.row_norm.max()); eps = float(target)/rowsum
            b.u = b.u*(1+eps); b.checksum = b._checksum()
            log['damage'].append(dict(sample=int(j), node=int(b.row), shape=[b.stop-b.start, len(b.columns)], eps=eps))
        op._block_layout = op._layout()
    try: orig(op)
    except hm.HMatrixRejected as e: rejected = e
    held = op.validation_seed is not None
    record(op, 'held' if held else 'calibration', outcome=str(rejected) if rejected else 'pass')
    if held and E('PAIR') and rejected is None and 'repair_'+op.oracle.pol not in log:
        assert repair(op, int(E('PAIR'))); orig(op); record(op, 'after_pair_repair_same_draw', outcome='pass')
        for sd in [int(v) for v in E('EXTRA', '').split(',') if v] + [seed]:
            hm.secrets = SimpleNamespace(randbits=lambda _, sd=sd: sd)
            hm._sample(op.oracle, [op], lambda q: None, validation=True)
            try: orig(op); record(op, 'after_pair_repair_draw', outcome='pass')
            except hm.HMatrixRejected as e: record(op, 'after_pair_repair_draw', outcome=str(e)); raise
        hm.secrets = SimpleNamespace(randbits=lambda _: seed)
    if held and E('CENSUS') == '1':
        dt = census(op, op.oracle.pol); log.setdefault('census_seconds', {})[op.oracle.pol] = dt; save()
    if rejected is not None:
        if not held or E('REPAIR') != '1' or 'repair' in log: raise rejected
        if not repair(op): raise rejected
        orig(op); record(op, 'after_repair_same_draw', outcome='pass')
        for s in [int(v) for v in E('EXTRA', '').split(',') if v] + [seed]:
            hm.secrets = SimpleNamespace(randbits=lambda _, s=s: s)
            hm._sample(op.oracle, [op], lambda q: None, validation=True)
            try: orig(op); record(op, 'after_repair_draw', outcome='pass')
            except hm.HMatrixRejected as e: record(op, 'after_repair_draw', outcome=str(e)); raise
        hm.secrets = SimpleNamespace(randbits=lambda _: seed)
    if E('STOP') == '1' and held and op.oracle.pol == 'TM': save(); raise Stop

hm.HMatrixOperator._validate = validate
osolve = sweep.solve; calls = []
def hook(fac, rhs, *a, **k):
    i = len(calls); a_ = getattr(fac, 'a', None); pol = getattr(getattr(a_, 'oracle', None), 'pol', None)
    x = osolve(fac, rhs, *a, **k)
    calls.append(i)
    log['solves'].append(dict(i=i, pol=pol, shape=list(np.shape(rhs)), fac=type(fac).__name__, a=type(a_).__name__, args=len(a), kw=sorted(k)))
    if E('SAVE') == '1':
        np.save(out/f'{tag}-rhs{i}.npy', np.asarray(rhs)); np.save(out/f'{tag}-x{i}.npy', np.asarray(x))
    if E('INJECT') and Path(E('INJECT'), f'dense-x{i}.npy').exists():
        y = np.load(Path(E('INJECT'), f'dense-x{i}.npy')); assert y.shape == np.shape(x)
        log['solves'][-1]['injected'] = float(abs(y-x).max()/abs(y).max()); return y.astype(np.asarray(x).dtype)
    return x
sweep.solve = hook
s, d, u = setup(E('CASE', 'foil'))
log['input'] = hashlib.sha256(json.dumps({k: v for k, v in s.items() if k != 'source_path'}, sort_keys=True).encode()).hexdigest()
cfg = dict(automatic_options(12.), assembly_threads=4, blas_threads=4, basis_order=int(E('DEG', '1')), mesh_strategy='global',
           factorization=E('FACT', 'automatic'), angle_batch_size=256, rhs_compression='auto')
t = time.perf_counter()
try:
    with execution_scope(cfg, limit_blas=True), compact_samples():
        r = solver(s, [freq], list(range(361)), geometry_units=u, material_base_dir=d, strict_quality_gate=True, compute_condition_number=True)
except Stop:
    log['stopped'] = True
except BaseException as e:
    log['error'] = type(e).__name__+': '+str(e)[:400]
else:
    m = r['metadata']; x = np.zeros((361, 2), complex)
    for v in r['samples']: x[int(v['theta_inc_deg']), ('VV', 'HH').index(v['polarization'])] = complex(v['rcs_amp_real'], v['rcs_amp_imag'])
    np.save(out/(tag+'-fields.npy'), x)
    log.update(backend=m.get('linear_backend'), gate=m['quality_gate'], condition=m.get('condition_est_max'), fields=hashlib.sha256(x.tobytes()).hexdigest(),
               factors=[{k: q['compressed'].get(k) for k in ('max_rank', 'retained_bytes', 'geometry_coefficients', 'tolerance')} for q in m.get('compressed_factors', [])],
               fallback=[str(m.get(k)) for k in ('fallback_reason', 'factorization_fallback') if m.get(k)])
log.update(seconds=time.perf_counter()-t, rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024); save(); print('done', log.get('backend'), log.get('error'), log['seconds'], flush=True)
