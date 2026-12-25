"""Run the FMM through GHOST's normal 2-D entry point.

``installed`` swaps the hierarchical operator that the Compressed backend would
build for an FMM one. Mesh, right-hand sides, RHS compression, projection and
the quality gate are GHOST's own, so timings and fields compare directly with
the Dense and Compressed backends. Nothing outside this folder changes.
"""
from contextlib import contextmanager
from functools import partial, wraps
import time
from types import SimpleNamespace
import warnings
from unittest.mock import patch

import numpy as np
from scipy.sparse.linalg import LinearOperator

from ghost_backend.compressed import hmatrix, memory, runtime
from ghost_backend.compressed.factor import CompressedFactor
from ghost_backend.execution import selection
from ghost_backend.execution.memory import release_free_heap
from ghost_backend.execution.metrics import timed_stage
from ghost_backend.execution.options import integrity_tile_retry
from ghost_backend.linalg.onenorm import onenormest
from ghost_backend.twod.operators import get_assembly_threads

import krylov
import limits
import native
import quadrature
import skeleton
from farfield import Expansions
from fmm import FMM, Pool, near_rows
from compact import Compact
from integrity import COARSE, Seal, Stamps, compare, recheck
from precondition import HODLR
from quadrature import Quadrature, Unsupported
from skeleton import Skeleton
from systems import exact, media_of

BACKWARD_ERROR_LIMIT = 1e-12
CONDITION_PROBE_LIMIT = 1e-9
REFINEMENT_FLOOR = 1e-13
SAMPLE_ROWS = 48
INVERSE_LIMIT = 1e-2        # what one application may leave of a right-hand side; a sound inverse leaves 1e-6 or less


def _with_one_team(method):
    """Look up the BLAS libraries and limit their threads once, not for every product inside."""
    @wraps(method)
    def call(self, *arguments):
        with self.a.pool.team():
            return method(self, *arguments)
    return call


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
            native.trim()
        kind = Skeleton if settings['skeleton'] else HODLR if settings['regenerated'] is None else Compact
        self.inverse = timed_stage('factorization')(kind)(operator, settings['inverse_tolerance'], *(
            (limits.Allowance(operator.bytes),) if kind is Skeleton else (settings['inverse_dtype'],) if kind is HODLR else
            (settings['regenerated'], settings['single'])))
        native.trim()
        scales = operator.scales()
        self.near, self.row, self.column = scales.near, scales.row, scales.column
        self.matrix_inf, self.scaled_inf = scales.norm, scales.scaled_norm
        self._try_inverse()
        self.event = dict(unknowns=operator.n, factorizations=1, rhs_batches=0, max_rhs_columns=0,
                          max_backward_error=0., max_relative_residual=0., passes=0, products=0,
                          iterations=0, gmres_columns=0, operator_bytes=operator.bytes, storage=operator.storage(),
                          inverse_bytes=self.inverse.bytes, inverse_rank=self.inverse.rank,
                          ranks=operator.ranks(), inverse_seconds=time.perf_counter()-started,
                          near_seconds=operator.near_seconds, far_seconds=operator.far_seconds,
                          solve_seconds=0., max_sampled_backward_error=0., krylov_vectors=0,
                          comparison=operator.comparison, near_error=operator.near_error,
                          near_check_seconds=operator.near_check_seconds)
        self.relative_residual = np.empty(0)
        if settings['checked']:
            self.sample, self.exact = operator.sample, operator.exact
        else:                       # the study's first check: 48 rows, the same ones every time
            rng = np.random.default_rng(7)
            self.sample = np.sort(rng.choice(operator.n, min(SAMPLE_ROWS, operator.n), replace=False))
            self.exact = np.concatenate([exact(operator.system.oracle, self.sample, np.arange(
                start, min(operator.n, start+8192)))[0] for start in range(0, operator.n, 8192)], axis=1)
        if diagnostics is not None:
            self._condition()
        if evidence is not None:
            evidence.append(self.event)
        operator.events.append(self.event)

    def _try_inverse(self):
        """Every solution is corrected against the operator, but that needs an inverse which is roughly right."""
        rng = np.random.default_rng(2)
        b = (rng.standard_normal((self.a.n, 2)) @ [1, 1j])[:, None]*self.row[:, None]
        left = abs((b-self.a @ self.inverse(b))/self.row[:, None]).max()/abs(b/self.row[:, None]).max()
        if not left <= INVERSE_LIMIT:
            raise np.linalg.LinAlgError('The inverse of the FMM operator leaves {:.0e} of a right-hand side.'.format(left))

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
    @_with_one_team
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
    @_with_one_team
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


def factored(operator, *arguments, **options):
    """The FMM's factor, or that of GHOST's own operator where the inverse does not work or does not fit."""
    try:
        return FMMFactor(operator, *arguments, **options)
    except (np.linalg.LinAlgError, MemoryError) as error:
        if operator.replacement is None:
            raise
        reason = '{}: {}'.format(type(error).__name__, error)
    # Outside the handler, so that the error no longer holds the unfinished inverse.
    replacement = operator.replacement
    operator.__dict__ = {name: getattr(operator, name) for name in ('n', 'coordinates')}    # the caller keeps the operator
    own = replacement(reason)
    return getattr(own, 'factor_class', CompressedFactor)(own, *arguments, **options)


class FMMOperator(FMM):
    factor_class = staticmethod(factored)
    replacement = None          # reason -> GHOST's own operator for the same system
    reserved_partner_bytes = 0
    flat_products = False

    comparison = _scales = near_error = None
    near_check_seconds = 0.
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


