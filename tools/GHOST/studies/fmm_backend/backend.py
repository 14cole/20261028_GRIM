"""Run the FMM through GHOST's normal 2-D entry point.

``installed`` swaps the hierarchical operator that the Compressed backend would
build for an FMM one. Mesh, right-hand sides, RHS compression, projection and
the quality gate are GHOST's own, so timings and fields compare directly with
the Dense and Compressed backends. Nothing outside this folder changes.
"""
from contextlib import contextmanager
import time
from unittest.mock import patch

import numpy as np
from scipy.sparse.linalg import LinearOperator

from ghost_backend.compressed import hmatrix, runtime
from ghost_backend.execution.memory import release_free_heap
from ghost_backend.execution.metrics import timed_stage
from ghost_backend.execution.options import current_options
from ghost_backend.linalg.onenorm import onenormest

import krylov
from fmm import FMM, Pool, Tree, near_rows, SEPARATION
from compact import Compact
from precondition import HODLR
from systems import media_of

BACKWARD_ERROR_LIMIT = 1e-12
CONDITION_PROBE_LIMIT = 1e-9
REFINEMENT_FLOOR = 1e-13
SAMPLE_ROWS = 48


class FMMFactor:
    """The part of GHOST's factor interface that the field solve uses."""
    buffered_fields = False

    def __init__(self, operator, diagnostics=None, label='', evidence=None, checkpoint=None):
        self.a, self.diagnostics, self.label = operator, diagnostics, label
        self.checkpoint = checkpoint or runtime.checkpoint
        settings = operator.settings
        started = time.perf_counter()
        if settings['regenerated'] is not None:
            release_free_heap()
        kind = HODLR if settings['regenerated'] is None else Compact
        self.inverse = timed_stage('factorization')(kind)(operator, settings['inverse_tolerance'], *(
            (settings['inverse_dtype'],) if kind is HODLR else (settings['regenerated'], settings['single'])))
        release_free_heap()
        self.event = dict(unknowns=operator.n, factorizations=1, rhs_batches=0, max_rhs_columns=0,
                          max_backward_error=0., max_relative_residual=0., passes=0, products=0,
                          iterations=0, gmres_columns=0, operator_bytes=operator.bytes, storage=operator.storage(),
                          inverse_bytes=self.inverse.bytes, inverse_rank=self.inverse.rank,
                          ranks=operator.ranks(), inverse_seconds=time.perf_counter()-started,
                          near_seconds=operator.near_seconds, far_seconds=operator.far_seconds,
                          solve_seconds=0., max_sampled_backward_error=0., krylov_vectors=0)
        if evidence is not None:
            evidence.append(self.event)
        operator.events.append(self.event)
        self.relative_residual = np.empty(0)
        # Near coefficients alone bound both norms from below, which can only
        # overstate a backward error. The equilibrated norm matters when trace
        # and flux rows differ by orders of magnitude.
        order, tree = operator.order, operator.tree
        self.near = [(order[tree.start[k]:tree.stop[k]], np.concatenate([order[s:e] for s, e in ranges]), block)
                     for k, ranges, block in operator.near]
        self.row, self.column = np.empty(operator.n), np.zeros(operator.n)
        self.matrix_inf = self.scaled_inf = 0.
        for i, j, block in self.near:
            magnitude = abs(block)
            self.matrix_inf = max(self.matrix_inf, float(magnitude.sum(1).max()))
            self.row[i] = magnitude.max(1)
            self.column[j] = np.maximum(self.column[j], (magnitude/self.row[i, None]).max(0))
        for i, j, block in self.near:
            self.scaled_inf = max(self.scaled_inf, float(
                ((abs(block)/self.column[j]).sum(1)/self.row[i]).max()))
        rng = np.random.default_rng(7)
        self.sample = np.sort(rng.choice(operator.n, min(SAMPLE_ROWS, operator.n), replace=False))
        self.exact = np.concatenate([operator.system.oracle.get(self.sample, np.arange(
            start, min(operator.n, start+8192))) for start in range(0, operator.n, 8192)], axis=1)
        if diagnostics is not None:
            self._condition()

    def _measure(self, b, adjoint=False):
        """Largest of the plain and equilibrated normwise backward errors, by column."""
        row, column = (self.row, self.column) if not adjoint else (self.column, self.row)
        size, scaled = np.max(abs(b), axis=0), np.max(abs(b)/row[:, None], axis=0)

        def measure(x, r, ids):
            x, r = abs(x), abs(r)
            plain = r.max(0)/np.maximum(self.matrix_inf*x.max(0)+size[ids], 1e-300)
            return np.maximum(plain, (r/row[:, None]).max(0)/np.maximum(
                self.scaled_inf*(x*column[:, None]).max(0)+scaled[ids], 1e-300))
        return measure

    def _solve(self, b, tolerance, adjoint=False):
        x, report = krylov.refined(self.a, b, self.inverse, tolerance, measure=self._measure(b, adjoint),
                                   adjoint=adjoint, steps=12, floor=REFINEMENT_FLOOR)
        if not report.converged:
            raise np.linalg.LinAlgError('The FMM solve did not reach its backward error.')
        self.event['passes'] += report.passes
        self.event['products'] += report.products
        self.event['gmres_columns'] += report.gmres_columns
        self.event['krylov_vectors'] = max(self.event['krylov_vectors'], report.vectors)
        return x, report

    @timed_stage('condition_estimation')
    def _condition(self):
        """Equilibrated 1-norm condition, as for the other backends."""
        operator, row, column = self.a, self.row, self.column
        starts = self.diagnostics.pop('condition_balance_blocks', None)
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
        self.diagnostics.update(condition_est=norm*inverse, condition_label=self.label,
            condition_method='equilibrated_1norm_fmm_refined_inverse'+('' if starts is None else '_block_balanced'))

    @timed_stage('linear_solve')
    def solve(self, rhs):
        import ghost_backend.twod.solver as rcs
        b = np.asarray(rhs, complex)
        started = time.perf_counter()
        width = self.a.settings['width'] or b.shape[1]
        x, residual = np.empty_like(b), np.empty_like(b)
        for start in range(0, b.shape[1], width):
            self.checkpoint()
            part = slice(start, start+width)
            x[:, part], report = self._solve(b[:, part], self.a.settings['tolerance'])
            residual[:, part] = -report.residual
            self.event['iterations'] = max(self.event['iterations'], max(report.iterations))
        self.event['solve_seconds'] += time.perf_counter()-started
        errors, _ = self.reconstruction_errors(x, b, residual)
        if not errors.max() <= BACKWARD_ERROR_LIMIT:
            raise np.linalg.LinAlgError('The FMM solution failed the exact-row check.')
        self.relative_residual = np.linalg.norm(residual, axis=0)/np.maximum(np.linalg.norm(b, axis=0), 1e-300)
        self.event['rhs_batches'] += 1
        self.event['max_rhs_columns'] = max(self.event['max_rhs_columns'], b.shape[1])
        self.event['max_backward_error'] = max(self.event['max_backward_error'], float(errors.max()))
        self.event['max_relative_residual'] = max(
            self.event['max_relative_residual'], float(self.relative_residual.max()))
        if self.diagnostics is not None:
            self.diagnostics.update(linear_backward_error=self.event['max_backward_error'],
                                    linear_backward_error_limit=BACKWARD_ERROR_LIMIT)
        rcs._record_dense_backend_event(requested='cpu', used='cpu_fmm', n=self.a.n, label=self.label,
            factorizations=self.event.pop('factorizations', 0), rhs_columns=b.shape[1],
            sweep_compression=self.event.get('sweep_compression'),
            condition_method=(self.diagnostics or {}).get('condition_method'))
        self.event['factorizations'] = 0
        return x

    def reconstruction_errors(self, x, b, residual):
        """Backward error on every FMM row, and on sampled rows of GHOST's exact matrix."""
        denominator = np.maximum(self.matrix_inf*np.max(abs(x), axis=0)+np.max(abs(b), axis=0), 1e-300)
        exact = np.max(abs(self.exact @ x-b[self.sample]), axis=0)/denominator
        self.event['max_sampled_backward_error'] = max(
            self.event['max_sampled_backward_error'], float(exact.max()))
        return np.maximum(self._measure(b)(x, residual, np.arange(b.shape[1])), exact), exact


