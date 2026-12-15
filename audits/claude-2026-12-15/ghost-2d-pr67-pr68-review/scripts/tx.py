"""Tile-operator fault-injection harness: one solve per fresh process. All changes are in-memory patches.

usage: tx.py ROOT GEO FREQ_GHZ UNITS METHOD OUT.json [key=value ...]
  METHOD  compressed | dense | auto
  keys    degree=1 threads=1 step=5 batch=48 ppw=N bistatic=STEP ram=GiB tmpdir=DIR profile=1
          mesh=global|adaptive  env=NAME:VALUE;NAME:VALUE     save=fields.npz  ref=fields.npz
          inj=STAGE,TARGET,KIND,MAG,SEED   one fault in a StreamedOperator (tile) object
             STAGE  pilot       payload of a reused admission pilot tile
                    precrc      raw coefficients before compression (before the worker checksum exists)
                    worker      payload returned by compress_tile (after the checksum, before transfer)
                    store       payload on entry to store_tile (after transfer or pilot reuse)
                    prefinal    stored tile before finalize()
                    postasm     after finalize() (after the assembly check)
                    postload    after a spooled partner was reloaded and checked
                    infactor    after the pre-factorization check, before the inverse is built
                    postfactor  after the inverse is built
                    solvecall   before CompressedFactor.solve call number `at`
                    matmul      before operator product number `at` counted from the first solve
                    aftersolve  after CompressedFactor.solve call `at` returned (after its last residual)
                    release     after the release check returned
                    projfine    fine operator, before polynomial projection reads it
                    projcoarse  coarse operator returned by polynomial projection
             TARGET dense | left | right | diag     (which array of which kind of tile)
                    order | group_id | local_id | groups | tileorder | tileswap | tiledrop | checksum
                    | row_max | row_error | compression_rows | scaling   (non-payload state)
             KIND   entry | row | col | rank1 | nan | bitflip | scale | zero     MAG: size relative to tile RMS
                    (bitflip: MAG is the bit number 0..63)
          at=N inst=N (which operator instance, in order of first appearance at the hook; default 0)
          every=1 (apply at every eligible hook visit)  after_hinj=1 (only operators built after the hierarchical damage)
          hinj=order|block     damage the hierarchical operator after its factorization (forces an integrity replay)
          replayfault=memerr|interrupt|reject    make the tiled replay fail in that way
"""
import json, os, sys, time, resource, warnings, traceback
import numpy as np
root, geo, freq, units, method, out = sys.argv[1:7]
kw = dict(a.split('=', 1) for a in sys.argv[7:])
os.environ['GHOST_2D_MIRROR_LU'] = '0'
if 'env' in kw:
    for item in kw['env'].split(';'): os.environ[item.split(':', 1)[0]] = item.split(':', 1)[1]
sys.path.insert(0, root)
from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.controls import specified_mesh_snapshot
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_bistatic_rcs_2d
import ghost_backend.compressed.operator as cop
import ghost_backend.compressed.factor as cfac
import ghost_backend.compressed.polarization_cache as pc
SO = cop.StreamedOperator
rep = dict(root=os.path.basename(os.path.dirname(os.path.dirname(root.rstrip('/')))), geo=os.path.basename(geo), freq=freq, method=method, kw=kw, error=None)
inj = {}; log = []
at = int(kw.get('at', 0)); which = int(kw.get('inst', 0))

def rms(a): return float(np.sqrt(np.mean(np.abs(a)**2))) or 1.

