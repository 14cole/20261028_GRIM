"""The direct inverse of an FMM operator behind GHOST's factor interface.

Every solution is refined against the operator to rounding level and checked on rows of
GHOST's own coefficients. Before it is released, the operator's seal is verified.
"""
from functools import wraps
import time

import numpy as np
from scipy.sparse.linalg import LinearOperator

from ghost_backend.execution.memory_budget import register
from ghost_backend.execution.metrics import timed_stage
from ghost_backend.fmm import libraries, passes
from ghost_backend.fmm.forecast import Allowance
from ghost_backend.fmm.integrity import compare
from ghost_backend.fmm.inverse import Skeleton
from ghost_backend.fmm.refinement import refined
from ghost_backend.linalg.onenorm import onenormest

BACKWARD_ERROR_LIMIT = 1e-12
TARGET = 3e-15              # backward error at which a solution is not refined further
FLOOR = 1e-13               # accepted where refinement makes no more progress
CONDITION_PROBE_LIMIT = 1e-9
INVERSE_LIMIT = 1e-2        # what one application may leave of a right-hand side; a sound inverse leaves 1e-6 or less
WIDTH = 64                  # angles refined together


def _with_one_team(method):
    """Look up the BLAS libraries and limit their threads once, not for every product inside."""
    @wraps(method)
    def call(self, *arguments):
        with self.a.pool.team():
            return method(self, *arguments)
    return call