class FMMOperator(FMM):
    factor_class = FMMFactor
    reserved_partner_bytes = 0
    flat_products = False

    def __init__(self, oracle, coordinates, radius, settings, events, threads, near=None, tree=None):
        self.settings, self.events, self.coordinates = settings, events, coordinates
        self.compiled = settings['compiled']
        self.evidence = {}
        super().__init__(_Bound(oracle, coordinates, radius), settings['engine'], settings['fmm_tolerance'],
                         settings['leaf'], threads=threads, near=near, tree=tree)

    def load(self):
        return self

    @property
    def shape(self):
        return self.n, self.n


class _Bound:
    """The four fields of a captured System that the operator needs."""
    def __init__(self, oracle, coordinates, radius):
        self.oracle, self.coordinates, self.radius = oracle, coordinates, radius
        self.n, self.media = oracle.n, media_of(oracle)


# ``fast`` stores every translation, ``lean`` regenerates them for each product,
# and ``compiled`` is ``lean`` with its traversals run by ``native.c``. ``compact``
# builds the inverse with ``compact.py`` (used when ``regenerated`` is a number), and
# ``smallest`` also lets the FMM regenerate its largest level.
# ``paired`` evaluates the TE and TM near fields in one pass, which holds both
# operators in memory during the first solve.
FAST = dict(engine='skeleton', fmm_tolerance=1e-12, leaf=150, inverse_tolerance=1e-8,
            inverse_dtype=np.complex128, tolerance=3e-15, width=64, paired=True, compiled=False,
            regenerated=None, single=False)