def damage(a, kind, mag, rng):
    """Change array `a` in place; returns a description."""
    if a.size == 0: return None
    flat = a.reshape(-1) if a.flags.c_contiguous else None
    i = int(rng.integers(a.shape[0])); j = int(rng.integers(a.shape[1])) if a.ndim == 2 else 0
    s = rms(a); before = complex(a[i, j]) if a.ndim == 2 else complex(a[i])
    phase = np.exp(2j*np.pi*rng.random())
    if kind == 'entry': a[i, j] += mag*s*phase
    elif kind == 'row': a[i, :] += mag*s*np.exp(2j*np.pi*rng.random(a.shape[1]))
    elif kind == 'col': a[:, j] += mag*s*np.exp(2j*np.pi*rng.random(a.shape[0]))
    elif kind == 'rank1': a += mag*s*np.outer(np.exp(2j*np.pi*rng.random(a.shape[0])), np.exp(2j*np.pi*rng.random(a.shape[1])))/np.sqrt(a.size)
    elif kind == 'nan': a[i, j] = np.nan
    elif kind == 'zero': a[i, j] = 0.
    elif kind == 'scale': a *= (1.+mag)
    elif kind == 'bitflip':
        # flip one bit of the real part of one stored coefficient (works for any strides)
        x = np.array([a[i, j].real if a.ndim == 2 else a[i].real], dtype=np.float64); x.view(np.uint64)[0] ^= np.uint64(1) << np.uint64(int(mag))
        if a.ndim == 2: a[i, j] = complex(x[0], a[i, j].imag)
        else: a[i] = complex(x[0], a[i].imag)
    else: raise SystemExit('unknown kind')
    after = complex(a[i, j]) if a.ndim == 2 else complex(a[i])
    return dict(shape=list(a.shape), at=[i, j], rms=s, before=[before.real, before.imag], after=[after.real, after.imag], contiguous=bool(a.flags.c_contiguous))

def pick_tile(tiles, target, rng):
    keys = []
    for key, payload in tiles.items():
        if payload is None: continue
        left, right = payload
        if target == 'dense' and right is None and key[0] != key[1]: keys.append(key)
        if target == 'diag' and right is None and key[0] == key[1]: keys.append(key)
        if target in ('left', 'right') and right is not None and left.size and right.size: keys.append(key)
    if not keys and target == 'dense': keys = [k for k, p in tiles.items() if p is not None and p[1] is None]
    return keys[int(rng.integers(len(keys)))] if keys else None

def matches(payload, i, j, target):
    left, right = payload
    if target == 'dense': return right is None and i != j
    if target == 'diag': return right is None and i == j
    return right is not None and left.size and right.size

def corrupt_payload(payload, target, kind, mag, rng):
    arr = payload[1] if target == 'right' else payload[0]
    if not arr.flags.writeable:
        try: arr.flags.writeable = True
        except ValueError: return None
    return damage(arr, kind, mag, rng)

def corrupt_operator(op, stage):
    """Apply the configured fault to a complete operator. Returns True when something was changed."""
    target, kind, mag, rng = inj['target'], inj['kind'], inj['mag'], inj['rng']
    n = len(op.groups); d = None
    if target in ('dense', 'left', 'right', 'diag'):
        key = pick_tile(op.tiles, target, rng)
        if key is None: return False
        d = corrupt_payload(op.tiles[key], target, kind, mag, rng)
        if d is None: return False
        d['tile'] = list(key)
    elif target in ('order', 'group_id', 'local_id'):
        a = getattr(op, target); i, j = rng.choice(len(a), 2, replace=False)
        if a[i] == a[j]: return False
        a[i], a[j] = a[j], a[i]; d = dict(swapped=[int(i), int(j)])
    elif target == 'groups':
        g = op.groups[int(rng.integers(n))]; i, j = rng.choice(len(g), 2, replace=False); g[i], g[j] = g[j], g[i]; d = dict(swapped=[int(i), int(j)])
    elif target == 'tileorder':
        items = list(op.tiles.items()); i, j = rng.choice(len(items), 2, replace=False); items[i], items[j] = items[j], items[i]
        op.tiles = dict(items); d = dict(reordered=[int(i), int(j)])
    elif target == 'tileswap':
        # exchange the payloads (and optionally the stored checksums) of two tiles with identical shapes
        shapes = {}
        for key, p in op.tiles.items():
            if p is not None: shapes.setdefault((p[0].shape, None if p[1] is None else p[1].shape), []).append(key)
        pairs = [v for v in shapes.values() if len(v) > 1]
        if not pairs: return False
        v = pairs[int(rng.integers(len(pairs)))]; a, b = (v[int(t)] for t in rng.choice(len(v), 2, replace=False))
        op.tiles[a], op.tiles[b] = op.tiles[b], op.tiles[a]
        if kind == 'withcrc' and getattr(op, '_tile_checksums', None) is not None:
            c = op._tile_checksums; c[a], c[b] = c[b], c[a]
        d = dict(swapped=[list(a), list(b)], with_checksums=kind == 'withcrc')
    elif target == 'tiledrop':
        key = list(op.tiles)[int(rng.integers(len(op.tiles)))]; other = list(op.tiles)[int(rng.integers(len(op.tiles)))]
        op.tiles[key] = op.tiles[other]; d = dict(replaced=list(key), by=list(other))
    elif target == 'checksum':
        c = getattr(op, '_tile_checksums', None)
        if c is None: return False
        c[int(rng.integers(n)), int(rng.integers(n))] ^= np.uint32(1); d = dict(table='bit flipped')
    elif target in ('row_max', 'row_error', 'compression_rows', 'row_norm', 'column_norm'):
        a = getattr(op, target); i = int(rng.integers(len(a))); a[i] = a[i]*(1.+mag) + (mag if a[i] == 0 else 0.); d = dict(index=i)
    elif target == 'scaling':
        s = getattr(op, '_sheet_scaling', None)
        if s is None: return False
        i = int(rng.integers(len(s[0]))); s[0][i] *= (1.+mag); d = dict(index=i)
    else: raise SystemExit('unknown target')
    inj['applied'] += 1; d['stage'] = stage; d['class'] = type(op).__name__; d['n'] = int(op.n); log.append(d); return True

