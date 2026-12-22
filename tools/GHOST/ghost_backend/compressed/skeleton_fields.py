"""Opt-in use of the skeleton solver by the 2-D field path.

``GHOST_COMPRESSED_FORMAT=skeleton`` with the ``compressed`` factorization makes
``runtime.hierarchical`` return a ``SkeletonOperator`` (one per polarization)
in place of an H-matrix. It holds no coefficients: ``twod.fields`` asks it for
amplitudes directly, and the first request solves both polarizations. A
request it cannot serve (densities, adaptive meshing) builds the default
operator instead, and so does an equation without a separated description.
Adaptive runs ask for densities only if the mesh has to be refined.
Defaults are unchanged.

``GHOST_SKELETON_TOLERANCE`` (1e-10) is the relative interpolation tolerance.
The solver estimates its own field error from a sample of true coefficients.
A solve is accepted if ``SAFETY`` times that is below ``GHOST_SKELETON_TARGET_DB``
(1e-4 dB, for fields within 60 dB of the peak) and its sampled residual passes
the quality gate of the run. Otherwise it is repeated with more Gauss points
and a tolerance 100 times smaller, down to 1e-11, before the default operator
takes over. That operator also takes over when only its memory plan fits the
reservation. Its evidence says why.
"""
import functools
import inspect
import math
import numpy as np
from ghost_backend.execution.options import environment_value
from ghost_backend.execution.runtime import ScopedValue


SAFETY = 10.        # the estimate is a sample: near a resonance 1 in 20 is ten times too small (see the study)
RESIDUAL = 5e-7     # half the default limit of the quality gate (residual_norm_max)
CONDITION = 1e6     # its default limit of the condition number (condition_est_max)
TIGHTEST = 1e-11
BLOCK = 128         # directions solved at a time
MODEL = 'skeleton_v1'       # of the memory plan
BASELINE = 128*1024**2      # of the interpreter, part of every memory plan
FORESEEN = 40       # near unknowns of two clusters that the model includes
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
    """Largest sampled condition number that is reported.

    The sample can be two or three times too large. A value beyond the limit
    of the quality gate is left to the default operator, which computes it.
    """
    return float(dict(_THRESHOLDS.get() or {}).get('condition_est_max', CONDITION))


def tolerance():
    value = float(environment_value('GHOST_SKELETON_TOLERANCE', '1e-10'))
    if not (math.isfinite(value) and 1e-12 <= value <= 1e-3):
        raise ValueError('GHOST_SKELETON_TOLERANCE must lie between 1e-12 and 1e-3.')
    return value


def target():
    value = float(environment_value('GHOST_SKELETON_TARGET_DB', '1e-4'))
    if not value > 0:
        raise ValueError('GHOST_SKELETON_TARGET_DB must be positive.')
    return value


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
        self.reason, self.operators = '', None
        self.evidence = dict(operator='skeleton', tolerance=tolerance(), solves=0)

    def amplitudes(self, angles, observations):
        """Fields [polarization, angle(, receiver)], or None if they miss the target (``reason``)."""
        key = (angles.tobytes(), None if observations is None else observations.tobytes())
        if key != self.key:
            self.key, self.fields = key, None
            tol, finer = tolerance(), 0
            while True:
                self.fields = self._attempt(angles, observations, tol, finer)
                if self.fields is not None or self.stop or finer and tol <= 1.5*TIGHTEST:
                    break
                tol, finer = min(tol, max(tol/100, TIGHTEST)), 2
        return self.fields

    def _attempt(self, angles, observations, tol, finer):
        from ghost_backend.compressed.skeleton import SkeletonSolver
        from ghost_backend.compressed.skeleton_functionals import Unsupported
        from ghost_backend.execution.cpu import configured_batch_size
        from ghost_backend.execution.memory_budget import current
        from ghost_backend.execution.metrics import timed_stage
        from ghost_backend.twod.operators import get_assembly_threads
        self.stop = True
        ledger = current()
        plan = (ledger.plan if ledger is not None else None) or {}
        workers = min(get_assembly_threads(), plan.get('workers', math.inf) if plan.get('model') == MODEL else math.inf)

        @timed_stage('skeleton_solve')
        def run():
            solver = SkeletonSolver(self.oracle, self.xy, angles, observations, tol=tol, finer=finer,
                                    workers=workers, batch=min(BLOCK, configured_batch_size()),
                                    checkpoint=self.checkpoint)
            solver.workers = admit_near_pairs(solver)
            return solver, solver.solve()
        try:
            solver, fields = run()
        except (Unsupported, np.linalg.LinAlgError) as exc:
            self.reason = '{}: {}'.format(type(exc).__name__, exc)
            return None
        likely, cautious = ([decibels(x*e.size, f) for e, f, x in zip(solver.error, fields, scale)]
                            for scale in ([e.factor for e in solver.error], [1]*len(fields)))
        bound = [float(e.bound/max(np.abs(f).max(), 1e-300)) for e, f in zip(solver.error, fields)]
        self.residuals, self.condition = solver.residual, solver.condition
        self.evidence.update(solver.stats, tolerance=tol, solves=self.evidence['solves']+1,
                             estimated_error_db=cautious, likely_error_db=likely, sampled_error_bound=bound)
        if not np.all(np.isfinite(fields)) or not np.all(np.isfinite(cautious)):
            self.reason = 'Non-finite fields.'
            return None
        self.stop = False
        worst, residual, limit = SAFETY*max(cautious), max(r.max() for r in self.residuals), residual_limit()
        if worst <= target() and residual <= limit:
            return fields
        self.reason = ('Estimated error {:.1e} dB (times {:g}; target {:g} dB) and sampled residual {:.1e} (limit {:g}) '
                       'at tolerance {:g}.').format(max(cautious), SAFETY, target(), residual, limit, tol)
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
        readmit()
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
        from ghost_backend.twod.solver import _record_dense_backend_event
        fields = self.shared.amplitudes(np.asarray(angles, float), observations)
        if fields is None:
            return None
        if diagnostics is not None and not max(self.shared.condition) <= condition_limit():
            self.shared.reason = 'Sampled condition number {:.1e} (limit {:g}).'.format(
                max(self.shared.condition), condition_limit())
            return None
        fields = fields[self.index]
        if diagnostics is not None:
            diagnostics.pop('condition_balance_blocks', None)
            diagnostics.update(condition_est=self.shared.condition[self.index], condition_label=label,
                               condition_method='equilibrated_1norm_sampled_unknowns',
                               linear_backward_error=self.evidence['elimination_error'],
                               linear_backward_error_limit=residual_limit(),
                               linear_backward_error_scope='eliminations, one random solution each')
        event = dict(unknowns=self.n, factorizations=1, rhs_batches=1, max_rhs_columns=len(angles),
                     compressed=self.evidence, preconditioners=[])
        if evidence is not None:
            evidence.append(event)
        _record_dense_backend_event(requested='cpu', used='cpu_skeleton', n=self.n, factorizations=1,
                                    rhs_columns=len(angles), compressed=event)
        return fields, self.shared.residuals[self.index]


