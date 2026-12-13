"""Checked HODLR inverse of a hierarchical operator, gated by exact sample rows.

The inverse tree is the compressed backend's (``compressed.inverse``): every
node keeps the LU of its Woodbury correction. Its off-diagonal blocks are
unions of hierarchical blocks, compressed by a bounded QR or the adaptive
randomized range finder (``linalg.hierarchical.compress_sampled``) through products with the
retained factors, so the inverse never reads a coefficient twice.

Solves keep the compressed backend's acceptance (refinement to a normwise
backward error of 3e-15 against the retained operator, GMRES on stalled
columns, the 1e-12 physical bound with dropped-route errors) and add the
measurement that replaces a per-row compression bound: the residual of every
solution column on the exactly evaluated sample rows must have a normwise
backward error within the same 1e-12. A failure rebuilds the operator once at
a tenth of its tolerance, then rejects the solve.
"""
import numpy as np
import scipy.linalg as la
import ghost_backend.linalg.hierarchical as hf
from ghost_backend.compressed.inverse import CompressedSystem
from ghost_backend.compressed.factor import (CompressedFactor, SOLVE_BACKWARD_ERROR_LIMIT,
                                             CONDITION_PROBE_BACKWARD_ERROR_LIMIT)
from ghost_backend.compressed.hmatrix import HMatrixRejected, DENSE_FALLBACK_LIMIT as HMATRIX_DENSE_FALLBACK_LIMIT
from ghost_backend.execution.metrics import timed_stage
from ghost_backend.linalg.workspace import equilibrated_backward_errors
from ghost_backend.execution.options import factor_blas_threads

# Hierarchical inverse ranks of electrically large 2-D bodies exceed the 256
# of the tile backend's cross approximation; storage still caps the build.
MAX_INVERSE_RANK = 2048
PROBES = 8
PROJECTION_COLUMNS = 64


# At the bottom of the inverse tree, a direct rank-revealing QR on
# retained entries costs less than multiple range passes and a projected
# SVD. It must never request a whole system or a new geometry evaluation.
DIRECT_QR_LIMIT = 192


def _small_qr(block, tolerance):
    """Return a truncated pivoted QR, or None to use ordinary range sampling.

    B[:, piv] = Q R. Discarding rows k: of R has exactly the Frobenius
    error of that tail in exact arithmetic. Keep the same quarter-budget as
    the sampled path, using the actual block norm instead of a probe estimate.
    """
    block = np.asarray(block, dtype=np.complex128)
    m, n = block.shape
    if not np.isfinite(block).all():
        raise ValueError('Nonfinite inverse block.')
    (householder, tau), r, piv = la.qr(block, mode='raw', pivoting=True, check_finite=False)
    # Scale before squaring so a change of units cannot overflow or
    # underflow the rank test. The norm of R is the norm of the block.
    magnitudes = abs(r)
    scale = float(magnitudes.max(initial=0.))
    if not np.isfinite(scale):
        return None
    if not scale:
        return np.empty((m, 0), complex), np.empty((0, n), complex), 0.
    magnitudes /= scale
    tail = np.sqrt(np.cumsum(np.sum(magnitudes**2, axis=1)[::-1])[::-1])
    rank = int(np.count_nonzero(tail > tail[0]*tolerance*.25))
    if rank > min(m, n)//2:
        return None
    # Form only the retained columns and detach both outputs from the
    # full input and reflector arrays before charging retained storage.
    q, _, info = la.lapack.zungqr(householder[:, :rank], tau[:rank], lwork=32*rank, overwrite_a=True)
    if info:
        return None
    error = float(scale*tail[rank])
    return q.copy(), np.ascontiguousarray(r[:rank, np.argsort(piv)]), error