seen = {}
def mine(op, hook):
    """True for the operator instance selected by inst= at this hook."""
    ids = seen.setdefault(hook, [])
    if id(op) not in ids: ids.append(id(op))
    if kw.get('every') == '1': return True
    if 'after_hinj' in kw: return bool(hinfo)       # only operators built after the hierarchical damage (the replay)
    return ids.index(id(op)) == which

if 'inj' in kw:
    stage, target, kind, mag, seed = kw['inj'].split(',')
    inj.update(stage=stage, target=target, kind=kind, mag=float(mag), seed=int(seed), applied=0, rng=np.random.default_rng(int(seed)))
    once = lambda: inj['applied'] == 0 or kw.get('every') == '1'
    if stage in ('precrc', 'worker'):
        _ct = SO.compress_tile; count = {'n': 0}
        def compress_tile(self, i, j, raw, tail, proposal=None):
            go = once() and mine(self, 'compress') and (i != j if target != 'diag' else i == j)
            if go and stage == 'precrc':
                count['n'] += 1
                if count['n'] > at:
                    raw = np.array(raw, copy=True); d = damage(raw, kind, inj['mag'], inj['rng'])
                    if d: d.update(stage=stage, tile=[int(i), int(j)], n=int(self.n)); log.append(d); inj['applied'] += 1
            result = _ct(self, i, j, raw, tail, proposal)
            if go and stage == 'worker' and matches(result[3], i, j, target):
                count['n'] += 1
                if count['n'] > at:
                    d = corrupt_payload(result[3], target, kind, inj['mag'], inj['rng'])
                    if d:
                        d.update(stage=stage, tile=[int(i), int(j)], n=int(self.n), op=id(self), stored=False, finalized=False); log.append(d); inj['applied'] += 1
                        diag.setdefault('payloads', {})[id(result[3])] = (result[3], d)
            return result
        SO.compress_tile = compress_tile
        if stage == 'worker':
            diag = {}; _st0 = SO.store_tile; _fin0 = SO.finalize
            def store_tile0(self, compressed):
                hit = diag.get('payloads', {}).get(id(compressed[3]))
                if hit is not None: hit[1]['stored'] = True; hit[1]['stored_in'] = id(self)
                return _st0(self, compressed)
            def finalize0(self, *a, **k_):
                for _, d_ in diag.get('payloads', {}).values():
                    if d_.get('stored_in') == id(self): d_['finalized'] = True
                return _fin0(self, *a, **k_)
            SO.store_tile = store_tile0; SO.finalize = finalize0
    if stage == 'store':
        _st = SO.store_tile; count = {'n': 0}
        def store_tile(self, compressed):
            i, j, payload = compressed[0], compressed[1], compressed[3]
            if once() and mine(self, 'store') and matches(payload, i, j, target):
                count['n'] += 1
                if count['n'] > at:
                    d = corrupt_payload(payload, target, kind, inj['mag'], inj['rng'])
                    if d: d.update(stage=stage, tile=[int(i), int(j)], n=int(self.n), cls=type(self).__name__); log.append(d); inj['applied'] += 1
            return _st(self, compressed)
        SO.store_tile = store_tile
    if stage == 'pilot':
        _tp = cop.take_pilot
        def take_pilot(operator, i, j):
            value = _tp(operator, i, j)
            if value is not None and once() and matches(value[3], i, j, target):
                d = corrupt_payload(value[3], target, kind, inj['mag'], inj['rng'])
                if d: d.update(stage=stage, tile=[int(i), int(j)], n=int(operator.n)); log.append(d); inj['applied'] += 1
            return value
        cop.take_pilot = take_pilot; pc.take_pilot = take_pilot
    if stage in ('prefinal', 'postasm'):
        _fin = SO.finalize
        def finalize(self, oracle):
            loaded = getattr(self, 'loaded', True)
            if stage == 'prefinal' and once() and loaded and mine(self, 'fin'): corrupt_operator(self, stage)
            _fin(self, oracle)
            if stage == 'postasm' and once() and loaded and mine(self, 'fin'): corrupt_operator(self, stage)
        SO.finalize = finalize
    if stage == 'postload':
        _ld = pc.SpooledOperator.load
        def load(self):
            was = self.loaded; _ld(self)
            if not was and once(): corrupt_operator(self, stage)
        pc.SpooledOperator.load = load
    if stage in ('infactor', 'postfactor'):
        _cs = cfac.CompressedSystem
        def system(a, *args, **k):
            if stage == 'infactor' and once() and isinstance(a, SO) and mine(a, 'fac'): corrupt_operator(a, stage)
            return _cs(a, *args, **k)
        cfac.CompressedSystem = system
        _bd = cfac.CompressedFactor._build
        def _build(self, tolerance):
            _bd(self, tolerance)
            if stage == 'postfactor' and once() and isinstance(self.a, SO) and mine(self.a, 'fac'): corrupt_operator(self.a, stage)
        cfac.CompressedFactor._build = _build
    if stage in ('solvecall', 'aftersolve'):
        _sv = cfac.CompressedFactor.solve; count = {'n': 0}
        def solve_(self, rhs):
            go = isinstance(self.a, SO) and mine(self.a, 'solve')
            if go: count['n'] += 1
            if go and stage == 'solvecall' and once() and count['n'] > at: corrupt_operator(self.a, stage)
            x = _sv(self, rhs)
            if go and stage == 'aftersolve' and once() and count['n'] > at: corrupt_operator(self.a, stage)
            return x
        cfac.CompressedFactor.solve = solve_
    if stage == 'matmul':
        _sv = cfac.CompressedFactor.solve; _mm = SO.matmul; state = {'armed': False, 'n': 0}
        def solve_(self, rhs):
            state['armed'] = True; return _sv(self, rhs)
        def matmul(self, b, trans=0):
            if state['armed'] and once() and mine(self, 'mm'):
                state['n'] += 1
                if state['n'] > at: corrupt_operator(self, stage)
            return _mm(self, b, trans)
        cfac.CompressedFactor.solve = solve_; SO.matmul = matmul
    if stage == 'release':
        _vr = cfac.CompressedFactor.verify_release if hasattr(cfac.CompressedFactor, 'verify_release') else None
        if _vr is not None:
            count = {'n': 0}
            def verify_release(self):
                _vr(self); count['n'] += 1
                if once() and count['n'] > at and isinstance(self.a, SO): corrupt_operator(self.a, stage)
            cfac.CompressedFactor.verify_release = verify_release
        else:
            _sv = cfac.CompressedFactor.solve
            def solve_(self, rhs):
                x = _sv(self, rhs)
                if once() and isinstance(self.a, SO): corrupt_operator(self.a, stage)   # main has no release check: equivalent to aftersolve
                return x
            cfac.CompressedFactor.solve = solve_
    if stage in ('projfine', 'projcoarse'):
        import ghost_backend.compressed.projection as pj
        _ap = pj._assemble_projection; _po = pj.project_operator; fines = []
        def project_operator(fine, *a, **k):
            fines.append(fine)
            if stage == 'projfine' and once() and len(fines) > which: corrupt_operator(fine, stage)
            coarse = _po(fine, *a, **k)
            if stage == 'projcoarse' and once() and len(fines) > which and getattr(coarse, 'loaded', True): corrupt_operator(coarse, stage)
            return coarse
        pj.project_operator = project_operator
        import ghost_backend.compressed.runtime as rt
        if hasattr(rt, 'project_operator'): rt.project_operator = project_operator

