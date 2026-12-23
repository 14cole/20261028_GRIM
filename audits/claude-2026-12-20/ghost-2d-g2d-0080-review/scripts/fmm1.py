"""One fresh-process solve for the G2D-0080 fault study.

usage: fmm1.py MAIN STUDY CHALLENGE CASE MODE ARM OUTDIR
  MAIN       tools/GHOST of pinned main            STUDY  the pinned fmm_backend folder
  CHALLENGE  the pinned fixture folder             CASE   portfolio key, or a key of shapes80.EXTRA
  MODE  fmm     compressed request with backend.installed(profile=PROFILE); delivered solution batches are saved
        stock   the same compressed request without the study (product hierarchical operator)
        direct  stock dense, direct right-hand sides; audits every saved batch of this CASE on all rows
  ARM   label used in file names

Environment (all optional):
  INJECT  kind of fault, see FAULTS below        STAGE  assembly | factor | solve   (when the fault is applied)
  MAG     relative size of the fault              SEED   chooses where it lands       ROW  s | u  sampled or unsampled row
  THREADS 1 or 4   PROFILE compact   FREQS comma list of factors applied to the case frequency (multi-frequency replay)
  PROTECT=1|linalg  trial mitigation: checksum the operator after assembly, verify after every solve
  CKLOG=1 record the longest interval between cancellation checks
  AUTO=dense|none  Automatic selection with or without an admitted dense retry
  TWICE=1 solve the same request twice in one process   STORAGE_MIB / RAM_GIB  product storage cap / automatic budget
"""
import sys, os, json, time, resource, hashlib, glob, warnings
from pathlib import Path
t_proc = time.perf_counter()
main, study, challenge, case, mode, arm, out = sys.argv[1:]
sys.path.insert(0, main)
import numpy as np
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.twod.samples import compact_samples
from ghost_backend.execution.options import automatic_options, execution_scope
from ghost_backend.linalg import sweep
sys.path.append(challenge)
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import shapes80
E = os.environ.get
inject, stage, mag, seed, where = E('INJECT', ''), E('STAGE', 'factor'), float(E('MAG', '0')), int(E('SEED', '1')), E('ROW', 'u')
threads, profile = int(E('THREADS', '4')), E('PROFILE', 'compact')
scene, path, units, ghz, degree = shapes80.make(Path(main), case)
freqs = [ghz*float(v) for v in E('FREQS', '1').split(',')]
trace = dict(fired=[], operators=0, factors=0, solves=0, checkpoints=0, note=[])
batches = []


# ---------------------------------------------------------------------------------------------------------------------
def sample_rows(n):
    """The exact rows the study's factor checks: fixed seed 7, 48 rows (backend.py)."""
    return np.sort(np.random.default_rng(7).choice(n, min(48, n), replace=False))


def pick_row(op, rng):
    """(leaf-level near item index, row within its block, solver row) for a sampled or an unsampled row."""
    sampled = set(sample_rows(op.n).tolist()); tree, order = op.tree, op.order
    choices = []
    for i, (a, ranges, block) in enumerate(op.near):
        for r in range(block.shape[0]):
            row = int(order[int(tree.start[a])+r])
            if (row in sampled) == (where == 's'):
                choices.append((i, r, row))
    return choices[int(rng.integers(len(choices)))]