class _RangeBlock:
    """Off-diagonal inverse block as permuted ranges of the hierarchical operator."""
    def __init__(self, operator, r0, r1, c0, c1, checkpoint):
        self.operator, self.r0, self.r1, self.c0, self.c1 = operator, r0, r1, c0, c1
        self.shape = (r1 - r0, c1 - c0)
        # This block lives for only one off-diagonal compression. Reuse
        # its partition in the workspace checks, probes and projections.
        self.selected = operator._within(r0, r1, c0, c1)
        self.checkpoint = checkpoint

    def matmul(self, rhs):
        return self.operator.range_matmul(self.r0, self.r1, self.c0, self.c1, np.asarray(rhs, complex),
                                          selected=self.selected)

    def project(self, basis):
        basis = np.asarray(basis, complex)
        width = basis.shape[1]
        # The caller prices the full output separately. Only the operator's
        # adjoint product temporaries are bounded by this column block size.
        result = np.empty((width, self.shape[1]), dtype=np.complex128)
        for start in range(0, width, PROJECTION_COLUMNS):
            self.checkpoint()
            stop = min(width, start + PROJECTION_COLUMNS)
            result[start:stop] = self.operator.range_matmul(
                self.r0, self.r1, self.c0, self.c1, basis[:, start:stop], adjoint=True,
                selected=self.selected).conj().T
        return result

    def product_workspace(self, width, adjoint=False):
        active_width = min(width, PROJECTION_COLUMNS) if adjoint else width
        required = self.operator.range_workspace_bytes(
            self.r0, self.r1, self.c0, self.c1, active_width, adjoint, selected=self.selected)
        # Conjugating the adjoint result briefly holds two block outputs after
        # the range tasks finish, even for a structurally empty range.
        return max(required, 32*self.shape[1]*active_width) if adjoint else required


def _span(positions):
    start = int(positions[0])
    if not np.array_equal(positions, np.arange(start, start + len(positions))):
        raise ValueError('Inverse blocks must be contiguous clusters of the operator tree.')
    return start, start + len(positions)