hinfo = {}
if 'hinj' in kw:
    import ghost_backend.compressed.hmatrix_factor as hfm
    _hb = hfm.HMatrixFactor._build
    def _hbuild(self, *a, **k):
        r = _hb(self, *a, **k)
        if not hinfo:
            h = self.a
            if kw['hinj'] == 'order': h.order[[0, 1]] = h.order[[1, 0]]
            else:
                rows = [r_ for r_ in h.far if isinstance(r_.u, np.ndarray) and r_.u.size]; rows[len(rows)//2].u[0, 0] += 1e-2*rms(rows[len(rows)//2].u)
            hinfo['applied'] = kw['hinj']
        return r
    hfm.HMatrixFactor._build = _hbuild
if 'replayfault' in kw:
    _fin2 = SO.finalize; rf = {'fired': 0}; rep['replayfault'] = rf
    def finalize2(self, oracle):
        _fin2(self, oracle)
        if hinfo and not rf['fired']:
            rf['fired'] = 1; mode = kw['replayfault']
            if mode == 'memerr': raise MemoryError('injected in tiled replay')
            if mode == 'interrupt': raise KeyboardInterrupt('injected cancel in tiled replay')
            if mode == 'reject':
                from ghost_backend.compressed.hmatrix import HMatrixRejected
                raise HMatrixRejected('injected in tiled replay')
    SO.finalize = finalize2

fluxinfo = {}
if kw.get('fluxcount') == '1':
    try:
        from ghost_backend.twod.assembly import direct_flux as _df
        from ghost_backend.twod.assembly.native import far as _far
        import threading as _th
        _lk = _th.Lock(); fluxinfo.update(plans=0, plans_eligible=0, tiles=0, tiles_all=0, tiles_mixed=0, tiles_none=0, pairs_direct=0, scipy_calls=0, native_calls=0, k=[])
        _pl, _se, _sn, _fb = _df.plan, _df.selection, _df.smooth_numpy, _far.far_block
        def _plan(elements, ids, lengths, nnodes, masks, wanted, wave, *a, **k_):
            r_ = _pl(elements, ids, lengths, nnodes, masks, wanted, wave, *a, **k_)
            with _lk:
                fluxinfo['plans'] += 1; fluxinfo['plans_eligible'] += r_ is not None
                key = (round(complex(wave).real, 6), round(complex(wave).imag, 6), r_ is not None, round(float(abs(complex(wave))*lengths.max()), 5))
                if key not in fluxinfo['k'] and len(fluxinfo['k']) < 40: fluxinfo['k'].append(key)
            return r_
        def _sel(plan, rows, columns, distance):
            r_ = _se(plan, rows, columns, distance)
            with _lk:
                fluxinfo['tiles'] += 1
                if r_ is True: fluxinfo['tiles_all'] += 1; fluxinfo['pairs_direct'] += 4*distance.size
                elif r_ is False: fluxinfo['tiles_none'] += 1
                else: fluxinfo['tiles_mixed'] += 1; fluxinfo['pairs_direct'] += int(r_.sum())
            return r_
        def _smooth(*a, **k_):
            with _lk: fluxinfo['scipy_calls'] += 1
            return _sn(*a, **k_)
        def _fblock(*a, direct_flux=False, **k_):
            r_ = _fb(*a, direct_flux=direct_flux, **k_) if direct_flux else _fb(*a, **k_)
            if direct_flux and r_ is not None and len(r_) == 4:
                with _lk: fluxinfo['native_calls'] += 1
            return r_
        _df.plan, _df.selection, _df.smooth_numpy, _far.far_block = _plan, _sel, _smooth, _fblock
        # fluxsel=off : flag on, but no pair uses the direct formula (isolates the change of assembly tile size)
        # fluxtile=keep: flag on, but the assembly tile size is computed as with the flag off (isolates the direct formula)
        if kw.get('fluxsel') == 'off':
            def _never(plan, rows, columns, distance):
                with _lk: fluxinfo['tiles'] += 1; fluxinfo['tiles_none'] += 1
                return False
            _df.selection = _never
        import ghost_backend.twod.operators as _ops
        _tl = _th.local(); _ts = _ops._assembly_tile_size; fluxinfo['tile_sizes'] = []
        _plan0 = _df.plan
        def _plan2(*a, **k_):
            r_ = _plan0(*a, **k_); _tl.pending = r_ is not None; return r_
        def _tile_size(nelems, bytes_per_entry, *a, **k_):
            if getattr(_tl, 'pending', False):
                _tl.pending = False
                if kw.get('fluxtile') == 'keep': bytes_per_entry -= 96
            r_ = _ts(nelems, bytes_per_entry, *a, **k_)
            with _lk:
                if (int(nelems), int(r_)) not in fluxinfo['tile_sizes'] and len(fluxinfo['tile_sizes']) < 12: fluxinfo['tile_sizes'].append((int(nelems), int(r_)))
            return r_
        _df.plan = _plan2; _ops._assembly_tile_size = _tile_size
    except ImportError: fluxinfo['unavailable'] = True

threads = int(kw.get('threads', 1)); degree = int(kw.get('degree', 1))
snapshot, directory = load_geometry_snapshot(geo, {})
if 'ppw' in kw: snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=float(kw['ppw'])))
angles = np.arange(0., 360., float(kw.get('step', 5.))).tolist(); freqs = [float(f) for f in freq.split(',')]
options = dict(basis_order=degree, mesh_strategy=kw.get('mesh', 'global'), factorization=method, assembly_threads=threads, blas_threads=threads,
               angle_batch_size=int(kw.get('batch', 48)), rhs_compression='auto', dense_residual_storage='memory')
