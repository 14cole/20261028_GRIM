"""Relaxed-tolerance, mixed-precision storage for the production H-matrix backend.

Used through studies/relaxed_backends/harness.py --plugin plug.py:install.
Nothing in the package is edited: module constants are set before the lazily
imported solver modules bind them, and a few functions are replaced or
re-compiled from their own source with checked textual substitutions.

Parameters (--param NAME=VALUE), defaults in brackets:
  tol      [1e-9]  target of one compressed interaction list (production 1e-12)
  oplimit  [auto]  sampled operator row-error gate (production 1e-11);
                   auto = max(30*tol, 1e-11), at least 1e-6 with any c64 storage
  near     [c64ra] c128 | c64 | c64r | c64a | c64ra: storage of exactly evaluated blocks (kinds 0 and 2);
                   'a' keeps same-node and adjacent-node entries at full precision,
                   'r' rounds stochastically (unbiased, independent entries)
  far      [c64]   c64 | c128: storage of low-rank factors (kind 1)
  sample   [c64]   c64 | c128: exact sample rows
  inv      [mixed] mixed (complex64 storage, complex128 arithmetic, Woodbury systems formed from
                   the rounded factors) | c64 (built, stored and applied) | i16 (built c64, stored in 16-bit integers) |
                   cast (built c128, cast at the end) | c128
  prod     [up]    c64 | up | mix: complex64 blocks applied in complex64, or upcast
                   chunkwise to complex128; mix upcasts the near blocks only
  itol     [1e-4]  inverse compression tolerance (production 1e-8)
  stop     [x]     x | r: end the refinement on the estimated solution error or on the backward error
  xtol     [1e-10]  stop=x: estimated relative error of the solution (dimensionless unknowns)
  floor    [1e-9]  also correct until (first contraction)*(worst later contraction)^steps is below this; 0 = off
  early    [0]     number of first residuals formed with complex64 products (leaves weakly
                   preconditioned noise in x; not recommended)
  rtol     [1e-12] stop=r and GMRES: normwise backward error (production 3e-15)
  equil    [1]     1 builds the inverse of the equilibrated operator D_r A D_c
  gate     [auto]  accepted backward error (production 1e-12); auto = max(100*rtol, 10*oplimit)
  sweep    [chunk] chunk: sweep_chunked.solve | full: the production function with threshold rhstol
  rhstol   [1e-10]  angular-basis threshold of the sweep compression (production 2e-15)
  srows    [64]    minimum exact sample rows (production 64)
  norms    [full]  full | sample: |H| row sums from every block, or from the sample rows only
  crc      [1]     0 skips the block checksums (time only)
  trim     [1]     1 returns free heap pages after assembly and after each inverse
  mem      [1]     1 records RSS by phase
"""
import inspect
from pathlib import Path
import sys
import textwrap
import threading
import time
import zlib

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import packed

EVIDENCE = {}
MODE = {}          # switches read at run time (prod, inv), so one process can compare variants
C64, C128 = np.complex64, np.complex128


def rewrite(module, name, pairs, owner=None):
    """Re-compile ``name`` of ``module`` (or of class ``owner``) with exact substitutions."""
    target = getattr(owner or module, name)
    source = textwrap.dedent(inspect.getsource(target))
    for old, new, count in pairs:
        if source.count(old) != count:
            raise RuntimeError('{}: {!r} occurs {} times, expected {}'.format(name, old, source.count(old), count))
        source = source.replace(old, new)
    space = {}
    exec(compile(source, '<single:{}>'.format(name), 'exec'), module.__dict__, space)
    setattr(owner or module, name, space[name])
    return space[name]


class Memory:
    """RSS sampler with nested phase labels (whole process, 5 ms period)."""
    def __init__(self):
        self.stack, self.peaks, self.stop = ['start'], {}, False
        self.page = 4096
        threading.Thread(target=self.run, daemon=True).start()

    def rss(self):
        with open('/proc/self/statm') as f:
            return int(f.read().split()[1])*self.page/1024**2

    def run(self):
        while not self.stop:
            value, name = self.rss(), self.stack[-1]
            self.peaks[name] = max(self.peaks.get(name, 0.), value)
            time.sleep(.005)

    def wrap(self, function, label):
        def call(*args, **kwargs):
            name = label
            EVIDENCE.setdefault('rss_enter', []).append((name, round(self.rss(), 1)))
            self.stack.append(name)
            try:
                return function(*args, **kwargs)
            finally:
                self.stack.pop()
                EVIDENCE.setdefault('rss_exit', []).append((name, round(self.rss(), 1)))
        call.__wrapped__ = function
        return call


