"""Run the FMM through GHOST's normal 2-D entry point.

``installed`` swaps the hierarchical operator that the Compressed backend would
build for an FMM one. Mesh, right-hand sides, RHS compression, projection and
the quality gate are GHOST's own, so timings and fields compare directly with
the Dense and Compressed backends. Nothing outside this folder changes.
"""
from contextlib import contextmanager
import time
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from scipy.sparse.linalg import LinearOperator

from ghost_backend.compressed import hmatrix, runtime
from ghost_backend.execution.memory import release_free_heap
from ghost_backend.execution.metrics import timed_stage
from ghost_backend.execution.options import current_options
from ghost_backend.linalg.onenorm import onenormest

import krylov
import native
from farfield import Expansions
from fmm import FMM, Pool, Tree, near_rows, SEPARATION
from compact import Compact
from integrity import COARSE, Seal, Stamps, compare
from precondition import HODLR
from quadrature import Quadrature, Unsupported
from skeleton import Skeleton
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
        if settings['checked']:
            # The seal comes first: a comparison cannot vouch for data that has changed since.
            operator.seal.verify('before its inverse was built')
            if operator.comparison is None:
                compare([operator], operator.system.oracle, settings['seed'])
        started = time.perf_counter()
        if settings['regenerated'] is not None:
            release_free_heap()
        kind = Skeleton if settings['skeleton'] else HODLR if settings['regenerated'] is None else Compact
        self.inverse = timed_stage('factorization')(kind)(operator, settings['inverse_tolerance'], *(
            () if kind is Skeleton else (settings['inverse_dtype'],) if kind is HODLR else
            (settings['regenerated'], settings['single'])))
        release_free_heap()
        self.event = dict(unknowns=operator.n, factorizations=1, rhs_batches=0, max_rhs_columns=0,
                          max_backward_error=0., max_relative_residual=0., passes=0, products=0,
                          iterations=0, gmres_columns=0, operator_bytes=operator.bytes, storage=operator.storage(),
                          inverse_bytes=self.inverse.bytes, inverse_rank=self.inverse.rank,
                          ranks=operator.ranks(), inverse_seconds=time.perf_counter()-started,
                          near_seconds=operator.near_seconds, far_seconds=operator.far_seconds,
                          solve_seconds=0., max_sampled_backward_error=0., krylov_vectors=0,
                          comparison=operator.comparison)
        if evidence is not None:
            evidence.append(self.event)
        operator.events.append(self.event)
        self.relative_residual = np.empty(0)
        scales = operator.scales()
        self.near, self.row, self.column = scales.near, scales.row, scales.column
        self.matrix_inf, self.scaled_inf = scales.norm, scales.scaled_norm
        if settings['checked']:
            self.sample, self.exact = operator.sample, operator.exact
        else:                       # the study's first check: 48 rows, the same ones every time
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

        def compiled(x, r, ids):
            x, scaled_x, r, scaled_r = native.sizes(self.a.pool, x, r, row, column)
            return np.maximum(r/np.maximum(self.matrix_inf*x+size[ids], 1e-300),
                              scaled_r/np.maximum(self.scaled_inf*scaled_x+scaled[ids], 1e-300))

        def measure(x, r, ids):
            x, r = abs(x), abs(r)
            plain = r.max(0)/np.maximum(self.matrix_inf*x.max(0)+size[ids], 1e-300)
            return np.maximum(plain, (r/row[:, None]).max(0)/np.maximum(
                self.scaled_inf*(x*column[:, None]).max(0)+scaled[ids], 1e-300))
        return compiled if self.a.compiled else measure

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
        if self.a.seal is not None:
            self.a.seal.verify('before this solution was released')
            self.event['seal_seconds'] = self.a.seal.seconds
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
        return np.maximum(self._measure(b)(x, residual, np.arange(b.shape[1])), exact/self.a.slack), exact