def fault(op, factor=None):
    """Apply INJECT to one operator (and its factor, when it exists). Returns a description."""
    rng = np.random.default_rng(8000+seed)
    if inject == 'near':                       # one exact near coefficient, largest of its row
        i, r, row = pick_row(op, rng); block = op.near[i][2]; c = int(np.argmax(abs(block[r])))
        block[r, c] *= 1+mag
        return dict(row=row, entry=float(abs(block[r, c])), block=i)
    if inject == 'nearsmall':                  # one exact near coefficient, a small one of its row (10th percentile)
        i, r, row = pick_row(op, rng); block = op.near[i][2]; c = int(np.argsort(abs(block[r]))[len(block[r])//10])
        block[r, c] *= 1+mag
        return dict(row=row, entry=float(abs(block[r, c])), block=i)
    if inject in ('farrow', 'farcol'):         # far factor: one row of a leaf evaluation, or one column of a leaf source map
        i, r, row = pick_row(op, rng); a = op.near[i][0]
        table = op.down if inject == 'farrow' else op.up
        hits = [t for t in table if t[4] == a and t[2][2]]
        if not hits: return dict(skipped='leaf has no far '+inject)
        for t in hits: t[3][:, r] *= 1+mag
        return dict(row=row, tables=len(hits))
    if inject == 'translation':                # far factor: one stored translation generator
        t = op.m2l[int(rng.integers(len(op.m2l)))]; block = t[3]
        part = block.parts[int(rng.integers(len(block.parts)))] if hasattr(block, 'parts') else block
        g = part.g if hasattr(part, 'g') else part
        g.reshape(-1)[int(rng.integers(g.size))] *= 1+mag
        return dict(target_cluster=int(t[0]), sources=len(t[4]))
    if inject == 'order':                      # indexing: swap two neighbours of the tree ordering
        i = int(rng.integers(op.n-1)); o = op.order; o[[i, i+1]] = o[[i+1, i]]
        return dict(rows=[int(o[i]), int(o[i+1])], sampled=[int(v) in set(sample_rows(op.n).tolist()) for v in o[[i, i+1]]])
    if inject == 'traversal':                  # compiled traversal: one operation reads its source one row off
        prog = op.programs.get(False)
        if prog is None: op @ np.zeros((op.n, 1), complex); prog = op.programs[False]
        dense = np.flatnonzero((prog.ops['kind'] == 0) & (prog.ops['source'] == 0) & (prog.ops['rows'] > 1))
        k = int(dense[int(rng.integers(len(dense)))]); prog.ops['source_row'][k] += 1 if prog.ops['source_row'][k]+prog.ops['cols'][k] < op.n else -1
        return dict(op=k)
    if inject == 'inverse' and factor is not None:   # stored inverse: scale one leaf factor entry
        lu = factor.inverse.leaves[int(rng.integers(len(factor.inverse.leaves)))][2]
        lu.lu[0, 0] *= 1+mag
        return dict(leaf=True)
    if inject == 'exact' and factor is not None:     # the check's own stored exact rows
        factor.exact[int(rng.integers(len(factor.exact))), int(rng.integers(op.n))] *= 1+mag
        return dict(exact=True)
    return dict(skipped='not applicable at this stage')


if mode == 'fmm':
    sys.path.insert(0, study)
    import backend, native
    first_op, first_fac, first_solve = backend.FMMOperator.__init__, backend.FMMFactor.__init__, backend.FMMFactor.solve

    import zlib
    seal_seconds = [0.]

    def crc(op):
        """A checksum over everything the product reads: near blocks, transfers, translations and the ordering."""
        t0 = time.perf_counter(); c = zlib.crc32(np.ascontiguousarray(op.order))
        for a_, ranges, block in op.near: c = zlib.crc32(np.ascontiguousarray(block), c)
        for table in (op.up, op.down):
            for t_ in table: c = zlib.crc32(np.ascontiguousarray(t_[3]), c)
        for t_ in op.m2l:
            blk = t_[3]
            for part in (blk.parts if hasattr(blk, 'parts') else [blk]): c = zlib.crc32(np.ascontiguousarray(part.g if hasattr(part, 'g') else part), c)
        seal_seconds[0] += time.perf_counter()-t0; return c

    def op_init(self, *a, **k):
        first_op(self, *a, **k); trace['operators'] += 1
        if E('PROTECT'): self.seal80 = crc(self)
        if inject and stage == 'assembly' and trace['operators'] == 1 and inject not in ('inverse', 'exact', 'xout', 'cancel', 'memory', 'nan'):
            trace['fired'].append(dict(stage='assembly', **fault(self)))
    backend.FMMOperator.__init__ = op_init

    def fac_init(self, operator, *a, **k):
        if inject == 'memory' and stage == 'factor' and trace['factors'] == 0:
            trace['factors'] += 1; trace['fired'].append(dict(stage='inverse', memory=True)); raise MemoryError('injected during inverse construction')
        first_fac(self, operator, *a, **k); trace['factors'] += 1
        if inject and stage == 'factor' and trace['factors'] == 1 and inject not in ('xout', 'cancel', 'memory', 'nan'):
            trace['fired'].append(dict(stage='factor', **fault(operator, self)))
        if True:
            count = [0 if trace['factors'] == 1 else 99]; inner = self.checkpoint

            def checkpoint():
                count[0] += 1; trace['checkpoints'] += 1; cklog.append(time.perf_counter())
                if count[0] == 2 and stage == 'solve' and inject:
                    if inject == 'cancel': trace['fired'].append(dict(stage='solve', cancel=True)); raise KeyboardInterrupt('injected cancel')
                    if inject == 'memory': trace['fired'].append(dict(stage='solve', memory=True)); raise MemoryError('injected during the solve')
                    if inject not in ('xout', 'nan'): trace['fired'].append(dict(stage='solve', **fault(operator, self)))
                return inner()
            self.checkpoint = checkpoint
    backend.FMMFactor.__init__ = fac_init

    def fac_solve(self, rhs):
        x = first_solve(self, rhs); trace['solves'] += 1
        if E('PROTECT') and crc(self.a) != self.a.seal80:
            from ghost_backend.execution.errors import OperatorIntegrityError
            raise (np.linalg.LinAlgError if E('PROTECT') == 'linalg' else OperatorIntegrityError)('Trial seal: the FMM operator changed after assembly.')
        if inject == 'xout' and trace['solves'] == 1:
            rng = np.random.default_rng(8000+seed); i, j = int(rng.integers(x.shape[0])), int(rng.integers(x.shape[1]))
            x[i, j] *= 1+mag; trace['fired'].append(dict(stage='delivered', row=i, column=j))
        if inject == 'nan' and trace['solves'] == 1:
            x[0, 0] = np.nan; trace['fired'].append(dict(stage='delivered', nan=True))
        return x
    backend.FMMFactor.solve = fac_solve

cklog = []
if E('CKLOG') and mode == 'stock':       # time between cancellation checks
    from ghost_backend.compressed import runtime as _rt
    _ck = _rt.checkpoint
    def _logged(*a, **k): cklog.append(time.perf_counter()); return _ck(*a, **k)
    _rt.checkpoint = _logged
if mode == 'stock' and inject == 'near':            # the same kind of fault in the product's own hierarchical operator
    from ghost_backend.compressed import hmatrix as _hm
    _verify = _hm.HMatrixOperator.verify_integrity
    def verify(self, stage):
        r = _verify(self, stage); trace['note'].append(stage[:40])
        if not trace['fired']:
            rng = np.random.default_rng(8000+seed); blk = self.near[int(rng.integers(len(self.near)))]
            i = int(rng.integers(blk.u.shape[0])); c = int(np.argmax(abs(blk.u[i]))); blk.u[i, c] *= 1+mag
            trace['fired'].append(dict(stage='after first verification: '+stage[:40], block_row=int(blk.row)))
        return r
    _hm.HMatrixOperator.verify_integrity = verify
opt = dict(automatic_options(float(E('RAM_GIB', '5'))), assembly_threads=threads, blas_threads=threads, basis_order=degree,
           mesh_strategy='global', angle_batch_size=256)
if mode in ('fmm', 'stock'):
    opt.update(factorization='compressed')
    if E('STORAGE_MIB'): opt['compressed_storage_mib'] = int(E('STORAGE_MIB'))
    os.environ['GHOST_HMATRIX_MIN_UNKNOWNS'] = '1'
else:
    opt = dict(automatic_options(13.), assembly_threads=4, blas_threads=4, basis_order=degree, mesh_strategy='global',
               angle_batch_size=256, factorization='dense', rhs_compression='off', dense_residual_storage='memory')
os.environ['GHOST_2D_MIRROR_LU'] = '0'

osolve = sweep.solve
def hook(fac, rhs, *a, **k):
    i = len(batches); x = osolve(fac, rhs, *a, **k)
    row = dict(shape=list(rhs.shape), b=hashlib.sha256(np.ascontiguousarray(rhs).tobytes()).hexdigest()[:16], factor=type(fac).__name__)
    if mode in ('fmm', 'stock'): np.save('%s/x-%s-%s-%d.npy' % (out, case, arm, i), x)
    else:
        for f in sorted(glob.glob('%s/x-%s-*-%d.npy' % (out, case, i))):
            c = np.load(f)
            if c.shape != rhs.shape or not np.isfinite(c).all(): row[os.path.basename(f)[len('x-'+case+'-'):-len('-%d.npy' % i)]] = 'shape or nonfinite'; continue
            p, e = fac.backward_errors_by_column(c, rhs, rhs-fac.a@c)
            row[os.path.basename(f)[len('x-'+case+'-'):-len('-%d.npy' % i)]] = [float(p.max()), float(e.max()), int((p > 1e-12).sum()), int((e > 1e-12).sum())]
    batches.append(row); return x
sweep.solve = hook
angles = [float(a) for a in range(361)]


def solve():
    import contextlib
    scope = backend.installed(profile=profile) if mode == 'fmm' else contextlib.nullcontext([])
    auto = contextlib.nullcontext()
    if E('AUTO') and mode == 'fmm':        # the product's Automatic route, with or without an admitted dense retry
        from ghost_backend.execution.selection import batch_selection_scope
        opt['factorization'] = 'automatic'
        auto = batch_selection_scope(dict(requested='adaptive', selected='compressed', retry_order=['dense'] if E('AUTO') == 'dense' else []))
    with execution_scope(opt, limit_blas=mode != 'direct'), compact_samples(), auto, scope as events:
        r = solve_monostatic_rcs_2d(scene, freqs, angles, material_base_dir=path, geometry_units=units,
                                    strict_quality_gate=mode != 'direct', compute_condition_number=True)
    return r, events


def pack(r, events):
    m = r['metadata']; nf = len(freqs)
    F = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in r['samples']], dtype='<c16').reshape(nf, 361, 2)
    keep = ('unknowns', 'operator_bytes', 'inverse_bytes', 'inverse_rank', 'max_backward_error', 'max_sampled_backward_error',
            'passes', 'products', 'gmres_columns', 'iterations', 'inverse_seconds', 'near_seconds', 'far_seconds', 'solve_seconds', 'storage')
    return F, dict(backend=m['linear_backend'], n=m['dense_largest_system'], cond=m.get('condition_est_max'), passed=bool(m['quality_gate']['passed']),
                   gate=str(m['quality_gate'])[:300] if not m['quality_gate']['passed'] else None, residual=m.get('residual_norm_max'),
                   stages={k: round(v, 3) for k, v in m['runtime_profile']['stage_seconds'].items() if v > .01},
                   events=[{k: e.get(k) for k in keep} for e in events or []], digest=hashlib.sha256(F.tobytes()).hexdigest()[:16],
                   resources={k: m.get(k) for k in ('memory_plan', 'automatic_budget', 'solver_selection') if m.get(k)})