def install(a):
    p = dict(tol='1e-9', oplimit='auto', near='c64ra', far='c64', sample='c64', inv='mixed', prod='up',
             itol='1e-4', rtol='1e-12', stop='x', xtol='1e-10', early='0', floor='1e-9', equil='1', gate='auto', rhstol='1e-10', sweep='chunk', srows='64', norms='full', crc='1', trim='1', mem='1')
    unknown = set(a.param) - set(p)
    if unknown:
        raise ValueError('unknown parameters {}'.format(sorted(unknown)))
    p.update(a.param)
    tol, itol, rtol, rhstol = (float(p[k]) for k in ('tol', 'itol', 'rtol', 'rhstol'))
    single = p['near'] != 'c128' or p['far'] != 'c128'
    if p['near'] not in ('c128', 'c64', 'c64r', 'c64a', 'c64ra') or p['far'] not in ('c128', 'c64') or p['inv'] not in ('mixed', 'c64', 'i16', 'cast', 'c128') or p['prod'] not in ('c64', 'up', 'mix'):
        raise ValueError('unsupported storage option')
    oplimit = max(30*tol, 1e-11, 1e-6 if single else 0.) if p['oplimit'] == 'auto' else float(p['oplimit'])
    gate = max(100*rtol, 10*oplimit, 1e-12) if p['gate'] == 'auto' else float(p['gate'])
    near, far = (C128 if p[k] == 'c128' else C64 for k in ('near', 'far'))
    sample = C64 if p['sample'] == 'c64' else C128
    EVIDENCE.update(resolved=dict(p, oplimit=oplimit, gate=gate))
    MODE.update(prod=p['prod'], stop=p['stop'], xtol=float(p['xtol']), equil=p['equil'] == '1', early=int(p['early']), floor=float(p['floor']))
    memory = Memory() if p['mem'] == '1' else None

    if 'ghost_backend.compressed.hmatrix_factor' in sys.modules:
        raise RuntimeError('hmatrix_factor was imported before its limits were set')
    from ghost_backend.compressed import factor as F, hmatrix as H
    from ghost_backend.twod import constants
    import ghost_backend.twod.solver as solver
    import ghost_backend.linalg.sweep as sweep

    # ---- gates and tolerances ------------------------------------------------
    H.TOLERANCE, H.OPERATOR_ERROR_LIMIT, H.SAMPLE_MIN_ROWS = tol, oplimit, int(p['srows'])
    F.SOLVE_BACKWARD_ERROR_LIMIT = gate
    F.CONDITION_PROBE_BACKWARD_ERROR_LIMIT = max(gate, F.CONDITION_PROBE_BACKWARD_ERROR_LIMIT)
    F.REFINEMENT_BACKWARD_ERROR = rtol
    F.PRECONDITIONER_TOLERANCE = itol
    F.COMPACT_PRECONDITIONER_TOLERANCE = max(itol, F.COMPACT_PRECONDITIONER_TOLERANCE)
    F.CompressedFactor.inverse.__defaults__ = (0, False, gate)
    constants.DENSE_LINEAR_BACKWARD_ERROR_MAX = gate
    solver.DENSE_LINEAR_BACKWARD_ERROR_MAX = gate
    if p['sweep'] == 'chunk':
        import sweep_chunked
        from ghost_backend.execution.metrics import timed_stage
        from ghost_backend.execution.options import factor_blas_threads
        sweep.solve = timed_stage('rhs_compression')(factor_blas_threads(sweep_chunked.make(rhstol, gate)))
    else:
        rewrite(sweep, 'solve', [('2e-15*norm', '{!r}*norm'.format(rhstol), 3),
                                 ('error > 1e-14', 'error > {!r}'.format(max(1e-14, 5*rhstol)), 1)])
    from ghost_backend.compressed import hmatrix_factor as HF, hmatrix_build as HB
    assert HF.SOLVE_BACKWARD_ERROR_LIMIT == gate

    # ---- operator storage ----------------------------------------------------
    base = H.BlockRow.__init__
    smallest = [np.inf]

    def store(value, dtype):
        if value is None or value.dtype == dtype:
            return value
        with np.errstate(over='raise'):
            out = np.ascontiguousarray(value).astype(dtype)
        return out

    lists = {}

    def block_init(self, row, start, stop, ranges, u, v, kind=0):
        seed = (20261222, kind, row, start) if kind != 1 and 'r' in p['near'] else None
        if kind == 0 and p['near'].endswith('a'):
            u = packed.Kept(u, packed.near_mask(start, stop, H._range_ids(ranges), lists['near']), seed)
        elif seed and u.dtype == C128:
            u = packed.dithered(u, seed)
        else:
            dtype = far if kind == 1 else near
            u, v = store(u, dtype), store(v, dtype)
        base(self, row, start, stop, ranges, u, v, kind)

    def checksum(self):
        meta = (self.kind, self.row, self.start, self.stop, self.ranges, self.u.shape, None if self.v is None else self.v.shape)
        crc = zlib.crc32(repr(meta).encode('ascii'))
        for value in (self.columns, self.offsets):
            crc = zlib.crc32(value, crc)
        for value in (self.u, self.v):
            for part in (() if value is None else value.buffers() if hasattr(value, 'buffers') else (value[:],)):
                if part.nbytes:
                    crc = zlib.crc32(np.ascontiguousarray(part), crc)
        return crc
    H.BlockRow._checksum = checksum
    H.BlockRow.__init__ = block_init
    if p['crc'] == '0':
        H.BlockRow._checksum = lambda self: 0
    assemble = rewrite(H, '_assemble', [
        ('target._reserve(16*(b - a)*len(columns)', 'target._reserve({}*(b - a)*len(columns)'.format(near().itemsize), 1)])

    def prepared(oracle, targets):
        if p['near'].endswith('a'):
            lists['near'] = packed.neighbour_lists(targets[0].tree, targets[0].coordinates, targets[0].radius)
        assemble(oracle, targets)
        lists.clear()
        for target in targets:
            extra = sum(r.u.nbytes - r.u.base.nbytes for r in target.near if isinstance(r.u, packed.Kept))
            target._reserve(extra)
            target.evidence['retained_bytes'] = target.bytes
    H._assemble = prepared
    rewrite(H, '_sample', [
        ('target._reserve(16*len(rows)*n', 'target._reserve({}*len(rows)*n'.format(sample().itemsize), 1),
        ('np.empty((len(rows), n), complex)', 'np.empty((len(rows), n), np.dtype({!r}))'.format(sample().dtype.str), 1)])

    # ---- products ------------------------------------------------------------
    op = H.HMatrixOperator

    def apply(block, x):
        """Block row times x: complex64 throughout, or complex128 with chunkwise upcasts."""
        double = MODE['prod'] == 'up' or MODE['prod'] == 'mix' and block.v is None
        dtype = C128 if double or block.u.dtype == C128 else C64
        x = x.astype(dtype, copy=False)
        if block.v is None:
            return packed.multiply(block.u, x, dtype)
        return packed.multiply(block.u, packed.multiply(block.v, x, dtype), dtype)

    def forward(self, x, order):
        out = np.zeros((self.n, x.shape[1]), complex)
        def visit(row):
            columns = row.columns if order is None else order[row.columns]
            out[row.start:row.stop] += apply(row, x[columns])
        self._passes(visit)
        return out
    op._forward = forward

    positions = op.matmul_positions
    def matmul_positions(self, x, trans=0):
        """Transposed products (condition probes) block by block in complex128."""
        if trans == 0:
            return self._forward(x, None)
        out = np.zeros((self.n, x.shape[1]), complex)
        for row in sorted(self.near + self.far + self.dense_far, key=lambda r: (r.kind, r.row)):
            self.checkpoint()
            y = x[row.start:row.stop]
            if trans == 2:
                y = y.conj()
            value = packed.multiply_transposed(row.u, y, C128)
            if row.v is not None:
                value = packed.multiply_transposed(row.v, value, C128)
            if trans == 2:
                np.conjugate(value, out=value)
            for (i, j), offset in zip(row.ranges, row.offsets):
                out[i:j] += value[offset:offset + j - i]
        return out
    op.matmul_positions = matmul_positions

    # Range products of the inverse construction run in the storage precision.
    work = C64 if p['inv'] in ('c64', 'i16') else C128

    def range_matmul(self, r0, r1, c0, c1, x, adjoint=False, *, selected=None):
        if selected is None:
            selected = self._within(r0, r1, c0, c1)
        dtype = work
        x = np.asarray(x, dtype)
        if not adjoint:
            out = np.zeros((r1 - r0, x.shape[1]), dtype)
            def visit(item):
                row, pieces = item
                source, value = (row.u if row.v is None else row.v), None
                for o, i, j in pieces:
                    part = packed.multiply(source, x[i:j], dtype, (o, o + j - i))
                    value = part if value is None else np.add(value, part, out=value)
                if row.v is not None:
                    value = packed.multiply(row.u, value, dtype)
                out[row.start - r0:row.stop - r0] += value
            for key in sorted(selected):
                self._map(visit, selected[key])
            return out
        out = np.zeros((c1 - c0, x.shape[1]), dtype)
        def visit(item):
            row, pieces = item
            y = x[row.start - r0:row.stop - r0].conj()
            source = row.u
            if row.v is not None:
                y, source = packed.multiply_transposed(row.u, y, dtype), row.v
            return [(i, j, packed.multiply_transposed(source, y, dtype, (o, o + j - i)).conj()) for o, i, j in pieces]
        for key in sorted(selected):
            for parts in self._map(visit, selected[key]):
                for i, j, value in parts:
                    out[i:j] += value
        return out
    op.range_matmul = range_matmul
    if near is C64 and far is C64:
        rewrite(H, '_get_positions', [('np.zeros((len(rows), len(cols)), complex)',
                                       'np.zeros((len(rows), len(cols)), np.complex64)', 1)], owner=op)

    if p['norms'] == 'sample':
        # The gates need only the scale of the operator: use the exact sample rows.
        def norms(self):
            n = self.n
            value = float(self.sample_norm.max())
            self.row_norm = np.full(n, value); self.row_max = np.full(n, value)
            self.column_norm = np.full(n, value)
            self.row_error = np.zeros(n); self.row_error[self.order] = self.near_tail
            self.column_error = np.zeros(n)
            self.dimensionless_norms = (self.compression_norm, self.compression_norm)
        op._norms = norms

    # ---- inverse -------------------------------------------------------------
    HF.HMatrixFactor.__init__ = rewrite(HF, '__init__', [('self.initial_preconditioner_tolerance = 1e-10', 'pass', 1),
        ('super().__init__(', 'super(HMatrixFactor, self).__init__(', 1)], owner=HF.HMatrixFactor)
    HF.HMatrixFactor._upgrade_preconditioner = lambda self: False
    system = HF.HMatrixSystem
    if p['inv'] in ('c64', 'i16'):
        single_inverse(HF, HB, system, p['inv'])
    elif p['inv'] == 'mixed':
        mixed_inverse(HF, HB, system)
    elif p['inv'] == 'cast':
        built = system.__init__
        def init(self, *args, **kwargs):
            built(self, *args, **kwargs)
            self.bytes = self.permutation.nbytes + cast_tree(self.root)
            self.evidence['bytes'] = self.bytes
        system.__init__ = init
    if p['inv'] not in ('c128', 'mixed'):
        full = system.apply
        def precondition(self, b, solve=False, trans=0):
            """D_c inv(D_r A D_c) D_r b, in complex64 on columns scaled to unit maximum."""
            b = np.asarray(b)
            vector = b.ndim == 1
            if vector:
                b = b[:, None]
            size = np.maximum(np.abs(b).max(axis=0), 1e-300)
            scaled = np.empty((self.n, b.shape[1]), C64, order='F')
            np.divide(b, size, out=scaled, casting='same_kind')
            if hasattr(self, '_scales'):
                if not hasattr(self, '_original'):
                    self._original = tuple(s[self.operator.position] for s in self._scales)
                before, after = self._original if trans == 0 else self._original[::-1]
                scaled *= before
            out = full(self, scaled, solve=solve, trans=trans)
            if hasattr(self, '_scales'):
                out *= after
            out = out.astype(C128)
            out *= size
            return out[:, 0] if vector else out
        system.apply = precondition
        import ghost_backend.linalg.hierarchical as hf
        rewrite(hf, 'solve', [('np.result_type(b, np.complex128)', 'np.asarray(b).dtype', 1)], owner=hf.Node)

    # ---- refinement, GMRES when it contracts slowly, honest floor -------------
    history = EVIDENCE.setdefault('refinement', [])
    # A complex64 product has a rounding floor: a stalled GMRES keeps its last
    # iterate when that already meets the acceptance gate.
    F.CompressedFactor._gmres = rewrite(F, '_gmres', [
        ("            error = HierarchicalRejected\n",
         "            if np.isfinite(worst) and worst <= SOLVE_BACKWARD_ERROR_LIMIT:\n"
         "                self.event['gmres_floor'] = max(self.event.get('gmres_floor', 0.), worst)\n"
         "                return x\n"
         "            error = HierarchicalRejected\n", 1)], owner=F.CompressedFactor)

    def refine(self, b, trans):
        """Refinement in complex128 vectors.

        stop=x: the correction dx of a step contracting by rho leaves about
        rho*|dx|, so the loop ends when that is below xtol*|x| in every column
        (at least one correction is always made). Slow contraction goes to GMRES.
        """
        x = np.asarray(self.factor.apply(b, solve=True, trans=trans)).astype(C128, copy=False)
        weight = (self.a.compression_rows if trans else self.a.compression_columns)[self.a.position][:, None]
        size = np.linalg.norm(x/weight, axis=0)
        steps, contraction, previous = [], [], np.inf
        last, active, slow = size, np.arange(b.shape[1]), False
        residual = None
        for step in range(40):
            self.checkpoint()
            # The first corrections need only a few digits of the residual.
            chosen = MODE['prod']
            if step < MODE['early'] and MODE['stop'] == 'x' and trans == 0:
                MODE['prod'] = 'c64'
            try:
                residual = b[:, active] - self.a.matmul(x[:, active], trans)
            finally:
                MODE['prod'] = chosen
            errors, _ = self._backward_errors(x[:, active], b[:, active], residual, trans)
            worst = float(np.max(errors))
            steps.append(worst)
            if not np.isfinite(worst):
                break
            if MODE['stop'] == 'r':
                keep = errors > F.REFINEMENT_BACKWARD_ERROR
                if not np.any(keep):
                    active = active[:0]
                    break
                if step >= 1 and worst > .3*previous:
                    slow = True
                    break
                previous = worst
                active, residual = active[keep], residual[:, keep]
                x[:, active] += self.factor.apply(residual, solve=True, trans=trans)
                self.event['refinement_steps'] += 1
                continue
            dx = self.factor.apply(residual, solve=True, trans=trans)
            x[:, active] += dx
            self.event['refinement_steps'] += 1
            now = np.linalg.norm(dx/weight, axis=0)
            rho = now/np.maximum(last, 1e-300)
            contraction.append(float(np.max(rho)))
            estimate = now*np.clip(rho/np.maximum(1-rho, .1), 1e-2, None)/np.maximum(size[active], 1e-300)
            # |x| of a rough basis vector says little about its smooth, radiating part.
            # That part starts off by about the contraction of this inverse and gains the
            # same factor per step, so the worst contraction seen also fixes a step count.
            worst_rho = float(np.max(rho))
            if step:
                self._rate = max(getattr(self, '_rate', 0.), worst_rho)
            else:
                self._start = max(getattr(self, '_start', 0.), min(1., worst_rho))
            keep = estimate > MODE['xtol']
            rate = getattr(self, '_rate', 0.)
            if MODE['floor'] and (not rate or max(self._start, rate)*rate**(step+1) > MODE['floor']):
                keep[:] = True
            if not np.any(keep):
                active = active[:0]
                break
            if step >= 2 and float(np.max(rho[keep])) > .25 and self.tolerance > 1.1e-8 and not getattr(self, '_fixed', False):
                # The backward error is no accuracy measure for a badly scaled
                # system, so a weak inverse is rebuilt rather than left to GMRES.
                stronger = max(1e-8, 1e-2*self.tolerance)
                history.append(dict(columns=b.shape[1], trans=trans, errors=steps, contraction=contraction,
                                    gmres_columns=0, slow=True, final=worst, rebuilt=stronger))
                dx = residual = None
                self._rate = self._start = 0.
                self._build(stronger)
                return self._refine(b, trans)
            if step >= 2 and float(np.max(rho[keep])) > .7:
                active, slow = active[keep], True
                break
            active, last = active[keep], now[keep]
        record = dict(columns=b.shape[1], trans=trans, errors=steps, contraction=contraction)
        self.event['max_refinements'] = max(self.event['max_refinements'], len(steps))
        if len(active):
            self.event['gmres_columns'] += len(active)
            for start in range(0, len(active), F.GMRES_BATCH):
                chunk = active[start:start+F.GMRES_BATCH]
                x[:, chunk] = self._gmres(b[:, chunk], x[:, chunk], trans)
        residual = self.a.matmul(x, trans)
        residual -= b
        if slow and MODE['stop'] == 'x':
            left = np.linalg.norm(self.factor.apply(residual, solve=True, trans=trans)/weight, axis=0)
            record['forward'] = float(np.max(left/np.maximum(size, 1e-300)))
            if trans == 0 and record['forward'] > 1e-7:
                raise F.HierarchicalRejected('Solution error estimate {:.1e} after GMRES.'.format(record['forward']))
        record.update(gmres_columns=len(active), slow=slow,
                      final=float(np.max(self._backward_errors(x, b, residual, trans)[0])))
        history.append(record)
        return x, residual
    F.CompressedFactor._refine = refine

    # ---- evidence ------------------------------------------------------------
    construct = system.__init__
    def constructed(self, *args, **kwargs):
        construct(self, *args, **kwargs)
        EVIDENCE.setdefault('inverses', []).append(dict(bytes=self.bytes, max_rank=self.evidence['max_rank'],
                                                         tolerance=self.tolerance))
    system.__init__ = constructed
    evidence = op._evidence
    def describe(self, near_entries):
        evidence(self, near_entries)
        EVIDENCE.setdefault('operators', []).append(dict(bytes=self.bytes, near=self.evidence['near_bytes'],
            far=self.evidence['far_bytes'], sample=self.sample_values.nbytes, max_rank=self.evidence['max_rank'],
            mean_rank=self.evidence['mean_rank'], sampled_row_error=self.sampled_row_error,
            scaled_sampled_row_error=self.scaled_sampled_row_error, coefficients=self.fetch_entries))
    op._evidence = describe
    if p['trim'] == '1':
        from ghost_backend.execution.memory import release_free_heap
        def trimmed(function):
            def call(*args, **kwargs):
                value = function(*args, **kwargs)
                release_free_heap()
                return value
            return call
        H._assemble = trimmed(H._assemble)
        system.__init__ = trimmed(system.__init__)
    if memory is not None:
        H._assemble = memory.wrap(H._assemble, 'assembly')
        system.__init__ = memory.wrap(system.__init__, 'inverse')
        sweep.solve = memory.wrap(sweep.solve, 'solve')
        solver._farfield_linear_density_many = memory.wrap(solver._farfield_linear_density_many, 'farfield')
        import ghost_backend.twod.fields as fields
        inner = fields.solve_fields
        def solve_fields(mesh, matrix, k0, angles, rhs_builder, *args, **kwargs):
            return inner(mesh, matrix, k0, angles, memory.wrap(rhs_builder, 'rhs'), *args, **kwargs)
        fields.solve_fields = memory.wrap(solve_fields, 'fields')
        EVIDENCE['rss_peaks'] = memory.peaks
    import atexit
    import json
    if a.json:
        def dump():
            with open(a.json+'.evidence', 'w') as f:
                json.dump(EVIDENCE, f, indent=1, default=float)
        atexit.register(dump)