class HMatrixSystem(CompressedSystem):
    """CompressedSystem whose off-diagonal blocks come from range products."""
    # The retained operator permits a 16-MiB complex query. Other coefficient
    # oracles have different caps and retain the base class's smaller fallback.
    DENSE_FALLBACK_LIMIT = HMATRIX_DENSE_FALLBACK_LIMIT
    def __init__(self, operator, coordinates, tolerance, budget, checkpoint):
        # CompressedSystem's construction. BLAS stays on one thread (as for
        # its ACA builder): range products run on a thread team instead, and
        # the many small Woodbury products lose to a widened BLAS team.
        from ghost_backend.compressed.inverse import PreparedAccess
        if not np.isfinite(tolerance) or not 0 < tolerance < 1 or not np.isfinite(budget) or budget <= 0:
            raise ValueError('Invalid tolerance or storage budget.')
        self.operator = operator
        self.range_blocks = self.direct_qr_blocks = 0
        self.inverse_only = True
        self.n, self.budget = operator.n, budget
        self.checkpoint = checkpoint or (lambda: None)
        self.checkpoint()
        self.tolerance, self.leaf = tolerance, operator.leaf
        self.builder, self.inverse_threads = 'hmatrix_range_sampling', None
        self.bytes = 0; self.ranks = []; self.leaves = 0
        self.dense_fallbacks = 0; self.largest_dense_fallback = 0
        self.sampled_blocks = self.sampled_fallbacks = 0
        self.permutation = hf.spatial_order(np.asarray(coordinates, float), np.arange(operator.n),
                                            self.leaf, contact=operator.tree.contact)
        if not np.array_equal(self.permutation, operator.order):
            raise ValueError('Inverse and operator trees differ.')
        self.reserve(self.permutation.nbytes)
        from ghost_backend.execution.options import single_thread_blas
        from ghost_backend.compressed.construction import Construction
        self.construction = Construction(self)
        with self.construction.track(), single_thread_blas(), operator.product_scope():
            self.root = self.build(PreparedAccess(operator), self.permutation)
        self.evidence = dict(bytes=self.bytes, max_rank=max(self.ranks or [0]), leaves=self.leaves,
            accesses=operator.entries, oracle_calls=operator.calls, max_query_entries=operator.max_entries,
            relative_inf_error_bound=None, relative_one_error_bound=None, storage_budget=budget,
            inverse_only=True, inverse_builder=self.builder, range_blocks=self.range_blocks,
            direct_qr_blocks=self.direct_qr_blocks,
            max_inverse_rank=MAX_INVERSE_RANK, inverse_blas_threads=1,
            construction=dict(self.construction.evidence))
        self.evidence.update(dense_fallbacks=self.dense_fallbacks,
            largest_dense_fallback=self.largest_dense_fallback,dense_fallback_limit=self.DENSE_FALLBACK_LIMIT)

    def build(self, oracle, ids):
        from ghost_backend.compressed.hmatrix_build import build
        return build(self, oracle, ids)

    def compress_block(self, oracle, rows, cols):
        operator = self.operator
        r0, r1 = _span(operator.position[np.asarray(rows, np.int64)])
        c0, c1 = _span(operator.position[np.asarray(cols, np.int64)])
        # Leave the compact retry on its lower-storage sampling path.
        if self.tolerance < 1.e-6 and max(len(rows), len(cols)) <= DIRECT_QR_LIMIT:
            # _get gathers the retained operator, including low-rank pieces.
            # Scope the query, QR workspace and output buffers together.
            try:
                with self.construction.step('small inverse QR', 16*len(rows)*len(cols)*10 + 1024**2):
                    factors = _small_qr(oracle.get(rows, cols), self.tolerance)
            except (MemoryError, np.linalg.LinAlgError):
                factors = None
            if factors is not None:
                self.direct_qr_blocks += 1
                self.ranks.append(factors[0].shape[1])
                return factors
        block = _RangeBlock(operator, r0, r1, c0, c1, self.checkpoint)
        block.construction = self.construction
        rng = np.random.default_rng((hf.SAMPLE_SEED, r1 - r0, c1 - c0, r0, c0))
        with self.construction.step('norm probes', 48*(c1-c0)*PROBES+block.product_workspace(PROBES)):
            probes = rng.standard_normal((c1 - c0, PROBES)) + 1j*rng.standard_normal((c1 - c0, PROBES))
            norm = float(np.linalg.norm(block.matmul(probes)))/np.sqrt(2*PROBES)
        del probes
        u, v, error = hf.compress_sampled(block, max(norm, 1e-300)*self.tolerance*.25, MAX_INVERSE_RANK, rng)
        self.range_blocks += 1
        self.ranks.append(u.shape[1])
        return u, v, error