def storage_model(mesh, infos, layout=None):
    """What the ranks depend on, from the mesh: per bisection level and cluster, the size of its relation.

    A cluster needs up to ``1.25 |k| L/pi`` functionals for a contour of length L
    in every medium that reaches beyond it (only the skin of a lossy medium
    counts), 20 per doubling of its panels for the near fields of its neighbours,
    and its sampled and a few near unknowns (``admit_near_pairs`` counts them once
    they are known). A region whose conductors need two impedance laws counts twice
    (``layout``: skeleton_functionals.two_laws). The last system is usually half
    as large; studies/relaxed_backends compares the two.
    """
    from ghost_backend.compressed.skeleton_functionals import two_laws
    nodes = np.array([node.xy for node in mesh.nodes], float)
    centre = np.array([nodes[list(e.node_ids)].mean(0) for e in mesh.elements])
    length = np.array([e.length for e in mesh.elements])
    media = {}
    for i, info in enumerate(infos):
        for region, k in ((info.plus_region, info.k_plus), (info.minus_region, info.k_minus)):
            if region >= 0 and k is not None:
                media.setdefault((region, complex(k)), []).append(i)
    member = np.zeros((len(media), len(length)))
    for row, elements in zip(member, media.values()):
        row[elements] = 1
    twice = np.ones(len(media))
    if layout is not None:
        ids = np.asarray([e.node_ids for e in mesh.elements], int)
        for region, faces in layout['region_ifaces'].items():
            faces = [layout['ifaces'][i] for i in faces]
            if any(min(f['r_m'], f['r_p']) < 0 and two_laws(f, ids) for f in faces):
                twice[[key[0] == region for key in media]] = 2
    k = np.array([key[1] for key in media])
    skin = 40/np.maximum(np.abs(k.imag), 1e-12)
    levels, clusters = [], [np.arange(len(length))]
    while len(clusters) < 1024 and max(map(len, clusters)) > 64:
        halves = []
        for c in clusters:
            by = c[np.argsort(centre[c, np.argmax(np.ptp(centre[c], axis=0))])] if len(c) > 1 else c
            halves += [by[:len(by)//2], by[len(by)//2:]]
        clusters = halves
        sizes = [(twice*(member[:, c].sum(1) < member.sum(1))) @ (
            1.25*np.abs(k)/np.pi*np.minimum(member[:, c] @ length[c], skin)
            + 20*np.log2(1+member[:, c].sum(1)))+40+64/len(clusters) for c in clusters]
        levels.append(np.add(sizes[::2], sizes[1::2]).max())     # the largest pair to be joined
    return dict(joined=[int(x) for x in levels] or [2*len(length)], media=int(twice.sum()))


def room(ledger):
    """Bytes that admission will grant now to a plan with the interpreter's ``BASELINE`` in it.

    The reservation of the request, or less where the memory of the machine is
    short: this process may have grown since the reservation was made.
    """
    from ghost_backend.twod.solver import _solve_memory_limit_gb
    if ledger is None:
        return int(_solve_memory_limit_gb()*1024**3)
    plan, ledger.plan = ledger.plan, dict(process_baseline_bytes=BASELINE)
    try:
        return int(min(ledger.stable(), ledger.limit())*1024**3)
    finally:
        ledger.plan = plan


def forecast(n, d, count, batch, threads, resources, reservation=math.inf):
    """Memory plan of a skeleton solve with as many threads as fit the ``reservation`` (bytes), at least one.

    ``readmit`` prices the default operator if it takes over.
    """
    from ghost_backend.compressed.memory import MIB, retained_overhead
    joined = np.array(resources['skeleton_storage']['joined'], float)
    overhead, block = retained_overhead(n, count, resources), min(BLOCK, batch, count)
    for workers in range(max(1, int(threads)), 0, -1):
        # The last system with a few arrays of right-hand sides, or one merge per thread
        # with the path below it. A leaf takes tens of MiB, more with several unknowns per node.
        at_once = np.minimum(workers, 2.**np.arange(len(joined)))
        work = max(16*(5.2*joined[0]+5*block+2*64)*joined[0],
                   (at_once[1:]*16*6*joined[1:]**2).max(initial=0) if workers > 1 else 0)
        peak = int(math.ceil(overhead+work+workers*(32+16*(d/n)**2)*MIB))
        if peak <= reservation:
            break
    phases = dict.fromkeys(('assembly', 'factorization', 'solve'), peak)
    return dict(model=MODEL, peak_bytes=peak, system_dofs=int(d), phase_bytes=phases,
                nonstorage_phase_bytes=dict(phases), process_baseline_bytes=BASELINE, process_geometry_bytes=int(overhead),
                operator_bytes=0, operator_allowance_bytes=0, resident_operator_bytes=0, temporary_disk_bytes=0,
                final_system=int(joined[0]), workers=workers, storage_fits=True, sampled=False, samples=0,
                storage_policy='no_operator_storage')


def admit_near_pairs(solver):
    """Threads that fit now that the near unknowns of every cluster are known.

    Hundreds of tiny panels within one ordinary panel length keep each other as
    ports. ``storage_model`` cannot foresee that; it is refused here if there is
    no room, before anything is assembled.
    """
    from ghost_backend.compressed.skeleton_functionals import Unsupported
    from ghost_backend.execution.cpu import current_state
    from ghost_backend.execution.memory_budget import current, record_plan
    ledger, state = current(), current_state()
    resources = getattr(state, 'current_resources', None) or {}
    plan = (ledger.plan if ledger is not None else None) or {}
    if plan.get('model') != MODEL or not resources.get('skeleton_storage'):
        return solver.workers
    near, kept = solver.near_load()
    model = list(resources['skeleton_storage']['joined'])
    count = max(len(model), len(near))
    model += [model[-1]]*(count-len(model)); near += [0]*(count-len(near))
    resources = dict(resources, skeleton_storage=dict(joined=[a+max(b-FORESEEN, 0) for a, b in zip(model, near)]))
    limit = room(ledger)
    new = forecast(resources['nodes'], resources['system_dofs'], max(1, getattr(state, 'n_rhs', 256)), solver.batch,
                   solver.workers, resources, limit-kept)
    new['peak_bytes'] += kept
    if new['peak_bytes'] > max(limit, plan['peak_bytes']):
        raise Unsupported('{} unknowns beside each other need {:.2f} GiB; {:.2f} GiB are available'.format(
            near[0], new['peak_bytes']/1024**3, limit/1024**3))
    if new['peak_bytes'] > plan['peak_bytes']:
        new['phase_bytes'] = dict.fromkeys(new['phase_bytes'], new['peak_bytes'])
        new['nonstorage_phase_bytes'] = dict(new['phase_bytes'])
        record_plan(new)
        state.memory_estimates.append(new)
    return new['workers']


def readmit():
    """Admit the default operator in place of the skeleton solver before it is built, with fewer angles at a time if need be."""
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
    ledger.require(peak, 'The default operator in place of the skeleton solver')


def operators(oracle, xy, checkpoint):
    """(operator or pair, None), or (None, reason) when the equation is not supported."""
    from ghost_backend.compressed.skeleton_functionals import Unsupported
    sources = getattr(oracle, 'oracles', None)
    if not selected() or any(getattr(s, 'skeleton_rejected', False) for s in sources or [oracle]):
        return None, None
    if declined():
        for source in sources or [oracle]:
            source.skeleton_rejected, source.skeleton_reason = True, declined()
        return None, declined()
    try:
        shared = SharedSolve(oracle, xy, checkpoint)
    except Unsupported as exc:
        for source in sources or [oracle]:
            source.skeleton_rejected, source.skeleton_reason = True, str(exc)
        readmit()
        return None, 'Skeleton solver: {}'.format(exc)
    made = [SkeletonOperator(shared, i) for i in range(len(shared.sources))]
    return (tuple(made) if sources else made[0]), None