LEAN = dict(FAST, engine='spectral')
PROFILES = dict(fast=FAST, lean=LEAN, compiled=dict(LEAN, compiled=True),
                compact=dict(LEAN, compiled=True, regenerated=0),
                smallest=dict(LEAN, compiled=True, regenerated=1))


@contextmanager
def installed(profile='fast', **changes):
    """GHOST's Compressed backend with FMM operators; yields the solve records."""
    unknown = set(changes)-set(FAST)
    if unknown:
        raise ValueError('Unknown FMM settings: '+', '.join(sorted(unknown)))
    settings, events = {**PROFILES[profile], **changes}, []

    @timed_stage('fmm_assembly')
    def hierarchical(oracle, xy):
        threads = int((current_options() or {}).get('assembly_threads') or 1)
        sources = getattr(oracle, 'oracles', None)
        mesh = sources[0].mesh if sources else oracle.mesh
        radius = hmatrix.support_radius(mesh, xy)
        if not sources:
            operator = FMMOperator(oracle, xy, radius, settings, events, threads)
            release_free_heap()
            return operator, None
        if not settings['paired']:
            return None, 'The FMM study assembles polarizations separately.'
        # Both polarizations share one exact near-field pass and one tree.
        started = time.perf_counter()
        points = len(np.unique(np.round(xy, 12), axis=0))
        tree = Tree(xy, radius, int(round(settings['leaf']*max(1., len(xy)/points))), SEPARATION)
        rows = near_rows(oracle, tree, Pool(threads))
        shared = time.perf_counter()-started
        pair = []
        for side, source in enumerate(sources):
            pair.append(FMMOperator(source, xy, radius, settings, events, threads, tree=tree,
                                    near=[(a, m, v[side]) for a, m, v in rows]))
            pair[-1].near_seconds += shared/2
        del rows
        release_free_heap()
        return pair, None

    with patch.object(runtime, 'hierarchical', hierarchical):
        yield events
