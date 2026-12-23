"""Opt-in use of the skeleton solver by the 2-D field path.

``GHOST_COMPRESSED_FORMAT=skeleton`` with the ``compressed`` factorization makes
``runtime.hierarchical`` return a ``SkeletonOperator`` (one per polarization)
in place of an H-matrix. It holds no coefficients: ``twod.fields`` asks it for
amplitudes directly, and the first request solves both polarizations (sheets
alone or beside conductors are separate sources, solved one by one). A request it
cannot serve (densities, adaptive meshing) builds the default operator instead,
and so does an equation without a separated description. Adaptive runs ask for
densities only if the mesh has to be refined.
Defaults are unchanged.

``GHOST_SKELETON_TOLERANCE`` (1e-10) is the relative interpolation tolerance.
The solver makes two estimates of its field error from a sample of true
coefficients: one from their effect at the sampled unknowns, and one without
regard to signs that includes the norm of the solution over all unknowns, which
a resonator outside the sample cannot escape. A solve is
accepted if ``SAFETY`` times the first and ``SURE`` times the second are below
``GHOST_SKELETON_TARGET_DB`` (1e-4 dB, for fields within 60 dB of the peak), the
inverse changes by less than ``SHIFT``, its
sampled residual passes the quality gate of the run and no elimination has a
backward error above ``BACKWARD``. Otherwise it is repeated with more Gauss
points and a tolerance 100 times smaller, down to 1e-11, before the default
operator takes over. That operator also takes over when ``DOUBT`` times a
requested condition number exceeds the limit of the quality gate, and when its
memory plan is the smaller one. Its evidence says why. The number is estimated
only on request (``skeleton_condition``).
"""
import functools
import gc
import inspect
import itertools
import math
import threading
import numpy as np
from scipy.spatial import ConvexHull, QhullError, cKDTree
from ghost_backend.execution.options import environment_value
from ghost_backend.execution.runtime import ScopedValue


SAFETY = 10.        # the estimate is a sample, up to 2.4 times too small on random bodies (see the study), and
                    # far too small in thin walls and for weak scatterers, where the next one counts
RESIDUAL = 5e-7     # half the default limit of the quality gate (residual_norm_max)
CONDITION = 1e6     # its default limit of the condition number (condition_est_max)
SURE = 5.           # of the estimate without signs, which was up to 2.9 times too small on 701 random fields
DOUBT = 3.          # by which the sampled condition number may be too small: 2 of 1,539 random scenes had less than a third
SHIFT = .1          # largest relative change of the inverse for which first-order estimates count
BACKWARD = 1e-11    # largest backward error of an elimination
TIGHTEST = 1e-11
BLOCK = 128         # directions solved at a time
MODEL = 'skeleton_v1'       # of the memory plan
BASELINE = 128*1024**2      # of the interpreter, part of every memory plan
PORTS = 60          # sampled and near unknowns of a cluster that the model includes
DEEPEST = 6         # level of the tree that memory plans look at
LEAF = 36*1024**2   # bytes of work in a leaf, unless it turns out larger
SMALL = 300*1024**2 # bytes that nobody has to save: a third of it is the interpreter
HEAP = 48*1024**2   # bytes that freed arrays leave in the process
MARGIN = 1.1        # of the work in memory plans over its largest arrays
MOMENTS = 16*1024   # bytes per node that near pairs of P2 and P3 panels keep in the cache of moments
# The caller's own quality_thresholds, as given.
_THRESHOLDS = ScopedValue('ghost_skeleton_quality_thresholds', default=None)
_DENSITIES = ScopedValue('ghost_skeleton_densities', default=False)


def selected():
    value = environment_value('GHOST_COMPRESSED_FORMAT', 'hmatrix').strip().lower()
    if value not in ('', 'hmatrix', 'skeleton'):
        raise ValueError('GHOST_COMPRESSED_FORMAT must be hmatrix or skeleton.')
    return value == 'skeleton' and not _DENSITIES.get()


def needs_densities(function):
    """Decorator: the function reads densities, so the default operator serves it from the start."""
    @functools.wraps(function)
    def run(*args, **kwargs):
        with _DENSITIES.override(True):
            return function(*args, **kwargs)
    return run