def cast_tree(node):
    """Convert every array of a finished inverse tree to complex64; returns its bytes."""
    total = 0
    if getattr(node, 'lu', None) is not None:
        lu, piv = node.lu
        node.lu = (np.asfortranarray(lu.astype(C64)), piv)
        total += node.lu[0].nbytes + 8*len(piv)
    if node.leaf:
        return total
    for name in ('e1', 'e2', 'v12', 'v21'):
        value = getattr(node, name)
        value = value.astype(C64, order='K')
        setattr(node, name, value)
        total += value.nbytes
    return total + cast_tree(node.left) + cast_tree(node.right)


def pack_node(node):
    """Store the arrays of one inverse node in 16-bit integers; returns the change of bytes."""
    change = 0
    if node.lu is not None:
        lu, piv = node.lu
        value = packed.Packed(lu, 'i16', 'col')
        change += value.nbytes - lu.nbytes
        node.lu = value, piv
    if not node.leaf:
        for name, by in (('e1', 'col'), ('e2', 'col'), ('v12', 'row'), ('v21', 'row')):
            old = getattr(node, name)
            if old.size:
                value = packed.Packed(old, 'i16', by)
                change += value.nbytes - old.nbytes
                setattr(node, name, value)
    return change


def equilibration(real):
    """Row and column scales from the near blocks (which hold the largest entries), as a system method."""
    def scales(self, operator):
        if not hasattr(self, '_scales'):
            n = operator.n
            row, col = np.ones(n, real), np.ones(n, real)
            if MODE['equil']:
                peak = np.zeros(n)
                for r in operator.near:
                    peak[r.start:r.stop] = np.maximum(peak[r.start:r.stop], np.abs(r.u[:]).max(axis=1))
                row = (1/np.where(peak > 0, peak, 1.)).astype(real)
                peak = np.zeros(n)
                for r in operator.near:
                    np.maximum.at(peak, r.columns, (np.abs(r.u[:])*row[r.start:r.stop, None]).max(axis=0))
                col = (1/np.where(peak > 0, peak, 1.)).astype(real)
            self._scales = row[:, None], col[:, None]
        return self._scales
    return scales