class FMMFactor:
    """The part of ``compressed.factor.CompressedFactor`` that the field solve uses."""
    buffered_fields = False     # each batch is verified when it is solved

    def __init__(self, operator, diagnostics=None, label='', evidence=None, checkpoint=None):
        from ghost_backend.compressed.runtime import checkpoint as usual
        self.arguments = dict(diagnostics=diagnostics, label=label, evidence=evidence, checkpoint=checkpoint)
        self.a, self.diagnostics, self.label = operator, diagnostics, label
        self.checkpoint, self.factor = checkpoint or usual, None
        self.balance = None if diagnostics is None else diagnostics.get('condition_balance_blocks')
        register(self, 'factor')
        # The seal comes first: a comparison cannot vouch for data that has changed since.
        operator.seal.verify('before its inverse was built')
        if operator.comparison is None:
            compare([operator], operator.oracle)
        started = time.perf_counter()
        self.factor = timed_stage('factorization')(Skeleton)(operator, allowance=Allowance(operator.bytes))
        libraries.trim()
        scales = operator.scales()
        self.near, self.row, self.column = scales.near, scales.row, scales.column
        self.matrix_inf, self.scaled_inf = scales.norm, scales.scaled_norm
        self._try_inverse()
        self.event = dict(unknowns=operator.n, factorizations=1, rhs_batches=0, max_rhs_columns=0,
                          max_backward_error=0., max_sampled_backward_error=0., max_relative_residual=0.,
                          passes=0, products=0, iterations=0, gmres_columns=0, krylov_vectors=0,
                          inverse_seconds=time.perf_counter()-started, solve_seconds=0.,
                          backward_error_scope='retained operator and exact sample rows',
                          compressed=dict(operator.evidence, inverse_bytes=self.factor.bytes, inverse_rank=self.factor.rank))
        self.relative_residual, self.reported = np.empty(0), 0
        if diagnostics is not None:
            self._condition()
        if evidence is not None:
            evidence.append(self.event)

    def _try_inverse(self):
        """Every solution is corrected against the operator, but that needs an inverse which is roughly right."""
        rng = np.random.default_rng(2)
        b = (rng.standard_normal((self.a.n, 2)) @ [1, 1j])[:, None]*self.row[:, None]
        left = abs((b-self.a @ self.factor(b))/self.row[:, None]).max()/abs(b/self.row[:, None]).max()
        if not left <= INVERSE_LIMIT:
            raise np.linalg.LinAlgError('The inverse of the FMM operator leaves {:.0e} of a right-hand side.'.format(left))

    def _measure(self, b, adjoint=False):
        """Largest of the plain and equilibrated normwise backward errors, by column."""
        row, column = (self.row, self.column) if not adjoint else (self.column, self.row)
        size, scaled = np.max(abs(b), axis=0), np.max(abs(b)/row[:, None], axis=0)

        def measure(x, r, ids):
            x, scaled_x, r, scaled_r = passes.sizes(self.a.pool, x, r, row, column)
            return np.maximum(r/np.maximum(self.matrix_inf*x+size[ids], 1e-300),
                              scaled_r/np.maximum(self.scaled_inf*scaled_x+scaled[ids], 1e-300))
        return measure

    def _solve(self, b, tolerance, adjoint=False):
        x, report = refined(self.a, b, self.factor, tolerance, self._measure(b, adjoint), adjoint, FLOOR)
        if not report.converged:
            raise np.linalg.LinAlgError('The FMM solve did not reach its backward error.')
        self.event['passes'] += report.passes
        self.event['products'] += report.products
        self.event['gmres_columns'] += report.gmres_columns
        self.event['krylov_vectors'] = max(self.event['krylov_vectors'], report.vectors)
        return x, report

    @timed_stage('condition_estimation')
    @_with_one_team
    def _condition(self):
        """Equilibrated 1-norm condition, as for the other backends."""
        operator, row, column = self.a, self.row, self.column
        starts = self.balance
        if starts is not None:
            from ghost_backend.twod.formulations.combined_regions import _balance
            starts = np.asarray(starts, int)
            label = np.repeat(np.arange(len(starts)), np.diff(np.append(starts, operator.n)))
            partial = np.zeros((len(starts), operator.n))
            for i, j, block in self.near:
                weight = np.zeros((len(starts), len(i)))
                weight[label[i], np.arange(len(i))] = 1/row[i]
                partial[:, j] += weight @ abs(block)/column[j]
            row, column, _ = _balance(partial, starts, row, column)
        r, c = 1/row[:, None], 1/column[:, None]
        two = lambda z: np.asarray(z, complex).reshape(self.a.n, -1)
        wrap = lambda forward, back: LinearOperator((self.a.n, self.a.n), dtype=complex,
            matvec=lambda z: forward(two(z))[:, 0], rmatvec=lambda z: back(two(z))[:, 0],
            matmat=lambda z: forward(two(z)), rmatmat=lambda z: back(two(z)))
        norm = float(onenormest(wrap(lambda z: r*(self.a @ (c*z)), lambda z: c*self.a.adjoint(r*z))))
        solve = lambda b, adjoint: self._solve(b, CONDITION_PROBE_LIMIT, adjoint)[0]
        inverse = float(onenormest(wrap(lambda z: solve(z/r, False)/c, lambda z: solve(z/c, True)/r)))
        self.diagnostics.pop('condition_balance_blocks', None)
        self.diagnostics.update(condition_est=norm*inverse, condition_label=self.label,
            condition_method='equilibrated_1norm_fmm_refined_inverse'+('' if starts is None else '_block_balanced'))

    def solve(self, rhs):
        try:
            return self._checked(rhs)
        except np.linalg.LinAlgError as error:
            if self.a.replacement is None:
                raise
            reason = '{}: {}'.format(type(error).__name__, error)
        # Damaged data stops the sweep, also when it was the solution that showed it.
        self.a.seal.verify('before another operator took over')
        # Outside the handler, so that the error no longer holds what the solve used.
        self._hand_over(reason)
        return self.solve(rhs)

    def _hand_over(self, reason):
        """Become the factor of Compressed's own operator. Batches released before passed every check."""
        operator, arguments, event = self.a, self.arguments, self.event
        if self.balance is not None:
            arguments['diagnostics']['condition_balance_blocks'] = self.balance
        if arguments['evidence'] is not None and not event['rhs_batches']:
            arguments['evidence'][:] = [e for e in arguments['evidence'] if e is not event]
        self.__dict__ = {}
        own = _own(operator, reason, **arguments)
        self.__class__, self.__dict__ = type(own), own.__dict__
        register(self, 'factor')

    @timed_stage('linear_solve')
    @_with_one_team
    def _checked(self, rhs):
        import ghost_backend.twod.solver as rcs
        b = np.asarray(rhs, complex); vector = b.ndim == 1
        if vector:
            b = b[:, None]
        started = time.perf_counter()
        x, residual = np.empty_like(b), np.empty_like(b)
        for start in range(0, b.shape[1], WIDTH):
            self.checkpoint()
            part = slice(start, start+WIDTH)
            x[:, part], report = self._solve(b[:, part], TARGET)
            residual[:, part] = -report.residual
            self.event['iterations'] = max(self.event['iterations'], max(report.iterations))
        self.event['solve_seconds'] += time.perf_counter()-started
        errors, _ = self.reconstruction_errors(x, b, residual)
        if not errors.max() <= BACKWARD_ERROR_LIMIT:
            raise np.linalg.LinAlgError('The FMM solution failed the check on exact rows.')
        self.a.seal.verify('before this solution was released')
        self.relative_residual = np.linalg.norm(residual, axis=0)/np.maximum(np.linalg.norm(b, axis=0), 1e-300)
        self.event['rhs_batches'] += 1
        self.event['max_rhs_columns'] = max(self.event['max_rhs_columns'], b.shape[1])
        self.event['max_backward_error'] = max(self.event['max_backward_error'], float(errors.max()))
        self.event['max_relative_residual'] = max(
            self.event['max_relative_residual'], float(self.relative_residual.max()))
        if self.diagnostics is not None:
            self.diagnostics.update(linear_backward_error=self.event['max_backward_error'],
                                    linear_backward_error_limit=BACKWARD_ERROR_LIMIT,
                                    linear_backward_error_scope='retained operator and exact sample rows')
        rcs._record_dense_backend_event(requested='cpu', used='cpu_fmm', n=self.a.n, label=self.label,
            factorizations=1-self.reported, rhs_columns=b.shape[1], compressed=self.event,
            sweep_compression=self.event.get('sweep_compression'),
            condition_method=(self.diagnostics or {}).get('condition_method'))
        self.reported = 1
        return x[:, 0] if vector else x

    def reconstruction_errors(self, x, b, residual):
        """Backward error on every FMM row, and on sampled rows of GHOST's exact matrix."""
        denominator = np.maximum(self.matrix_inf*np.max(abs(x), axis=0)+np.max(abs(b), axis=0), 1e-300)
        exact = np.max(abs(self.a.exact @ x-b[self.a.sample]), axis=0)/denominator
        self.event['max_sampled_backward_error'] = max(
            self.event['max_sampled_backward_error'], float(exact.max()))
        return np.maximum(self._measure(b)(x, residual, np.arange(b.shape[1])), exact/self.a.slack), exact


def factored(operator, *arguments, **options):
    """The FMM's factor, or that of Compressed's own operator where the inverse does not work or does not fit."""
    try:
        return FMMFactor(operator, *arguments, **options)
    except (np.linalg.LinAlgError, MemoryError) as error:
        if operator.replacement is None:
            raise
        reason = '{}: {}'.format(type(error).__name__, error)
    # Outside the handler, so that the error no longer holds the unfinished inverse.
    return _own(operator, reason, *arguments, **options)


def _own(operator, reason, *arguments, **options):
    """The factor of Compressed's own operator for the same system, in place of the FMM's, which is freed."""
    from ghost_backend.compressed.factor import CompressedFactor
    replacement = operator.replacement
    operator.__dict__ = {name: getattr(operator, name) for name in ('n', 'coordinates')}    # the caller keeps the operator
    own = replacement(reason)
    return getattr(own, 'factor_class', CompressedFactor)(own, *arguments, **options)