class FMMOperator(FMM):
    factor_class = FMMFactor
    reserved_partner_bytes = 0
    flat_products = False

    comparison = _scales = None
    slack = 1.                  # see integrity.COARSE

    def __init__(self, oracle, coordinates, radius, settings, events, threads, near=None, tree=None, stamps=None,
                 expansions=None):
        self.settings, self.events, self.coordinates = settings, events, coordinates
        self.stamps = (stamps or Stamps()) if settings['checked'] else None
        self.compiled = settings['compiled']
        self.evidence = {}
        super().__init__(_Bound(oracle, coordinates, radius), settings['engine'], settings['fmm_tolerance'],
                         settings['leaf'], threads=threads, near=near, tree=tree, expansions=expansions)
        if self.stamps is not None:
            self.seal, self.stamps = Seal(self, self.stamps), None

    def scales(self):
        """Row and column scales, both norms, and the near blocks in the solver's ordering.

        Near coefficients alone bound both norms from below, which can only
        overstate a backward error. The equilibrated norm matters when trace and
        flux rows differ by orders of magnitude.
        """
        if self._scales is None:
            order, tree = self.order, self.tree
            near = [(order[tree.start[k]:tree.stop[k]], np.concatenate([order[s:e] for s, e in ranges]), block)
                    for k, ranges, block in self.near]
            row, column = np.empty(self.n), np.zeros(self.n)
            norm = scaled = 0.
            for i, j, block in near:
                magnitude = abs(block)
                norm = max(norm, float(magnitude.sum(1).max()))
                row[i] = magnitude.max(1)
                column[j] = np.maximum(column[j], (magnitude/row[i, None]).max(0))
            for i, j, block in near:
                scaled = max(scaled, float(((abs(block)/column[j]).sum(1)/row[i]).max()))
            self._scales = SimpleNamespace(near=near, row=row, column=column, norm=norm, scaled_norm=scaled)
        return self._scales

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
# operators in memory during the first solve. ``checked`` turns on the self-check of
# ``integrity.py``, and ``seed`` fixes the rows and columns that it draws.
FAST = dict(engine='skeleton', fmm_tolerance=1e-12, leaf=150, inverse_tolerance=1e-8,
            inverse_dtype=np.complex128, tolerance=3e-15, width=64, paired=True, compiled=False,
            regenerated=None, single=False, checked=True, seed=None, quadrature=False, skeleton=False)
LEAN = dict(FAST, engine='spectral')
PROFILES = dict(fast=FAST, lean=LEAN, compiled=dict(LEAN, compiled=True),
                compact=dict(LEAN, compiled=True, regenerated=0),
                quick=dict(LEAN, compiled=True, regenerated=0, quadrature=True),
                direct=dict(LEAN, compiled=True, regenerated=0, quadrature=True, skeleton=True, leaf=90,
                            inverse_tolerance=1e-10, paired=False),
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
        if sources and not settings['paired']:
            return None, 'The FMM study assembles polarizations separately.'
        # A pair of polarizations shares one tree, one near-field pass and one set of translations.
        started = time.perf_counter()
        sources = sources or (oracle,)
        radius, pool = hmatrix.support_radius(sources[0].mesh, xy), Pool(threads)
        points = len(np.unique(np.round(xy, 12), axis=0))
        # Coincident densities share points, so keep the leaf in points.
        tree = Tree(xy, radius, int(round(settings['leaf']*max(1., len(xy)/points))), SEPARATION,
                    settings['skeleton'])
        stamps = Stamps()
        stamp = stamps.add if settings['checked'] else lambda block: block
        rows, expansions, slack = None, None, 1.
        if settings['quadrature']:
            try:
                elements = Quadrature(oracle, tree)
                with pool.team():
                    rows = elements.near_rows(pool, stamp)
                    shared = Expansions(elements, settings['fmm_tolerance'])
                    expansions = shared, shared.leaves(pool, stamp)
                slack = 1. if elements.width == 2 else COARSE
            except Unsupported:                 # GHOST's own coefficients cover everything
                rows = None
        rows = near_rows(oracle, tree, pool, stamp=stamp) if rows is None else rows
        seconds = time.perf_counter()-started
        found = []
        for side, source in enumerate(sources):
            found.append(FMMOperator(source, xy, radius, settings, events, threads, tree=tree,
                                     near=[(a, m, v[side]) for a, m, v in rows], stamps=stamps,
                                     expansions=(*expansions, side) if expansions else None))
            found[-1].near_seconds += seconds/len(sources)
            found[-1].slack = slack
        del rows, stamps, stamp, expansions
        if settings['checked']:
            compare(found, oracle, settings['seed'])
        release_free_heap()
        return found if len(found) > 1 else found[0], None

    with patch.object(runtime, 'hierarchical', hierarchical):
        yield events