def mixed_inverse(HF, HB, system):
    """complex64 storage of an inverse built and applied in complex128 arithmetic.

    The Woodbury system of a node is formed from the ALREADY ROUNDED factors
    and kept in complex128. The stored tree is then the inverse of a matrix
    close to A in the backward sense even when diagonal sub-blocks are nearly
    singular (Woodbury condition numbers up to 3e9 for the dielectric cases),
    where rounding a finished tree, or building it in complex64, fails.
    """
    import ghost_backend.linalg.hierarchical as hf

    def single(self, value):
        lu = isinstance(value, tuple)
        old = value[0] if lu else value
        new = old.astype(C64, order='K')
        self.bytes += new.nbytes-old.nbytes
        return (new, value[1]) if lu else new
    system.single = single
    HB._wide = lambda a, x: packed.multiply(a, x.astype(C128), C128)
    rewrite(HB, 'build', [
        ('raw = oracle.get(ids, ids)', 'raw = system.leaf_matrix(oracle, ids)', 1),
        ('node.lu = system.factor(raw)', 'node.lu = system.single(system.factor(raw))', 1),
        ('node.e1 = _solve_in_place(system, node.left, node.u12)', 'node.e1 = system.single(_solve_in_place(system, node.left, node.u12))', 1),
        ('node.e2 = _solve_in_place(system, node.right, node.u21)', 'node.e2 = system.single(_solve_in_place(system, node.right, node.u21))', 1),
        ('node.v21 @ node.e1', '_wide(node.v21, node.e1)', 1), ('node.v12 @ node.e2', '_wide(node.v12, node.e2)', 1)])
    system.scales = equilibration(np.float64)
    plain = HF._RangeBlock

    class ScaledBlock(plain):
        """Off-diagonal block of D_r A D_c."""
        def matmul(self, rhs):
            y = plain.matmul(self, self.right[self.c0:self.c1]*rhs)
            y *= self.left[self.r0:self.r1]
            return y

        def project_adjoint(self, basis):
            result = plain.project_adjoint(self, self.left[self.r0:self.r1]*basis)
            result *= self.right[self.c0:self.c1]
            return result
    HF._RangeBlock = ScaledBlock
    HF.DIRECT_QR_LIMIT = 0      # that path reads unscaled coefficients

    def leaf_matrix(self, oracle, ids):
        raw = oracle.get(ids, ids)
        left, right = self.scales(self.operator)
        r0, r1 = HF._span(self.operator.position[np.asarray(ids, np.int64)])
        raw = np.asarray(raw, C128)*left[r0:r1]
        raw *= right[r0:r1].T
        return raw
    system.leaf_matrix = leaf_matrix
    full = system.apply

    def precondition(self, b, solve=False, trans=0):
        """D_c inv(D_r A D_c) D_r b in complex128."""
        b = np.asarray(b)
        if not hasattr(self, '_original'):
            self._original = tuple(s[self.operator.position] for s in self._scales)
        before, after = self._original if trans == 0 else self._original[::-1]
        if b.ndim == 1:
            before, after = before[:, 0], after[:, 0]
        out = full(self, b*before, solve=solve, trans=trans)
        out *= after
        return out
    system.apply = precondition
    compress = system.compress_block

    def compress_block(self, oracle, rows, cols):
        ScaledBlock.left, ScaledBlock.right = self.scales(self.operator)
        u, v, error = compress(self, oracle, rows, cols)
        return u, v.astype(C64, order='K'), error
    system.compress_block = compress_block
    hf.Node.solve_into = solve_packed