t = time.perf_counter(); error = second = None; r = None; row = {}
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter('always')
    try: r, events = solve()
    except BaseException as exc:
        error = type(exc).__name__+': '+str(exc)[:240]
    wall = time.perf_counter()-t
    if (inject == 'cancel' and error) or E('TWICE'):
        try:
            del batches[:]; arm0 = arm; arm = arm+'+again'; r2, e2 = solve(); F2, info2 = pack(r2, e2); second = dict(digest=info2['digest'], backend=info2['backend'], passed=info2['passed'])
            if r is None: np.save('%s/f-%s-%s.npy' % (out, case, arm), F2)
            arm = arm0
        except BaseException as exc: second = type(exc).__name__+': '+str(exc)[:240]
row = dict(auto=E('AUTO'), case=case, mode=mode, arm=arm, inject=inject, stage=stage, mag=mag, seed=seed, where=where, threads=threads, profile=profile, ghz=freqs,
           degree=degree, wall=wall, process=time.perf_counter()-t_proc, cpu=sum(resource.getrusage(resource.RUSAGE_SELF)[:2]),
           peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, error=error, second=second, trace=trace,
           longest_uncancellable=float(np.diff([t]+cklog).max()) if cklog else None, checks=len(cklog), first_check=cklog[0]-t if cklog else None,
           seal_seconds=seal_seconds[0] if mode == 'fmm' else None,
           warnings=sorted({w.category.__name__+': '+str(w.message)[:140] for w in caught}), batches=batches)
if r is not None:
    F, info = pack(r, events); row.update(info); np.save('%s/f-%s-%s.npy' % (out, case, arm), F)
print(json.dumps(row))