if 'ram' in kw: options['ram_budget_gib'] = float(kw['ram'])
if kw.get('profile') == '1' and method == 'auto':
    from ghost_backend.execution.options import automatic_options
    options = dict(automatic_options(float(kw['ram']) if 'ram' in kw else None)); options.update(mesh_strategy='global', basis_order=degree, assembly_threads=threads)
    if 'batch' in kw: options['angle_batch_size'] = int(kw['batch'])
if 'tmpdir' in kw: options['temporary_directory'] = kw['tmpdir']; os.makedirs(kw['tmpdir'], exist_ok=True)

def chain(exc):
    items = []
    while exc is not None and len(items) < 5:
        items.append(dict(type=type(exc).__name__, message=str(exc)[:300], has_traceback=exc.__traceback__ is not None)); exc = exc.__cause__
    return items

t0 = time.perf_counter(); caught = []
try:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        with execution_scope(options, limit_blas=True), compact_samples():
            common = dict(material_base_dir=directory, geometry_units=units, compute_condition_number=True, strict_quality_gate=kw.get('strict', '0') == '1')
            if 'bistatic' in kw: r = solve_bistatic_rcs_2d(snapshot, freqs, angles, np.arange(0., 360., float(kw['bistatic'])).tolist(), **common)
            elif kw.get('certified') == '1':
                from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
                common.pop('compute_condition_number'); common.pop('strict_quality_gate'); r = solve_monostatic_rcs_2d_certified(snapshot, freqs, angles, **common)
            else: r = solve_monostatic_rcs_2d(snapshot, freqs, angles, **common)
    m = r['metadata']; s = r['samples']
    f = np.array([complex(x['rcs_amp_real'], x['rcs_amp_imag']) for x in s]); pol = np.array([x['polarization'] for x in s])
    bs = m.get('backend_selection') or {}
    rep.update(dofs=m.get('dense_largest_system'), backend=m.get('linear_backend'), gate=(m.get('quality_gate') or {}).get('passed'), condition=m.get('condition_est_max'),
               selection={k: bs.get(k) for k in ('requested', 'selected', 'initial_selection', 'retry_order', 'failed_attempts', 'integrity_tile_retry', 'sheet_tile_retry')},
               stages=(m.get('runtime_profile') or {}).get('stage_seconds'), finite=bool(np.isfinite(f).all()), absorbing_used=m.get('absorbing_coating_used'))
    cf = m.get('compressed_factors') or []
    if cf:
        c = [x.get('compressed') or {} for x in cf]
        rep.update(operators=[x.get('operator') for x in c], tiles=[x.get('tiles') for x in c], compressed_tiles=[x.get('compressed_tiles') for x in c], retained_bytes=[x.get('retained_bytes') for x in c],
                   tile_integrity=[x.get('tile_integrity') for x in c], block_integrity=[x.get('block_integrity') for x in c], fallback=[(x.get('hmatrix_fallback') or '')[:100] or None for x in c],
                   spooled_bytes=[x.get('spooled_bytes') for x in c], sheet_pair=[x.get('sheet_partner_storage') for x in c], reused_pilots=[x.get('reused_admission_tiles') for x in c],
                   sampled_backward_error=[x.get('max_sampled_backward_error') for x in cf], max_backward_error=[x.get('max_backward_error') for x in cf], factorizations=[x.get('factorizations') for x in cf],
                   inverse_rank=max([p.get('max_rank', 0) for x in cf for p in (x.get('preconditioners') or [])] or [0]), max_rank=max([x.get('max_rank') or 0 for x in c] or [0]),
                   coefficients=[x.get('geometry_coefficients') for x in c])
    def _find(o, name, acc):
        if isinstance(o, dict):
            for k_, v_ in o.items():
                if k_ == name: acc.append(v_)
                else: _find(v_, name, acc)
        elif isinstance(o, list):
            for v_ in o: _find(v_, name, acc)
        return acc
    rep['polynomial_pair'] = _find(m, 'polynomial_pair', [])[:4]; rep['pilot_reuse'] = _find(m, 'reused_admission_tiles', [])[:8]
    rep['steps'] = [dict(degree=s_.get('polynomial_degree'), backend=s_.get('backend'), nodes=s_.get('nodes')) for s_ in (_find(m, 'adaptive_steps', []) or [[]])[0]][:8] if _find(m, 'adaptive_steps', []) else None
    if 'save' in kw: np.savez(kw['save'], fields=f, pol=pol)
    if 'ref' in kw:
        g = np.load(kw['ref'])['fields']
        rep['field_error'] = {p: float(np.max(abs(f[pol == p]-g[pol == p]))/max(np.max(abs(g[pol == p])), 1e-300)) for p in sorted(set(pol))} if np.isfinite(f).all() else {'nonfinite': float('inf')}
    if 'same' in kw:
        g = np.load(kw['same'])['fields']; rep['bit_identical_to_clean'] = bool(np.array_equal(f, g))