def solve_packed(self, b, result, trans=0):
    """hf.Node.solve_into for packed or rounded nodes, in the arithmetic of ``b``."""
    import scipy.linalg as la
    dtype = b.dtype.type
    checkpoint = getattr(self, 'checkpoint', None)
    if checkpoint is not None:
        checkpoint()

    def lu(rhs):
        value, piv = self.lu
        if isinstance(value, packed.Packed):
            value = np.asfortranarray(value.decode())
        return la.lu_solve((value, piv), rhs, trans=trans, check_finite=False)
    if self.leaf:
        result[...] = lu(b)
        return
    n = self.left.n
    if self.lu is None:
        self.left.solve_into(b[:n], result[:n], trans)
        self.right.solve_into(b[n:], result[n:], trans)
        return
    r = self.e1.shape[1]
    if trans == 0:
        self.left.solve_into(b[:n], result[:n])
        self.right.solve_into(b[n:], result[n:])
        z1, z2 = result[:n], result[n:]
        correction = lu(np.vstack((packed.multiply(self.v12, z2, dtype), packed.multiply(self.v21, z1, dtype))))
        z1 -= packed.multiply(self.e1, correction[:r], dtype)
        z2 -= packed.multiply(self.e2, correction[r:], dtype)
        return
    def product(a, x):
        if trans == 1:
            return packed.multiply_transposed(a, x, dtype)
        return packed.multiply_transposed(a, x.conj(), dtype).conj()
    correction = lu(np.vstack((product(self.e1, b[:n]), product(self.e2, b[n:]))))
    result[:n] = b[:n]-product(self.v21, correction[r:])
    result[n:] = b[n:]-product(self.v12, correction[:r])
    self.left.solve_into(result[:n], result[:n], trans)
    self.right.solve_into(result[n:], result[n:], trans)