def declined():
    """Why the admitted memory plan is one of the default operator instead ('' if it is not)."""
    from ghost_backend.execution.memory_budget import current
    ledger = current()
    return ((ledger.plan if ledger is not None else None) or {}).get('skeleton_declined', '')


def active():
    """The skeleton solver is selected and admitted for the current system."""
    return selected() and not declined()


def expected(oracle):
    """And it has not refused this coefficient source."""
    return active() and not getattr(oracle, 'skeleton_rejected', False)


def honor_quality(function):
    """Decorator: the solver's ``quality_thresholds`` also decide which skeleton solves are accepted."""
    signature = inspect.signature(function)

    @functools.wraps(function)
    def run(*args, **kwargs):
        with _THRESHOLDS.override(signature.bind_partial(*args, **kwargs).arguments.get('quality_thresholds')):
            return function(*args, **kwargs)
    return run


def residual_limit():
    """Largest sampled residual accepted: half the limit that the caller will check."""
    return min(RESIDUAL, .5*float(dict(_THRESHOLDS.get() or {}).get('residual_norm_max', 1)))


def condition_limit():
    """Limit of the quality gate for the condition number.

    Sampled numbers above a ``DOUBT``-th of it are left to the default operator,
    whose estimate does not depend on a sample.
    """
    return float(dict(_THRESHOLDS.get() or {}).get('condition_est_max', CONDITION))


def _setting(name, default, valid, rule):
    text = environment_value(name, '').strip()
    try:
        value = float(text or default)
    except ValueError:
        value = math.nan
    if not valid(value):
        raise ValueError('{} must {}, not {!r}.'.format(name, rule, text))
    return value


def tolerance():
    return _setting('GHOST_SKELETON_TOLERANCE', 1e-10, lambda x: 1e-12 <= x <= 1e-3, 'lie between 1e-12 and 1e-3')


def target():
    return _setting('GHOST_SKELETON_TARGET_DB', 1e-4, lambda x: 0 < x < math.inf, 'be positive and finite')


def identity(factorization):
    """The accuracy settings, for the records of runs whose ``factorization`` can use the solver."""
    if factorization in ('compressed', 'adaptive', 'automatic') and selected():
        return dict(skeleton_solver=[tolerance(), target()])
    return {}


def decibels(error, field):
    """Largest level change that ``error`` can cause, for fields within 60 dB of the peak."""
    size = np.abs(field)
    size = np.maximum(size, 1e-3*size.max(initial=0))
    return float((20*np.log10(1+error/np.where(size > 0, size, 1))).max(initial=0))


