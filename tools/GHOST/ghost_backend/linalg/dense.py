"""Reusable CPU factorization with bounded solves and shared residual evidence."""
import math
import numpy as np
import time
from functools import wraps
from ghost_backend.execution.metrics import timed_stage
from ghost_backend.linalg.workspace import (matrix_inf_norm, first_nonfinite, checked_row_norms,
                                            equilibrated_backward_errors, equilibrated_scaling_and_norm_1)
from ghost_backend.linalg.refined_lu import requested_precision
from ghost_backend.linalg.sweep import LU_DIRECT_MIN_UNKNOWNS_DENSE_2D


# Both the scaled checks and NumPy's complex L2 norm can hold multiple
# full-size temporaries. Budget two complex arrays per block.
_RESIDUAL_CHECK_BYTES = 4 * 1024**2
# A solution is refined if its error could exceed SOLUTION_ERROR. For an equilibrated backward error e
# and condition number c, both in the 1-norm, it is at most about 2 c e. Mesh errors are far larger.
SOLUTION_ERROR = 1e-9
STRICT_TARGET, LOOSE_TARGET = 3e-15, 1e-13     # bounds of the backward error from which on it is refined


def _residual_column_blocks(rhs):
    """Keep each column's reduction order while bounding temporary workspace."""
    rows, columns = rhs.shape
    bytes_per_column = 2 * rhs.itemsize * max(rows, 1)
    width = max(2, _RESIDUAL_CHECK_BYTES // bytes_per_column)
    start = 0
    while start < columns:
        stop = min(start + width, columns)
        # A singleton tail can switch a row-major sum to a contiguous,
        # pairwise reduction. Include it in the preceding block.
        if stop == columns - 1:
            stop = columns
        yield slice(start, stop)
        start = stop


def _timed_factor_work(function):
    @wraps(function)
    def call(self,*args,**kwargs):
        started=time.perf_counter()
        try:return function(self,*args,**kwargs)
        except BaseException:
            self.event['factor_work_failed']=True
            raise
        finally:
            self._record_factor_work(time.perf_counter()-started)
    return call


class DenseFactor:
    # 'auto' RHS compression solves LU-backed batches directly from this size
    # (linalg.sweep; the QR basis does not pay for 2-D plane-wave sweeps).
    lu_direct_min_unknowns = LU_DIRECT_MIN_UNKNOWNS_DENSE_2D

    def __init__(self, matrix, diagnostics=None, label='dense system', evidence=None,
                 checkpoint=None, force_double=False, coordinates=None, owned_matrix=False,
                 coordinate_blocks=None):
        started=time.perf_counter()
        import ghost_backend.twod.solver as rcs
        self.a = np.asarray(matrix, dtype=np.complex128)
        self.diagnostics, self.label = diagnostics, label
        self.checkpoint = checkpoint or (lambda: None)
        self.checkpoint()
        row_max = None
        if self.a.ndim == 2:
            # One pass for the finite check, the infinity norm and the row
            # maxima of the equilibration (formerly three passes).
            first, self.matrix_inf, row_max = checked_row_norms(self.a)
            if first is not None:
                rcs._ensure_finite_linear_system(self.a, label=label)
        else:
            rcs._ensure_finite_linear_system(self.a, label=label)
            self.matrix_inf = matrix_inf_norm(self.a)
        self.lu = self.piv = self.mixed = self.mirror = self.condition = None
        self._lu_scaling = None
        self._residual_spool = None
        self._spooled_buffer = None
        # Certification: the equilibration's column pass, before any in-place LU
        # (threaded column blocks; bitwise rcs._equilibrated_scaling_and_norm_1).
        self._condition_scaling = (equilibrated_scaling_and_norm_1(self.a, row_max=row_max)
                                   if row_max is not None else None)
        blocks = diagnostics.pop('condition_balance_blocks', None) if diagnostics is not None else None
        if blocks is not None and self._condition_scaling is not None:
            # Union-closed combined exteriors and the core coating potential
            # (formulations.combined_regions).
            from ghost_backend.twod.formulations.combined_regions import balanced_condition_scaling
            self._condition_scaling = balanced_condition_scaling(self.a, self._condition_scaling, blocks)
            diagnostics['condition_scaling'] = 'row_column_max_then_block_sinkhorn'
        self._owned_matrix = owned_matrix
        self.hierarchical = None
        self.fallback_reason = ''
        requested, threshold = rcs._requested_dense_backend()
        if requested != 'cpu' and diagnostics is not None:
            self.fallback_reason = 'CPU LU required for certified condition estimation'
        self.relative_residual = np.empty(0)
        self.event = dict(unknowns=len(self.a), factorizations=0, rhs_batches=0,
                          max_rhs_columns=0, max_backward_error=0., max_relative_residual=0.)
        self.reported_factorizations = 0
        self.reported_hierarchical_builds = 0
        if evidence is not None:
            evidence.append(self.event)
        from ghost_backend.linalg.hierarchical import (
            automatic_twod_hierarchical,
            factor_mode,
            HierarchicalFactor,
            HierarchicalRejected,
        )
        self.factor_mode = factor_mode()
        if self.factor_mode == 'compressed':
            raise ValueError('This factorization requires a geometry-built compressed operator.')
        if self.factor_mode != 'dense' and requested_precision() == 'mixed':
            raise ValueError('Hierarchical CPU factorization requires double precision.')
        # Dense 2D uses LU; explicit hierarchical and launch/legacy overrides
        # retain the exact-matrix gate and LU fallback where applicable.
        automatic = (self.factor_mode in ('dense', 'auto') and requested_precision() == 'double'
                     and self.a.ndim == 2 and automatic_twod_hierarchical(len(self.a)))
        if self.factor_mode == 'hierarchical' or automatic:
            try:
                self.hierarchical = timed_stage('factorization')(HierarchicalFactor)(
                    self.a, coordinates, self.checkpoint, self.matrix_inf)
                self._sync_hierarchical_builds()
                self.event['hierarchical'] = self.hierarchical.evidence
            except (HierarchicalRejected, np.linalg.LinAlgError, ValueError, RuntimeWarning) as exc:
                if self.factor_mode == 'hierarchical':
                    raise RuntimeError('Hierarchical factorization rejected this system: {}'.format(exc)) from exc
                self.fallback_reason = 'Hierarchical factorization fell back to dense LU: {}'.format(exc)
        if self.hierarchical is None and requested_precision() == 'mixed' and not force_double and rcs._SCIPY_LINALG is not None:
            try:
                self.mixed = rcs.RefinedLU(self.a)
                self.event['factorizations'] += 1
            except (np.linalg.LinAlgError, ValueError, FloatingPointError, RuntimeWarning) as exc:
                self.fallback_reason = 'Mixed precision fell back to double LU: {}'.format(exc)
        if self.mixed is None and self.hierarchical is None:
            self._factor_double(coordinates, coordinate_blocks)
        if diagnostics is not None:
            try:
                self._condition()
            except BaseException:
                self.close()
                raise
        self._record_factor_work(time.perf_counter()-started)

    def _record_factor_work(self,seconds):
        self.event['factor_work_seconds']=self.event.get('factor_work_seconds',0.)+seconds
        self.event['factor_variant'] = ('hodlr' if self.hierarchical is not None else
                                        'mixed_lu' if self.mixed is not None else
                                        'mirror_lu' if self.mirror is not None else 'lu')
        self.event['factor_rebuilds'] = max(0, self.event['factorizations'] - 1 - int('mirror' in self.event))
        self.event['factor_fallback']=bool(self.fallback_reason)

    def _sync_hierarchical_builds(self):
        if self.hierarchical is not None:
            builds = self.hierarchical.evidence.get('builds', 1)
            self.event['factorizations'] += builds-self.reported_hierarchical_builds
            self.reported_hierarchical_builds = builds

    def _scale_lu_buffer(self, buffer):
        # Scale only the owned factor buffer, after preserving the physical
        # coefficients for residuals. No additional full matrix is allocated.
        self._lu_scaling = self._condition_scaling
        if self._lu_scaling is not None:
            rows, columns, _ = self._lu_scaling
            width = max(1, 1024**2//max(1, 16*len(buffer)))
            for start in range(0, len(buffer), width):
                self.checkpoint()
                buffer[:, start:start+width] /= rows[:, None]
                buffer[:, start:start+width] /= columns[None, start:start+width]
            self.event['lu_scaling'] = 'condition_row_column_equilibration'
        return buffer

    def _solve_lu(self, b, trans=0):
        import ghost_backend.twod.solver as rcs
        if self._lu_scaling is None:
            return rcs._SCIPY_LINALG.lu_solve((self.lu, self.piv), b, trans=trans, check_finite=False)
        rows, columns, _ = self._lu_scaling
        left, right = (rows, columns) if trans == 0 else (columns, rows)
        shape = (slice(None), None) if np.ndim(b) == 2 else slice(None)
        rhs = np.asarray(b)/left[shape]
        x = rcs._SCIPY_LINALG.lu_solve((self.lu, self.piv), rhs, trans=trans, overwrite_b=True, check_finite=False)
        x /= right[shape]
        return x

    def _try_mirror(self, coordinates, blocks):
        from ghost_backend.execution.options import environment_value
        from ghost_backend.linalg.mirror import MIN_UNKNOWNS, MirrorLU, reflection
        n = len(self.a)
        if (n < MIN_UNKNOWNS or self.a.shape != (n, n) or not self.a.flags.f_contiguous
                or np.shape(coordinates) != (n, 2)
                or environment_value('GHOST_2D_MIRROR_LU', '1').strip() == '0'):
            return False
        try:
            match = reflection(np.asarray(coordinates, float), blocks or ((0, n),))
            if match is None:
                return False
            self.mirror = MirrorLU(self.a, self._condition_scaling, *match, self.checkpoint)
        except (np.linalg.LinAlgError, FloatingPointError, MemoryError) as exc:
            self.fallback_reason = 'Reflection split declined: {}'.format(exc)
            return False
        self.event.update(mirror=self.mirror.evidence, factorizations=2)
        return True

    def _factor_double(self, coordinates=None, coordinate_blocks=None):
        import ghost_backend.twod.solver as rcs
        self._sync_hierarchical_builds()
        if self.mirror is not None:
            self.event['mirror']['fallback'] = self.fallback_reason
            self.mirror = None
        self.mixed = None
        self.hierarchical = None
        if rcs._SCIPY_LINALG is not None:
            from ghost_backend.linalg.residual_spool import ResidualSpool, selected, copy_for_lu
            use_spool = (self._residual_spool is None and requested_precision() == 'double'
                         and selected(self.a, self._owned_matrix, self.factor_mode))
            if (not use_spool and self._owned_matrix and coordinates is not None
                    and requested_precision() == 'double' and not self.event['factorizations']
                    and self._try_mirror(coordinates, coordinate_blocks)):
                return
            lu_buffer = None
            if use_spool:
                from ghost_backend.execution.options import temporary_directory, option
                scaling = self._condition_scaling
                if scaling is None and self.diagnostics is not None:
                    scaling = equilibrated_scaling_and_norm_1(self.a)
                from ghost_backend.execution.dense_memory import admit_spool
                admit_spool(self.a)
                try:
                    spool = ResidualSpool(self.a, temporary_directory(), self.checkpoint)
                except OSError as scratch_error:
                    if (option('dense_residual_storage','auto') == 'disk'
                            or not getattr(scratch_error, 'dense_residual_file_error', False)):
                        raise
                    try:
                        lu_buffer = copy_for_lu(self.a)
                    except MemoryError as ram_error:
                        # Automatic can still try another admitted backend.
                        raise MemoryError('{} In-memory LU fallback also failed: {}'.format(
                            scratch_error, ram_error)) from scratch_error
                else:
                    original = self.a
                    try:
                        self.lu, self.piv = timed_stage('factorization')(rcs._SCIPY_LINALG.lu_factor)(
                            self._scale_lu_buffer(original), overwrite_a=True, check_finite=False)
                    except BaseException:
                        spool.close()
                        raise
                    self.a = self._residual_spool = spool
                    self._spooled_buffer = original
                    self._condition_scaling = scaling
                    self.event.update(residual_storage='disk', residual_rows='all',
                        original_matrix_disk_bytes=original.nbytes,
                        original_matrix_buffer_bytes=spool.buffer_bytes)
                    self.event['factorizations'] += 1
                    return
            if lu_buffer is None:
                lu_buffer = copy_for_lu(self.a)
            self.lu, self.piv = timed_stage('factorization')(rcs._SCIPY_LINALG.lu_factor)(
                self._scale_lu_buffer(lu_buffer), overwrite_a=True, check_finite=False)
            self.event['factorizations'] += 1

    def _condition(self):
        import ghost_backend.twod.solver as rcs
        failed = False
        if self.hierarchical is not None:
            try:
                # Probes only locate ||A^-1|| for the 1e6 gate: a backward error
                # eps moves the estimate by about kappa*eps relative, so 1e-9
                # (usually the unrefined factor, one exact product per probe
                # instead of two) changes any estimate the gate can pass by at
                # most ~1e-3; larger estimates repeat with fully refined solves.
                from ghost_backend.compressed.factor import (CONDITION_PROBE_BACKWARD_ERROR_LIMIT as probe,
                                                             CONDITION_PROBE_ACCEPTED_PERTURBATION as accepted)
                relaxed = lambda b, trans=0: self.hierarchical.solve(b, trans=trans, tolerance=probe)
                estimate = rcs._equilibrated_condition_from_lu(self.a, None, None, relaxed,
                                                               scaling=self._condition_scaling)
                if not math.isfinite(estimate) or estimate*probe > accepted:
                    probe = None
                    estimate = rcs._equilibrated_condition_from_lu(self.a, None, None, self.hierarchical.solve,
                                                                   scaling=self._condition_scaling)
                self.diagnostics['condition_probe_backward_error_limit'] = probe
                method = 'equilibrated_1norm_hierarchical_refined_inverse'
            except (RuntimeError, np.linalg.LinAlgError, FloatingPointError, RuntimeWarning) as exc:
                if self.factor_mode == 'hierarchical':
                    raise
                self.fallback_reason = 'Hierarchical condition check fell back to dense LU: {}'.format(exc)
                failed = True
        elif self.mixed is not None:
            try:
                estimate = rcs._equilibrated_condition_from_lu(
                    self.a, self.mixed.lu, self.mixed.piv, self.mixed.solve,
                    scaling=self._condition_scaling)
                method = 'equilibrated_1norm_refined_inverse'
            except (np.linalg.LinAlgError, ValueError, FloatingPointError, RuntimeWarning) as exc:
                self.fallback_reason = 'Mixed precision fell back to double LU: {}'.format(exc)
                failed = True
        elif self.mirror is not None:
            try:
                estimate = rcs._equilibrated_condition_from_lu(self.a, None, None,
                    lambda b, trans=0: self.mirror.probe(self.a, b, trans), scaling=self._condition_scaling)
                method = 'equilibrated_1norm_checked_mirror_lu'
                if not math.isfinite(estimate):
                    raise np.linalg.LinAlgError('Nonfinite condition estimate')
            except (np.linalg.LinAlgError, FloatingPointError) as exc:
                self.fallback_reason = 'Reflection condition check fell back to full LU: {}'.format(exc)
                failed = True
        elif self.lu is not None:
            estimate = rcs._equilibrated_condition_from_lu(self.a, self.lu, self.piv,
                self._solve_lu, scaling=self._condition_scaling)
            method = 'equilibrated_1norm_scaled_lu_onenormest'
        else:

            row = np.maximum(np.max(np.abs(self.a), axis=1), 1e-300)
            eq = self.a / row[:, None]
            col = np.maximum(np.max(np.abs(eq), axis=0), 1e-300)
            estimate = float(np.linalg.cond(eq / col[None, :], p=1))
            method = 'equilibrated_1norm_numpy_fallback'
        if failed:


            self._factor_double()
            return self._condition()
        self._sync_hierarchical_builds()
        if self.diagnostics.get('condition_scaling') == 'row_column_max_then_block_sinkhorn':
            method += '_block_balanced'
        self.condition = estimate
        self.diagnostics.update(condition_est=estimate, condition_method=method,
                                condition_label=self.label)

    def close(self):
        if self._residual_spool is not None:
            self._residual_spool.close()

    def restore_original(self):
        if self._residual_spool is not None:
            self._residual_spool.restore_into(self._spooled_buffer)

    def _apply_inverse(self, b, return_residual=False):
        import ghost_backend.twod.solver as rcs
        if self.hierarchical is not None:
            try:
                result = timed_stage('rhs_solve')(self.hierarchical.solve)(b, return_residual=return_residual)
                self._sync_hierarchical_builds()
                return result
            except (RuntimeError, np.linalg.LinAlgError, FloatingPointError, RuntimeWarning) as exc:
                if self.factor_mode == 'hierarchical':
                    raise
                self.fallback_reason = 'Hierarchical residual check fell back to dense LU: {}'.format(exc)


            self._factor_double()
            if self.diagnostics is not None:
                self._condition()
        if self.mixed is not None:
            try:
                return self.mixed.solve(b, return_residual=return_residual)
            except (np.linalg.LinAlgError, ValueError, FloatingPointError, RuntimeWarning) as exc:
                self.fallback_reason = 'Mixed precision fell back to double LU: {}'.format(exc)
            self._factor_double()
            if self.diagnostics is not None:
                self._condition()
        if self.mirror is not None:
            x = timed_stage('rhs_solve')(self.mirror.solve)(b)
        elif self.lu is None:
            self.event['factorizations'] += 1
            x = np.linalg.solve(self.a, b)
        else:
            x = timed_stage('rhs_solve')(self._solve_lu)(b)
        return (x, None) if return_residual else x

    def backward_errors_by_column(self, x, b, r):
        """Both dense release metrics, using an existing physical residual."""
        physical = np.empty(b.shape[1])
        scaled = np.empty_like(physical)
        scaling = self._condition_scaling
        for block in _residual_column_blocks(b):
            candidate, rhs_block, residual = x[:, block], b[:, block], r[:, block]
            ri = np.max(np.abs(residual), axis=0)
            den = self.matrix_inf * np.max(np.abs(candidate), axis=0) + np.max(np.abs(rhs_block), axis=0)
            errors = np.divide(ri, den, out=np.zeros_like(ri), where=den > 0)
            errors[(den <= 0) & (ri > 0)] = np.inf
            # A nonfinite candidate makes ri and den NaN: neither comparison
            # above holds, and the column would be reported as exact.  A zero
            # RHS with a zero solution (ri = den = 0) stays a valid 0.
            errors[~(np.isfinite(ri) & np.isfinite(den))] = np.inf
            physical[block] = errors
            values = errors
            if scaling is not None:
                values = equilibrated_backward_errors(candidate, rhs_block, residual, scaling)
            scaled[block] = values
        return physical, scaled

    @_timed_factor_work
    @timed_stage('linear_solve')
    def solve(self, rhs):
        self.checkpoint()
        b = np.asarray(rhs, dtype=np.complex128)
        vector = b.ndim == 1
        if vector:
            b = b[:, None]
        if b.ndim != 2 or b.shape[0] != len(self.a) or not b.shape[1]:
            raise ValueError('RHS must have one or more columns and match the system.')
        if first_nonfinite(b) is not None:
            raise ValueError('Nonfinite RHS')
        if self.mirror is not None:
            try:
                return self._solve_columns(b, vector)
            except (np.linalg.LinAlgError, FloatingPointError) as exc:
                self.fallback_reason = 'Reflection solve fell back to full LU: {}'.format(exc)
            # Leave the exception scope so no traceback pins the half factors.
            self._factor_double()
            if self.diagnostics is not None:
                self._condition()
        return self._solve_columns(b, vector)

    def _refinement_target(self):
        """Equilibrated backward error up to which a solution is not refined.

        Only the plain LU uses the condition number. The halves of a mirror split, the mixed and the
        hierarchical factor are approximate inverses with targets of their own.
        """
        if self.lu is None or self.condition is None or not self.condition > 0:
            return STRICT_TARGET
        return min(LOOSE_TARGET, max(STRICT_TARGET, SOLUTION_ERROR/(2*self.condition)))

    def _solve_columns(self, b, vector):
        import ghost_backend.twod.solver as rcs
        x, inner_residual = self._apply_inverse(b, return_residual=True)
        target = self._refinement_target()      # after the solve, which can fall back to another factor
        if inner_residual is not None:
            np.negative(inner_residual, out=inner_residual)
            self.event['residual_products_reused'] = self.event.get('residual_products_reused', 0) + 1

        def relative_errors(residual):
            values = np.empty(b.shape[1], dtype=float)
            for block in _residual_column_blocks(b):
                norm = np.linalg.norm(b[:, block], axis=0)
                values[block] = np.linalg.norm(residual[:, block], axis=0) / np.where(norm <= rcs.EPS, 1., norm)
            return values

        def metrics(candidate, residual=None):
            if residual is None:
                residual = self.a @ candidate - b
            physical, scaled = self.backward_errors_by_column(candidate, b, residual)
            error, scaled_error = float(np.max(physical)), float(np.max(scaled))
            score = max(error / rcs.DENSE_LINEAR_BACKWARD_ERROR_MAX, scaled_error / target)
            relative = None
            if self.mirror is not None:
                # A weakly excited interface may have a large relative residual
                # even with small backward errors. Correct it in the full space.
                relative = relative_errors(residual)
                score = max(score, float(np.max(relative)) / 8.e-14)
            return residual, error, scaled_error, relative, score

        residual, error, scaled_error, relative, score = metrics(x, inner_residual)
        inner_residual = None
        steps = 0
        for attempt in range(5):
            if score <= 1.:
                break
            candidate = x + self._apply_inverse(-residual)
            updated = metrics(candidate)
            if updated[-1] >= score:
                break
            x = candidate
            residual, error, scaled_error, relative, score = updated
            steps += 1
        if self.mirror is not None and not (error <= rcs.DENSE_LINEAR_BACKWARD_ERROR_MAX
                and scaled_error <= STRICT_TARGET and np.all(relative <= 1.e-12)):
            raise np.linalg.LinAlgError('Refinement did not reach the full-matrix target.')
        if first_nonfinite(x) is not None:
            raise RuntimeError('{} returned a nonfinite solution: the matrix is singular to working '
                               'precision or contains nonfinite coefficients.'.format(self.label))
        if not np.isfinite(error) or error > rcs.DENSE_LINEAR_BACKWARD_ERROR_MAX:
            raise RuntimeError('{} normwise backward error {} exceeds the release limit {}.'.format(
                self.label, error, rcs.DENSE_LINEAR_BACKWARD_ERROR_MAX))
        if not np.isfinite(scaled_error) or scaled_error > rcs.DENSE_LINEAR_BACKWARD_ERROR_MAX:
            raise RuntimeError('{} equilibrated backward error {} exceeds the release limit {}.'.format(
                self.label, scaled_error, rcs.DENSE_LINEAR_BACKWARD_ERROR_MAX))
        self.event['max_equilibrated_backward_error'] = max(self.event.get('max_equilibrated_backward_error', 0.), scaled_error)
        if relative is None:
            relative = relative_errors(residual)
        self.relative_residual = relative
        self.event['rhs_batches'] += 1
        self.event['max_rhs_columns'] = max(self.event['max_rhs_columns'], b.shape[1])
        self.event['max_backward_error'] = max(self.event['max_backward_error'], error)
        self.event['max_relative_residual'] = max(self.event['max_relative_residual'], float(np.max(self.relative_residual)))
        if self.diagnostics is not None:
            self.diagnostics.update(linear_backward_error=self.event['max_backward_error'],
                                    linear_backward_error_limit=rcs.DENSE_LINEAR_BACKWARD_ERROR_MAX,
                                    linear_equilibrated_backward_error=self.event['max_equilibrated_backward_error'],
                                    linear_refinement_steps=max(self.diagnostics.get('linear_refinement_steps', 0), steps))
            if self.mixed is not None:
                self.diagnostics['mixed_precision_corrections'] = self.mixed.max_corrections
        requested, _ = rcs._requested_dense_backend()
        rcs._record_dense_backend_event(requested=requested, used='cpu_hierarchical' if self.hierarchical is not None else 'cpu_mixed_lu' if self.mixed is not None else 'cpu',
            n=len(self.a), label=self.label, fallback_reason=self.fallback_reason, gpu_device='',
            refinement_steps=steps, factorizations=self.event['factorizations'] - self.reported_factorizations,
            rhs_columns=b.shape[1], hierarchical=self.event.get('hierarchical'), mirror=self.event.get('mirror'),
            sweep_compression=self.event.get('sweep_compression'),
            condition_method=(self.diagnostics or {}).get('condition_method'))
        self.reported_factorizations = self.event['factorizations']
        return x[:, 0] if vector else x