class HMatrixFactor(CompressedFactor):
    """CompressedFactor for ``HMatrixOperator`` with the exact sample-row gate."""

    small_product_blas_threads = 1
    _condition_stall_error = hf.HierarchicalProbeStall

    @factor_blas_threads
    def __init__(self, operator, *args, storage_budget_bytes=None, **kwargs):
        from ghost_backend.execution.memory_budget import current
        ledger = current()
        self.storage_forecast = dict(ledger.plan or {}) if ledger is not None else {}
        if storage_budget_bytes is None:
            from ghost_backend.compressed.runtime import hmatrix_storage_budget
            storage_budget_bytes = hmatrix_storage_budget()
        self.storage_allowance = int(storage_budget_bytes)
        # Calibrated on large single-dielectric systems: the coarse inverse
        # otherwise triggers an admitted rebuild during the first probes.
        # This is an initial guess, not a relaxed residual/condition policy;
        # the ordinary compact-inverse retry remains available under pressure.
        if getattr(operator.oracle, 'kind', None) == 'dielectric' and operator.n >= 4096:
            self.initial_preconditioner_tolerance = 1e-10
        super().__init__(operator, *args, storage_budget_bytes=storage_budget_bytes, **kwargs)
        self.event['initial_preconditioner_tolerance'] = getattr(self, 'initial_preconditioner_tolerance', 1e-8)
        self.event['solve_blas_threads'] = 1
        self.event['solve_blas_policy'] = 'small_products_within_requested_cap'

    def _refresh_inverse_budget(self):
        from ghost_backend.twod.assembly.polynomial_pair import retained_bytes
        self.budget = (self.storage_allowance - self.a.bytes
                     - getattr(self.a, 'reserved_partner_bytes', 0) - retained_bytes('compressed'))
        if self.budget <= 0:
            raise MemoryError('No compressed inverse storage remains after the operator rebuild.')

    def _build(self, tolerance):
        self.factor = None
        self.checkpoint()
        if self.a._far_checksum() != self.a.far_checksum:
            raise HMatrixRejected('Low-rank factors changed after operator validation.')
        self.factor = timed_stage('factorization')(HMatrixSystem)(self.a, self.a.coordinates, tolerance,
                                                                  self.budget, self.checkpoint)
        self.tolerance = tolerance; self.event['factorizations'] += 1
        self.event['preconditioners'].append(self.factor.evidence)

    def _dimensionless_denominator(self, x, b, trans=0):
        rows = self.a.compression_rows[self.a.position]
        columns = self.a.compression_columns[self.a.position]
        if trans:
            rows, columns = columns, rows
        norm = self.a.dimensionless_norms[int(bool(trans))]
        denominator = np.maximum(norm*np.max(abs(x)/columns[:, None], axis=0)
                                 + np.max(abs(b)*rows[:, None], axis=0), 1e-300)
        return rows, denominator

    def _backward_errors(self, x, b, residual, trans):
        physical, denominator = super()._backward_errors(x, b, residual, trans)
        rows, scaled_denominator = self._dimensionless_denominator(x, b, trans)
        scaled = np.max(abs(residual)*rows[:, None], axis=0)/scaled_denominator
        # GMRES works in physical coordinates. This conservative absolute
        # target also satisfies the dimensionless stopping criterion.
        return np.maximum(physical, scaled), np.minimum(denominator, scaled_denominator/rows.max())

    def sampled_errors(self, x, b):
        """Normwise backward errors of ``x`` on the exactly evaluated sample rows."""
        residual, _ = self.a.sample_residual(x, b)
        norm = self.a.operator_norm
        denominator = np.maximum(norm*np.max(abs(x), axis=0) + np.max(abs(b), axis=0), 1e-300)
        physical = np.max(abs(residual), axis=0)/denominator
        rows, scaled_denominator = self._dimensionless_denominator(x, b)
        sample_rows = self.a.order[self.a.sample_rows]
        scaled = np.max(abs(residual)*rows[sample_rows, None], axis=0)/scaled_denominator
        return np.maximum(physical, scaled)

    def _sheet_errors(self, x, b, residual):
        """Equilibrated 1-norm residual on the retained operator, as in dense LU."""
        scaling = self.a.equilibrate()
        width = max(1, (4 * 1024**2) // (x.dtype.itemsize * len(x)))
        errors = np.empty(x.shape[1], dtype=float)
        for first in range(0, len(errors), width):
            self.checkpoint()
            sl = slice(first, first + width)
            errors[sl] = equilibrated_backward_errors(x[:, sl], b[:, sl], residual[:, sl], scaling)
        return errors

    def _sheet_refine(self, x, b, residual):
        """Correct one whole incident batch in place, preserving the accepted operator."""
        before = float(np.max(self._sheet_errors(x, b, residual)))
        if not np.isfinite(before):
            raise HMatrixRejected('Nonfinite equilibrated sheet solve residual.')
        self.event['sheet_before'] = max(self.event.get('sheet_before', 0.), before)
        after = before
        if before > SOLVE_BACKWARD_ERROR_LIMIT:
            # The retained and exact operators can straddle the limit for
            # adjacent incident angles. Correct the complete batch once.
            # inverse() returns A x - b, so subtract the approximate solve.
            self.checkpoint()
            x -= self.factor.apply(residual, solve=True, trans=0)
            np.subtract(self.a.matmul(x), b, out=residual)
            checked, sampled = self.reconstruction_errors(x, b, residual)
            after = float(np.max(checked))
            if not np.isfinite(after) or after > SOLVE_BACKWARD_ERROR_LIMIT:
                raise HMatrixRejected('Sheet correction failed its backward error checks.')
            self.event['max_sampled_backward_error'] = max(
                self.event['max_sampled_backward_error'], float(np.max(sampled)))
            self.event['sheet_corrected_columns'] = self.event.get('sheet_corrected_columns', 0) + x.shape[1]
            self.event['sheet_corrected_batches'] = self.event.get('sheet_corrected_batches', 0) + 1
        self.event['sheet_checked_error'] = max(self.event.get('sheet_checked_error', 0.), after)
        self.event['max_backward_error'] = max(self.event['max_backward_error'], after)

    def reconstruction_errors(self, x, b, residual):
        """Check physical, scaled and exact-row errors on every reconstructed column."""
        # Exact sample products gather x in tree order. Limit that gather to
        # 4 MiB or a single column for systems larger than that.
        width = max(1, (4 * 1024**2) // (x.dtype.itemsize * len(x)))
        errors = np.empty(x.shape[1], dtype=float)
        sampled = np.empty_like(errors)
        for first in range(0, len(errors), width):
            self.checkpoint()
            cols = slice(first, first + width)
            x_block, b_block, residual_block = x[:, cols], b[:, cols], residual[:, cols]
            physical = self.physical_errors(x_block, b_block, residual_block)
            scaled, _ = self._backward_errors(x_block, b_block, residual_block, 0)
            sampled[cols] = self.sampled_errors(x_block, b_block)
            errors[cols] = np.maximum(np.maximum(physical, scaled), sampled[cols])
            if getattr(self.a.oracle, 'kind', None) == 'sheet_dielectric':
                equilibrated = equilibrated_backward_errors(x_block, b_block, residual_block, self.a.equilibrate())
                errors[cols] = np.maximum(errors[cols], equilibrated)
        return errors, sampled

    @factor_blas_threads
    def inverse(self, rhs, trans=0, return_residual=False, limit=SOLVE_BACKWARD_ERROR_LIMIT):
        b = np.asarray(rhs, complex); vector = b.ndim == 1
        if vector:
            b = b[:, None]
        x, residual = super().inverse(b, trans, True, limit)
        if trans == 0:
            errors = self.sampled_errors(x, b)
            if not np.all(np.isfinite(errors)) or np.max(errors) > limit:
                self.event['sampled_rejection'] = float(np.max(errors))
                if getattr(self, 'tightened', False):
                    raise HMatrixRejected('Hierarchical solve failed its exact sample-row backward error '
                                          '({:.3g} > {:.3g}).'.format(float(np.max(errors)), limit))
                self.tightened = True
                self.factor = None
                del x, residual
                self.a.rebuild(self.a.tolerance/10)
                self._refresh_inverse_budget()
                self.matrix_inf = max(float(np.max(self.a.row_norm - self.a.row_error)), 0.)
                self.event['compressed'] = self.a.evidence
                self.event['tightened_operator_tolerance'] = self.a.tolerance
                self._fresh_build()
                return self.inverse(rhs, trans, return_residual, limit)
            key = 'max_sampled_backward_error' if limit <= SOLVE_BACKWARD_ERROR_LIMIT else 'max_probe_sampled_backward_error'
            self.event[key] = max(self.event.get(key, 0.), float(np.max(errors)))
            self.event['sampled_rows'] = len(self.a.sample_rows)
        solution = x[:, 0] if vector else x
        if return_residual:
            return solution, residual[:, 0] if vector else residual
        return solution

    @factor_blas_threads
    def _condition(self):
        blocks = self.diagnostics.get('condition_balance_blocks')
        if blocks is None:
            return super()._condition()
        return self._balanced_condition(blocks)

    @timed_stage('condition_estimation')
    def _balanced_condition(self, blocks):
        # Block Sinkhorn balance from one pass over the retained blocks.
        self.diagnostics.pop('condition_balance_blocks')
        rows, columns, _ = self.a.equilibrate()
        rows, columns, norm = self.a.balanced_scaling(rows, columns, blocks)
        from scipy.sparse.linalg import LinearOperator
        from ghost_backend.linalg.onenorm import onenormest
        probe = CONDITION_PROBE_BACKWARD_ERROR_LIMIT
        inverse = LinearOperator(self.a.shape,
            matvec=lambda z: columns*self.inverse(rows*np.asarray(z).reshape(-1), limit=probe),
            rmatvec=lambda z: rows*self.inverse(columns*np.asarray(z).reshape(-1), trans=2, limit=probe),
            matmat=lambda z: columns[:, None]*self.inverse(rows[:, None]*np.asarray(z), limit=probe),
            rmatmat=lambda z: rows[:, None]*self.inverse(columns[:, None]*np.asarray(z), trans=2, limit=probe),
            dtype=complex)
        estimate = norm*float(onenormest(inverse))
        if not np.isfinite(estimate):
            raise hf.HierarchicalRejected('Nonfinite hierarchical condition estimate.')
        from ghost_backend.compressed.factor import CONDITION_PROBE_ACCEPTED_PERTURBATION
        if estimate*probe > CONDITION_PROBE_ACCEPTED_PERTURBATION and self.event.get('max_probe_backward_error', 0.) > SOLVE_BACKWARD_ERROR_LIMIT:
            probe = SOLVE_BACKWARD_ERROR_LIMIT
            estimate = norm*float(onenormest(inverse))
            if not np.isfinite(estimate):
                raise hf.HierarchicalRejected('Nonfinite hierarchical condition estimate.')
        self.diagnostics.update(condition_est=estimate, condition_label=self.label,
            condition_method='equilibrated_1norm_hmatrix_refined_inverse_block_balanced')

    @timed_stage('linear_solve')
    @factor_blas_threads
    def solve(self, rhs):
        import ghost_backend.twod.solver as rcs
        b = np.asarray(rhs, complex); vector = b.ndim == 1
        if vector:
            b = b[:, None]
        x, residual = self.inverse(b, return_residual=True)
        if getattr(self.a.oracle, 'kind', None) == 'sheet_dielectric':
            self._sheet_refine(x, b, residual)
        from ghost_backend.compressed.preconditioner_hints import remember
        remember(self)
        self.relative_residual = self.relative_errors(x, b, residual)
        self.event['rhs_batches'] += 1
        self.event['max_rhs_columns'] = max(self.event['max_rhs_columns'], b.shape[1])
        self.event['max_relative_residual'] = max(self.event['max_relative_residual'], float(np.max(self.relative_residual)))
        if self.diagnostics is not None:
            self.diagnostics.update(linear_backward_error=max(self.event['max_backward_error'],
                                                              self.event.get('max_sampled_backward_error', 0.)),
                                    linear_backward_error_limit=SOLVE_BACKWARD_ERROR_LIMIT,
                                    linear_backward_error_scope='retained operator and exact sample rows')
        rcs._record_dense_backend_event(requested='cpu', used='cpu_hmatrix', n=len(self.a), label=self.label,
            factorizations=self.event['factorizations']-self.reported, rhs_columns=b.shape[1], compressed=self.event,
            sweep_compression=self.event.get('sweep_compression'), condition_method=(self.diagnostics or {}).get('condition_method'))
        self.reported = self.event['factorizations']
        return x[:, 0] if vector else x