class SharedSolve:
    """The solve common to the operators of one oracle (both polarizations if paired)."""
    def __init__(self, oracle, xy, checkpoint):
        from ghost_backend.compressed.skeleton_functionals import media_of, Unsupported
        self.oracle, self.xy, self.checkpoint = oracle, np.asarray(xy, float), checkpoint
        self.sources = list(getattr(oracle, 'oracles', [oracle]))
        # What cannot be described is refused here, before anything is built.
        waves = [[m.k for m in media_of(source)[0]] for source in self.sources]
        if any(w != waves[0] for w in waves):
            raise Unsupported('the polarizations use different media')
        self.key = self.fields = None
        self.reason, self.operators, self.sizes, self.space = '', None, (), None
        self.evidence = dict(operator='skeleton', tolerance=tolerance(), target_db=target(), solves=0)

    def amplitudes(self, angles, observations, condition=False):
        """Fields [polarization, angle(, receiver)], or None if they miss the target (``reason``)."""
        from ghost_backend.execution.memory import release_free_heap
        key = (angles.tobytes(), None if observations is None else observations.tobytes(), condition)
        if key != self.key:
            self.key, self.fields = key, None
            tol, finer = tolerance(), 0
            while True:
                self.fields = self._attempt(angles, observations, tol, finer, condition)
                if self.fields is None:     # its arrays go before anything else is priced and built
                    gc.collect()            # tracebacks and threads hold them in cycles
                    release_free_heap()
                if self.fields is not None or self.stop or finer and tol <= 1.5*TIGHTEST:
                    break
                tol, finer = min(tol, max(tol/100, TIGHTEST)), 2
        return self.fields

    def _attempt(self, angles, observations, tol, finer, condition):
        from ghost_backend.compressed.skeleton import SkeletonSolver
        from ghost_backend.compressed.skeleton_functionals import Unsupported
        from ghost_backend.execution.cpu import configured_batch_size
        from ghost_backend.execution.memory_budget import current
        from ghost_backend.execution.metrics import timed_stage
        from ghost_backend.twod.operators import get_assembly_threads
        self.stop = True
        ledger = current()
        plan = (ledger.plan if ledger is not None else None) or {}
        if self.space is None:
            # The list of close panels may take what the default operator would take beyond the process itself.
            self.space = (plan['alternative_peak_bytes']-plan['process_geometry_bytes']
                          if plan.get('alternative_peak_bytes') else math.inf)
        workers = min(get_assembly_threads(), plan.get('workers', math.inf) if plan.get('model') == MODEL else math.inf)

        @timed_stage('skeleton_solve')
        def run():
            solver = SkeletonSolver(self.oracle, self.xy, angles, observations, tol=tol, finer=finer,
                                    workers=workers, batch=min(BLOCK, configured_batch_size()),
                                    checkpoint=self.checkpoint, space=min(.5*room(ledger), self.space),
                                    condition=condition)
            admission = Admission(solver, self.sizes, 1.25 if finer else 1)
            self.sizes = admission.joined
            try:
                return solver, solver.solve()
            finally:
                admission.solver = None     # they refer to each other, and a solver has to go once it is used
        try:
            solver, fields = run()
        except (Unsupported, np.linalg.LinAlgError, MemoryError) as exc:
            self.reason = '{}: {}'.format(type(exc).__name__, exc)
            return None
        likely, cautious = ([decibels(x*e.size, f) for e, f, x in zip(solver.error, fields, scale)]
                            for scale in ([e.factor for e in solver.error], [1]*len(fields)))
        whole = [decibels(e.whole, f) for e, f in zip(solver.error, fields)]
        bound = [float(e.bound/max(np.abs(f).max(), 1e-300)) for e, f in zip(solver.error, fields)]
        shift = max(e.shift for e in solver.error)
        self.residuals, self.condition = solver.residual, solver.condition
        self.evidence.update(solver.stats, tolerance=tol, solves=self.evidence['solves']+1, threads=solver.workers,
                             estimated_error_db=cautious, error_from_norms_db=whole, likely_error_db=likely,
                             sampled_error_bound=bound, inverse_change=shift)
        if not np.all(np.isfinite(fields)) or not np.all(np.isfinite([cautious, whole])):
            self.reason = 'Non-finite fields.'
            return None
        self.stop = False
        worst = max(SAFETY*max(cautious), SURE*max(whole))
        residual, limit, rounding = max(r.max() for r in self.residuals), residual_limit(), solver.stats['elimination_error']
        if worst <= target() and shift <= SHIFT and residual <= limit and rounding <= BACKWARD:
            return fields
        self.reason = ('Estimated error {:.1e} dB from samples (times {:g}) and {:.1e} dB from norms (times {:g}; target {:g} dB), '
                       'change of the inverse {:.1e} (limit {:g}), sampled residual {:.1e} (limit {:g}) and backward error {:.1e} '
                       '(limit {:g}) at tolerance {:g}.').format(max(cautious), SAFETY, max(whole), SURE, target(), shift, SHIFT,
                                                                 residual, limit, rounding, BACKWARD, tol)
        return None