def single_inverse(HF, HB, system, fmt):
    """Build the HODLR inverse entirely in complex64."""
    import scipy.linalg as la
    import ghost_backend.linalg.hierarchical as hf
    eps = float(np.finfo(np.float32).eps)
    rewrite(HB, '_solve_in_place', [('np.complex128', 'np.complex64', 3)])
    rewrite(HB, 'build', [('len(ids)**2*16', 'len(ids)**2*8', 1), ('16*(r+s)**2', '8*(r+s)**2', 1),
                          ('16*((r+s)**2+2*r*s)', '8*((r+s)**2+2*r*s)', 1),
                          ('np.eye(r+s, dtype=complex', 'np.eye(r+s, dtype=np.complex64', 1),
                          ('raw = oracle.get(ids, ids)', 'raw = system.leaf_matrix(oracle, ids)', 1)])

    def gaussian(rng, n, k):
        out = np.empty((n, k), C64)
        rng.standard_normal(dtype=np.float32, out=out.view(np.float32).reshape(n, 2*k))
        return out

    def sampled(block, threshold, maximum_rank, rng, start=32):
        """hf.compress_sampled with complex64 products, QR and SVD."""
        from ghost_backend.compressed.construction import workspace, product_bytes, MIB
        m, n = block.shape
        limit = min(int(maximum_rank), min(m, n)//2)
        q = np.empty((m, 0), C64)
        width = max(1, min(int(start), n, max(limit, 1)))
        while True:
            block.checkpoint()
            with workspace(block, 'sample products', 24*n*width+product_bytes(block, width)//2, q):
                y = block.matmul(gaussian(rng, n, width))
            floor = 16*eps*float(np.max(np.linalg.norm(y, axis=0)))
            if q.shape[1]:
                for _ in range(2):
                    y -= q @ (q.conj().T @ y)
            error = float(np.max(np.linalg.norm(y, axis=0)))/np.sqrt(2.)
            if error <= max(threshold, floor):
                break
            remaining = limit - q.shape[1]
            if remaining <= 0:
                raise hf.HierarchicalCapacityRejected('Off-diagonal rank exceeds {} (sampled residual {:.3g}).'.format(limit, error))
            extension = la.qr(y[:, :min(width, remaining)], mode='economic', check_finite=False)[0]
            if q.shape[1]:
                extension -= q @ (q.conj().T @ extension)
                extension = la.qr(extension, mode='economic', check_finite=False)[0]
            q = np.hstack((q, extension))
            width = min(32, n)
        if not q.shape[1]:
            return q, np.empty((0, n), C64), error
        projected = block.project_adjoint(q)
        w, r = la.qr(projected, mode='economic', overwrite_a=True, check_finite=False)
        try:
            u, s, zh = la.svd(r.conj().T, full_matrices=False, check_finite=False)
        except np.linalg.LinAlgError:
            u, s, zh = la.svd(r.conj().T, full_matrices=False, check_finite=False, lapack_driver='gesvd')
        rank = int(np.count_nonzero(s > threshold))
        left = np.asfortranarray(q @ u[:, :rank])
        np.conjugate(w, out=w)
        right = zh[:rank] @ w.T
        right *= s[:rank, None]
        return left, right, error

    class RangeBlock(HF._RangeBlock):
        """Off-diagonal block of D_r A D_c."""
        def matmul(self, rhs):
            y = self.operator.range_matmul(self.r0, self.r1, self.c0, self.c1, self.right[self.c0:self.c1]*rhs,
                                           selected=self.selected)
            y *= self.left[self.r0:self.r1]
            return y

        def project_adjoint(self, basis):
            width = basis.shape[1]
            result = np.empty((self.shape[1], width), C64, order='F')
            for start in range(0, width, HF.PROJECTION_COLUMNS):
                self.checkpoint()
                stop = min(width, start + HF.PROJECTION_COLUMNS)
                result[:, start:stop] = self.operator.range_matmul(self.r0, self.r1, self.c0, self.c1,
                    self.left[self.r0:self.r1]*basis[:, start:stop], adjoint=True, selected=self.selected)
            result *= self.right[self.c0:self.c1]
            return result

    def compress_block(self, oracle, rows, cols):
        operator = self.operator
        r0, r1 = HF._span(operator.position[np.asarray(rows, np.int64)])
        c0, c1 = HF._span(operator.position[np.asarray(cols, np.int64)])
        block = RangeBlock(operator, r0, r1, c0, c1, self.checkpoint)
        block.construction = self.construction
        block.left, block.right = self.scales(operator)
        rng = np.random.default_rng((hf.SAMPLE_SEED, r1 - r0, c1 - c0, r0, c0))
        norm = float(np.linalg.norm(block.matmul(gaussian(rng, c1 - c0, HF.PROBES))))/np.sqrt(2*HF.PROBES)
        u, v, error = sampled(block, max(norm, 1e-30)*self.tolerance*.25, HF.MAX_INVERSE_RANK, rng)
        self.range_blocks += 1
        self.ranks.append(u.shape[1])
        return u, v, error
    system.compress_block = compress_block

    if fmt == 'i16':
        construct = system.build

        def build(self, oracle, ids):
            """Pack each finished node, so only one node at a time is in complex64."""
            node = construct(self, oracle, ids)
            self.bytes += pack_node(node)
            return node
        system.build = build
        hf.Node.solve_into = solve_packed

    system.scales = equilibration(np.float32)

    def leaf_matrix(self, oracle, ids):
        raw = np.asarray(oracle.get(ids, ids)).astype(C64, copy=False)
        left, right = self.scales(self.operator)
        r0, r1 = HF._span(self.operator.position[np.asarray(ids, np.int64)])
        raw *= left[r0:r1]
        raw *= right[r0:r1].T
        return raw
    system.leaf_matrix = leaf_matrix