except BaseException as exc:
    rep['error'] = '{}: {}'.format(type(exc).__name__, str(exc)[:400]); rep['chain'] = chain(exc); rep['traceback_tail'] = traceback.format_exc()[-1500:]
rep['seconds'] = time.perf_counter() - t0
rep['warnings'] = [str(x.message)[:240] for x in caught]
if inj: inj.pop('rng'); rep['inj'] = inj; rep['injlog'] = log
if hinfo: rep['hinj'] = hinfo
if fluxinfo: rep['flux'] = fluxinfo
if 'tmpdir' in kw and os.path.isdir(kw['tmpdir']): rep['left_in_tmpdir'] = sorted(os.listdir(kw['tmpdir']))
ru = resource.getrusage(resource.RUSAGE_SELF); rep['peak_mib'] = ru.ru_maxrss/1024; rep['cpu_seconds'] = ru.ru_utime + ru.ru_stime
rep['children_peak_mib'] = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss/1024
open(out, 'w').write(json.dumps(rep, default=str))
print(json.dumps({k: rep.get(k) for k in ('error', 'dofs', 'backend', 'operators', 'seconds', 'peak_mib', 'field_error', 'bit_identical_to_clean', 'tile_integrity', 'tiles', 'compressed_tiles', 'sheet_pair', 'spooled_bytes', 'reused_pilots', 'warnings', 'inj', 'chain', 'flux', 'max_rank', 'inverse_rank', 'condition')}, default=str)[:1800])