class SkeletonOperator:
    """Stand-in for one polarization's compressed operator."""
    compressed_operator = True

    def __init__(self, shared, index):
        self.shared, self.index = shared, index
        self.n = shared.oracle.n
        self.shape, self.dtype = (self.n, self.n), np.dtype(complex)
        self.coordinates, self.evidence = shared.xy, shared.evidence
        self.bytes = self.reserved_partner_bytes = 0

    def __len__(self):
        return self.n

    def load(self):
        return self

    def close(self):
        self.shared = None

    def fallback(self):
        """The default compressed operator of this polarization, admitted at its own price."""
        from ghost_backend.compressed import runtime
        from ghost_backend.execution.metrics import timed_stage
        shared = self.shared
        reason = shared.reason or 'Densities were requested.'
        made, shared.operators = shared.operators, None
        readmit(reason)
        if made is not None and self.index:
            made[1].load()
            operator = made[1]
        else:
            for source in shared.sources:
                source.skeleton_rejected, source.skeleton_reason = True, reason
            pair = None
            if (len(shared.sources) > 1 and not self.index and runtime.hierarchical_selected(self.n)
                    and not getattr(shared.oracle, 'retry_individually', False)):
                # Both polarizations of an H-matrix from one traversal, as without this solver.
                pair, _ = timed_stage('compressed_assembly')(runtime.hierarchical)(shared.oracle, shared.xy)
            if pair is not None:
                pair[0].reserved_partner_bytes = runtime.payload_bytes(pair[1])
                shared.operators = pair
            operator = runtime.build(shared.sources[self.index], shared.xy) if pair is None else pair[0]
        operator.skeleton_reason = reason
        if self.evidence['solves']:
            operator.evidence['skeleton_attempt'] = dict(self.evidence)
        return operator

    def direct_fields(self, angles, observations, evidence, diagnostics=None, label=''):
        """(amplitudes, relative residuals), or None when the error target is out of reach."""
        from ghost_backend.execution.cpu import configured_batch_size
        from ghost_backend.twod.solver import _record_dense_backend_event
        fields = self.shared.amplitudes(np.asarray(angles, float), observations, diagnostics is not None)
        if fields is None:
            return None
        if diagnostics is not None and not DOUBT*max(self.shared.condition) <= condition_limit():
            self.shared.reason = 'Estimated condition number {:.1e} (times {:g}; limit {:g}).'.format(
                max(self.shared.condition), DOUBT, condition_limit())
            return None
        fields = fields[self.index]
        if diagnostics is not None:
            diagnostics.pop('condition_balance_blocks', None)
            diagnostics.update(condition_est=self.shared.condition[self.index], condition_label=label,
                               condition_method='equilibrated_1norm_sampled_unknowns',
                               linear_backward_error=self.evidence['elimination_error'],
                               linear_backward_error_limit=BACKWARD,
                               linear_backward_error_scope='eliminations, one random solution each')
        batch = min(BLOCK, configured_batch_size())
        batches = [min(batch, len(angles)-start) for start in range(0, len(angles), batch)]
        event = dict(unknowns=self.n, factorizations=1, rhs_batches=len(batches), max_rhs_columns=max(batches),
                     compressed=self.evidence, preconditioners=[])
        if evidence is not None:
            evidence.append(event)
        for i, count in enumerate(batches):
            _record_dense_backend_event(requested='cpu', used='cpu_skeleton', n=self.n, factorizations=int(not i),
                                        rhs_columns=count, compressed=event,
                                        condition_method=(diagnostics or {}).get('condition_method'))
        return fields, self.shared.residuals[self.index]


def foreseen(tree, panels_of, centre, length, media):
    """Ports of the largest pair of clusters to be joined, for every level of ``tree`` down to ``DEEPEST``.

    The field that a contour receives from others at distance d(s) has a rank
    of about 1.5 times the integral of max(|k|/pi, 4/d) ds, plus 60, in every
    medium that reaches beyond the cluster (``media``: wavenumber, mask of its
    panels, multiplicity). It does not exceed the same integral along a line
    around the cluster, where of many small bodies only the outer ones count,
    plus 14 for every contour that the line crosses. In a lossy medium only
    what lies within the skin counts. Fitted to 67 scenes:
    98 % of all counts lie within .45 and 1.65 times this. ``PORTS`` more are
    sampled unknowns and near ones; ``Admission`` counts these once they are
    known.
    """
    sizes = np.zeros(len(tree))
    for c in np.flatnonzero((tree.level > 0) & (tree.level <= DEEPEST)):
        mine = np.zeros(len(length), bool); mine[panels_of(c)] = True
        for k, mask, times in media:
            own, others = np.flatnonzero(mask & mine), mask & ~mine
            if len(own) and others.any():
                kd = cKDTree(centre[others])

                def rank(points, size):
                    gap, nearest = kd.query(points)
                    rate = np.maximum(abs(k)/np.pi, 4/np.maximum(gap, .5*size))*(abs(k.imag)*gap < 40)
                    return rate @ size, np.sum(gap < .51*(size+length[others][nearest]))
                count, crossed = rank(centre[own], length[own])
                around = _outline(centre[own], np.median(length[own]))
                if around is not None:
                    count = min(count, rank(*around)[0]+14*crossed)
                sizes[c] += times*(60+1.5*count)
        sizes[c] += PORTS
    pair = np.bincount(np.maximum(tree.parent, 0), sizes, len(tree))
    return [int(pair[(tree.level == level-1) & (tree.left >= 0)].max()) for level in range(1, min(DEEPEST, tree.level.max())+1)]