def load_libraries(settings):
    """Build and load what a solve needs, so that a missing compiler shows before any work is done."""
    try:
        for wanted, load in ((settings['compiled'], native.library), (settings['quadrature'], quadrature._library),
                             (settings['skeleton'], skeleton._library)):
            if wanted:
                load()
    except (OSError, RuntimeError) as error:
        raise Unsupported('The compiled FMM passes are not available. {}'.format(error)) from error


class Records(list):
    """One record per factorization. ``handed_over`` lists the systems that GHOST's own operator solved instead."""
    def __init__(self):
        super().__init__()
        self.handed_over = []


@contextmanager
def installed(profile='fast', **changes):
    """GHOST's Compressed backend with FMM operators; yields the solve records.

    GHOST's own operator takes every system below its hierarchical threshold, every
    formulation that the study does not cover, and every operator that failed its
    self-check, has no usable inverse or did not fit into memory while either was built.
    It takes all of them where the compiled libraries cannot be built or loaded.

    With the ``direct`` profile, Automatic prefers the FMM to Dense from ``limits.CROSSOVER``
    unknowns, and on Linux every thread of this process shares one heap from then on
    (``limits.share_one_heap``).
    """
    unknown = set(changes)-set(FAST)
    if unknown:
        raise ValueError('Unknown FMM settings: '+', '.join(sorted(unknown)))
    settings, events = {**PROFILES[profile], **changes}, Records()
    original, original_storage, original_rank = runtime.hierarchical, memory.hmatrix_storage, selection.rank_forecast

    def hierarchical(oracle, xy):
        if integrity_tile_retry.get() or not runtime.hierarchical_selected(oracle.n):
            return original(oracle, xy)
        sources = getattr(oracle, 'oracles', None)
        try:
            waves = {tuple(m.k for m in media_of(source)) for source in sources or (oracle,)}
        except NotImplementedError as error:
            return hand_over(oracle, xy, str(error))
        if sources and (not settings['paired'] or len(waves) > 1):
            return None, 'The FMM study assembles these polarizations separately.'
        try:
            load_libraries(settings)
            found = assemble(oracle, sources or (oracle,), xy)
            if not sources:
                found.replacement = partial(replacement, oracle, xy)
            return found, None
        except (Unsupported, np.linalg.LinAlgError, MemoryError) as error:
            reason = '{}: {}'.format(type(error).__name__, error)
        # Outside the handler, so that the error no longer holds the unfinished operator.
        return switch(oracle, xy, reason)

    def replacement(oracle, xy, reason):
        """GHOST's own operator, or its tiles, for a system whose FMM operator passed but has no usable inverse."""
        own, refused = switch(oracle, xy, reason)
        return own if own is not None else runtime.build(oracle, xy, tile_reason=refused or reason)

    def switch(oracle, xy, reason):
        warnings.warn('GHOST switched from the FMM to Compressed. '+reason, RuntimeWarning, stacklevel=3)
        release_free_heap()
        return hand_over(oracle, xy, reason)

    def hand_over(oracle, xy, reason):
        refused = limits.admit(oracle)
        events.handed_over.append(dict(reason=reason, unknowns=oracle.n, refused=refused))
        return original(oracle, xy) if refused is None else (None, refused)

    def storage(mesh, infos, formulation, system_dofs, layout=None, pressure_candidate=False):
        model = original_storage(mesh, infos, formulation, system_dofs, layout, pressure_candidate)
        if model is None:
            return model
        from ghost_backend.twod.formulations import regions, sheet_dielectric
        xy = (sheet_dielectric.coordinates(mesh, sheet_dielectric.body_nodes(mesh)) if formulation == 'sheet_dielectric' else
              runtime.coordinates(mesh, system_dofs) if layout is None else regions.dof_coordinates(mesh, layout))
        waves = {complex(k) for info in infos for k in (info.k_plus, info.k_minus) if k is not None}
        kept = {k: v for k, v in model.items() if k.startswith(('medium', 'attenuation', 'rank_model'))}
        return dict(kept, compressed=model, **limits.forecast(
            xy, hmatrix.support_radius(mesh, xy), sorted(waves, key=abs), settings))

    @timed_stage('fmm_assembly')
    def assemble(oracle, sources, xy):
        threads = get_assembly_threads()
        release_free_heap()             # what the other polarization's solve no longer uses
        # A pair of polarizations shares one tree, one near-field pass and one set of translations.
        started, allowance = time.perf_counter(), limits.Allowance()
        radius, pool = hmatrix.support_radius(sources[0].mesh, xy), Pool(threads)
        tree, _ = limits.tree_of(xy, radius, settings)
        near = len(sources)*limits.near_bytes(tree)
        allowance(near, near)
        stamps = Stamps()
        stamp = stamps.add if settings['checked'] else lambda block: block
        rows, expansions, slack, elements = None, None, 1., None
        if settings['quadrature']:
            elements = Quadrature(oracle, tree)
            with pool.team():
                rows = elements.near_rows(pool, stamp)
                runtime.checkpoint()
                shared = Expansions(elements, settings['fmm_tolerance'])
                expansions = shared, shared.leaves(pool, stamp)
            slack = 1. if elements.width == 2 else COARSE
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
        allowance(sum(f.bytes for f in found))
        if settings['checked']:
            if elements is not None:
                with pool.team():
                    recheck(found, Quadrature(oracle, tree, second=True), pool)
            compare(found, oracle, settings['seed'])
        native.trim()
        return found if len(found) > 1 else found[0]

    # Only the direct inverse has a forecast of its own. The others are planned as GHOST's operator.
    planned = settings['skeleton']
    if planned:
        limits.share_one_heap()
    with patch.object(runtime, 'hierarchical', hierarchical), \
            patch.object(memory, 'hmatrix_storage', storage if planned else original_storage), \
            patch.object(selection, 'rank_forecast', partial(limits.rank_forecast, original_rank) if planned else original_rank):
        yield events