def _outline(points, step):
    """Points along the convex hull of ``points`` about ``step`` apart, and the lengths that they stand for."""
    try:
        hull = points[ConvexHull(points).vertices]
    except (QhullError, ValueError):            # few points, or all on a line
        return None
    ahead = np.roll(hull, -1, 0)-hull
    side = np.hypot(*ahead.T)
    count = np.minimum(np.ceil(side/step), 1000).astype(int)
    of = np.repeat(np.arange(len(hull)), count)
    at = np.arange(len(of))-np.repeat(np.cumsum(count)-count, count)
    return hull[of]+ahead[of]*((at+.5)/count[of])[:, None], (side/count)[of]


def storage_model(mesh, infos, layout=None):
    """What the ranks depend on, from the mesh: per bisection level, the largest pair of clusters (``foreseen``).

    A region whose conductors need two impedance laws counts twice (``layout``:
    skeleton_functionals.two_laws). The regions beside a sheet have numbers of
    their own but are no media.
    """
    from ghost_backend.compressed.skeleton import Tree, facing
    from ghost_backend.compressed.skeleton_functionals import two_laws
    from ghost_backend.twod.constants import VIRTUAL_SHEET_REGION_START
    nodes = np.array([node.xy for node in mesh.nodes], float)
    centre = np.array([nodes[list(e.node_ids)].mean(0) for e in mesh.elements])
    length = np.array([e.length for e in mesh.elements])
    media = {}
    for i, info in enumerate(infos):
        for region, k in ((info.plus_region, info.k_plus), (info.minus_region, info.k_minus)):
            if 0 <= region < VIRTUAL_SHEET_REGION_START and k is not None:
                media.setdefault((region, complex(k)), np.zeros(len(length), bool))[i] = True
    twice = dict.fromkeys(media, 1)
    if layout is not None:
        ids = np.asarray([e.node_ids for e in mesh.elements], int)
        for region, faces in layout['region_ifaces'].items():
            faces = [layout['ifaces'][i] for i in faces]
            if any(min(f['r_m'], f['r_p']) < 0 and two_laws(f, ids) for f in faces):
                twice.update({key: 2 for key in media if key[0] == region})
    a, b, cost = facing(centre, length, list(media.values()))
    tree = Tree(centre, max(32, len(length)//2**DEEPEST), (np.r_[a, b], np.r_[b, a]), np.r_[cost, cost])
    joined = foreseen(tree, tree.members, centre, length, [(k, mask, twice[r, k]) for (r, k), mask in media.items()])
    return dict(joined=joined or [2*len(length)], media=sum(twice.values()))


def room(ledger, grown=0):
    """Bytes that admission will grant now to a plan with the interpreter's ``BASELINE`` in it.

    The reservation of the request, or less where the memory of the machine is
    short: this process may have grown since the reservation was made. ``grown``
    bytes of that are part of the plan.
    """
    from ghost_backend.twod.solver import _solve_memory_limit_gb
    if ledger is None:
        return int(_solve_memory_limit_gb()*1024**3)
    plan, ledger.plan = ledger.plan, dict(process_baseline_bytes=BASELINE)
    try:
        return int(min(ledger.stable(), ledger.limit((BASELINE+grown)/1024**3 if grown else 0.))*1024**3)
    finally:
        ledger.plan = plan


def forecast(n, d, count, batch, threads, resources, reservation=math.inf):
    """Memory plan of a skeleton solve with as many threads as fit the ``reservation`` (bytes), at least one.

    ``readmit`` prices the default operator if it takes over. On the 17 scenes of
    the study with 1 and 4 threads the plan was 1.12 to 1.85 times the measured
    peak, and up to 1.94 times with P3 elements. The solve may have begun with
    more threads, which hold relations while they wait.
    """
    from ghost_backend.compressed.memory import retained_overhead
    storage = resources['skeleton_storage']
    joined, leaf = np.array(storage['joined'], float), max(LEAF, storage.get('leaf', 0))
    if resources.get('basis_width', 2) > 2:
        resources = dict(resources, moment_cache_bytes=min(MOMENTS*n, resources.get('moment_cache_bytes', math.inf)))
    overhead, block = retained_overhead(n, count, resources)+storage.get('kept', 0)+HEAP, min(BLOCK, batch, count)
    for workers in range(max(1, int(threads)), 0, -1):
        # The last system with a few arrays of right-hand sides, a leaf in every thread, or
        # merges beside the relations that wait for them above, and leaves in the other threads.
        at_once = np.minimum(workers, 2.**np.arange(len(joined)))
        held = .5*np.minimum(max(workers, storage.get('threads', 0)), 2.**np.arange(len(joined)))*joined**2
        waiting = np.cumsum(held)-held
        merges = 16*(5*at_once*joined**2+waiting)+(workers-at_once)*leaf
        work = max(16*(4*joined[0]+5*block+2*64)*joined[0], merges[1:].max(initial=0), workers*leaf)
        peak = int(math.ceil(overhead+MARGIN*work))
        if peak <= reservation:
            break
    phases = dict.fromkeys(('assembly', 'factorization', 'solve'), peak)
    return dict(model=MODEL, peak_bytes=peak, system_dofs=int(d), phase_bytes=phases,
                nonstorage_phase_bytes=dict(phases), process_baseline_bytes=BASELINE, process_geometry_bytes=int(overhead),
                operator_bytes=0, operator_allowance_bytes=0, resident_operator_bytes=0, temporary_disk_bytes=0,
                final_system=int(joined[0]), workers=workers, storage_fits=True, sampled=False, samples=0,
                storage_policy='no_operator_storage')


class Admission:
    """The memory plan of a solve, revised as its real sizes become known.

    Before anything is assembled, for the real tree and its near unknowns:
    hundreds of tiny panels within one ordinary panel length keep each other as
    ports, which ``storage_model`` cannot foresee. And before every merge and
    leaf that is larger than planned (``SkeletonSolver.watch``). If that fits
    with fewer threads only, the solver goes on with those; and with fewer
    threads if more would need more than the default operator. What does not fit
    at all raises ``Unsupported``, and the default operator takes over, as it
    does if its plan is the smaller one before the solve starts.
    ``growth`` applies to a solve with a smaller tolerance than the model's;
    ``sizes`` were met in a previous one.
    """
    def __init__(self, solver, sizes=(), growth=1.):
        from ghost_backend.execution.cpu import current_state
        from ghost_backend.execution.memory_budget import current, process_memory
        self.ledger, self.state, self.lock = current(), current_state(), threading.Lock()
        self.resources = dict(getattr(self.state, 'current_resources', None) or {})
        self.solver, self.batch, self.leaf, self.kept, self.refusal = solver, solver.batch, LEAF, 0, None
        self.threads = 0            # that have begun
        plan = (self.ledger.plan if self.ledger is not None else None) or {}
        self.joined, self.resident = list(sizes), process_memory()[0]
        self.alternative = plan.get('alternative_peak_bytes')       # the plan of the default operator
        if plan.get('model') != MODEL or not self.resources.get('skeleton_storage'):
            return              # nobody planned this one
        near, self.kept = solver.near_load()
        panels, media = solver.panels, []
        for medium, used in zip(solver.media[0], solver.leaves.used):
            mask = np.zeros(len(panels.length), bool); mask[used] = True
            media.append((complex(medium.k), mask, 1))
        model = foreseen(solver.tree, lambda c: np.concatenate([solver._own(m, c) for m in range(len(media))]),
                         (panels.p0+panels.p1)/2, panels.length, media) or [2*solver.n]
        rows = itertools.zip_longest(model, near, sizes, fillvalue=0)
        self.joined = [int(growth*max(a+max(b-PORTS, 0), c)) for a, b, c in rows]
        self.price(near[0] if near else 0, math.inf if len(sizes) else self.alternative or math.inf)
        self.threads, solver.watch = solver.workers, self.watch

    def price(self, near=0, cap=math.inf):
        """Let as many threads go on as fit now, within ``cap`` bytes; the plan is recorded if it has grown."""
        from ghost_backend.compressed.skeleton_functionals import Unsupported
        from ghost_backend.execution.memory_budget import process_memory, record_plan
        plan = self.ledger.plan
        limit = min(cap, max(room(self.ledger, max(0, process_memory()[0]-self.resident)), plan['peak_bytes']))
        storage = dict(joined=self.joined, leaf=self.leaf, kept=self.kept, threads=self.threads)
        new = forecast(self.resources['nodes'], self.resources['system_dofs'], max(1, getattr(self.state, 'n_rhs', 256)),
                       self.batch, self.solver.workers, dict(self.resources, skeleton_storage=storage),
                       min(limit, self.alternative or math.inf))
        if new['peak_bytes'] > limit:
            raise Unsupported('the clusters need {:.2f} GiB ({:.0f} functionals and {} unknowns beside each other at the '
                              'top); {:.2f} GiB {}'.format(new['peak_bytes']/1024**3, max(self.joined), near, limit/1024**3,
                                                           'are enough for the default operator' if limit == cap else 'are available'))
        if new['peak_bytes'] > plan['peak_bytes']:
            if self.alternative:
                new['alternative_peak_bytes'] = self.alternative
            record_plan(new)
            self.state.memory_estimates.append(new)
        self.solver.workers = new['workers']

    def watch(self, level, size):
        """Called from any thread before a leaf (``level`` None, bytes) or a merge (ports of both clusters)."""
        with self.lock:
            if self.refusal is not None:        # the other threads stop as well
                raise self.refusal
            if level is None:
                if size <= self.leaf:
                    return
                self.leaf = size
            else:
                self.joined += [0]*(level+1-len(self.joined))
                if size <= self.joined[level]:
                    return
                self.joined[level] = size
            try:
                self.price()
            except Exception as exc:
                self.refusal = exc
                raise


def readmit(reason):
    """Admit the default operator in place of the skeleton solver before it is built, with fewer angles at a time if need be.

    ``reason`` (why it takes over) stands in the message if it does not fit.
    """
    from ghost_backend.compressed.runtime import planned_forecast, checkpoint
    from ghost_backend.execution.angle_batch import recover
    from ghost_backend.execution.cpu import configured_batch_size, current_state
    from ghost_backend.execution.memory_budget import current, record_plan
    from ghost_backend.twod.operators import get_assembly_threads
    ledger, state = current(), current_state()
    plan = ledger.plan if ledger is not None else None
    resources = dict(getattr(state, 'current_resources', None) or {})
    if plan is None or plan.get('model') != MODEL or not resources:
        return              # it was priced from the start
    resources.pop('skeleton_storage', None)
    count = max(1, getattr(state, 'n_rhs', 256))

    def estimate():
        plan = planned_forecast(resources['nodes'], resources['system_dofs'], count, min(configured_batch_size(), count),
                                get_assembly_threads(), resources)
        record_plan(plan)
        state.memory_estimates.append(plan)
        return plan['peak_bytes']/1024**3
    peak, _ = recover(estimate(), ledger.limit(), estimate, ledger.limit, checkpoint, count,
                      system_dofs=resources['system_dofs'], reason='default operator in place of the skeleton solver')
    ledger.require(peak, reason.rstrip('.')+'. The default operator in place of the skeleton solver')


def operators(oracle, xy, checkpoint):
    """Operator or pair, or None where the default one has to be built (``skeleton_reason`` of the sources says why)."""
    from ghost_backend.compressed.skeleton_functionals import Unsupported
    sources = getattr(oracle, 'oracles', None)
    if not selected() or any(getattr(s, 'skeleton_rejected', False) for s in sources or [oracle]):
        return None
    if declined():
        for source in sources or [oracle]:
            source.skeleton_rejected, source.skeleton_reason = True, declined()
        return None
    try:
        shared = SharedSolve(oracle, xy, checkpoint)
    except Unsupported as exc:
        for source in sources or [oracle]:
            source.skeleton_rejected, source.skeleton_reason = True, str(exc)
        readmit(str(exc))
        return None
    made = [SkeletonOperator(shared, i) for i in range(len(shared.sources))]
    return tuple(made) if sources else made[0]
