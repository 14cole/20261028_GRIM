"""Opt-in use of the skeleton solver by the 2-D field path.

``GHOST_COMPRESSED_FORMAT=skeleton`` with the ``compressed`` factorization makes
``runtime.hierarchical`` return a ``SkeletonOperator`` (one per polarization)
in place of an H-matrix. It holds no coefficients: ``twod.fields`` asks it for
amplitudes directly, and the first request solves both polarizations. A
request it cannot serve (densities, adaptive meshing) builds the default
operator instead, and so does an equation without a separated description.
Defaults are unchanged.

``GHOST_SKELETON_TOLERANCE`` (1e-9) is the relative interpolation tolerance.
The solver estimates its own field error from a sample of true coefficients.
A solve is accepted if ``SAFETY`` times that is below ``GHOST_SKELETON_TARGET_DB``
(1e-4 dB, for fields within 60 dB of the peak) and its sampled residual passes
the default quality gate. Otherwise it is repeated with a tolerance 100 times
smaller and more Gauss points, and the default operator takes over if 1e-11
does not suffice either; the operator's evidence then says why.
"""
import math
import numpy as np
from ghost_backend.execution.options import environment_value


SAFETY = 2.         # the estimate is a sample: see the study for its spread
RESIDUAL = 5e-7     # half the default limit of the quality gate (residual_norm_max)
TIGHTEST = 1e-11
MODEL = 'skeleton_v1'       # of the memory plan


def selected():
    value = environment_value('GHOST_COMPRESSED_FORMAT', 'hmatrix').strip().lower()
    if value not in ('', 'hmatrix', 'skeleton'):
        raise ValueError('GHOST_COMPRESSED_FORMAT must be hmatrix or skeleton.')
    return value == 'skeleton'


def expected(oracle):
    """The skeleton solver is selected and has not refused this coefficient source."""
    return selected() and not getattr(oracle, 'skeleton_rejected', False)


def tolerance():
    value = float(environment_value('GHOST_SKELETON_TOLERANCE', '1e-9'))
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
        self.reason = ''
        self.evidence = dict(operator='skeleton', tolerance=tolerance(), solves=0)

    def amplitudes(self, angles, observations):
        """Fields [polarization, angle(, receiver)], or None if they miss the target (``reason``)."""
        key = (angles.tobytes(), None if observations is None else observations.tobytes())
        if key != self.key:
            self.key, self.fields = key, None
            tol, finer = tolerance(), 0
            while self.fields is None:
                self.fields = self._attempt(angles, observations, tol, finer)
                if tol <= TIGHTEST or self.stop:
                    break
                tol, finer = max(tol/100, TIGHTEST), 2
        return self.fields

    def _attempt(self, angles, observations, tol, finer):
        from ghost_backend.compressed.skeleton import SkeletonSolver
        from ghost_backend.compressed.skeleton_functionals import Unsupported
        from ghost_backend.execution.metrics import timed_stage
        from ghost_backend.twod.operators import get_assembly_threads
        self.stop = True

        @timed_stage('skeleton_solve')
        def run():
            solver = SkeletonSolver(self.oracle, self.xy, angles, observations, tol=tol, finer=finer,
                                    workers=get_assembly_threads(), checkpoint=self.checkpoint)
            return solver, solver.solve()
        try:
            solver, fields = run()
        except (Unsupported, np.linalg.LinAlgError) as exc:
            self.reason = '{}: {}'.format(type(exc).__name__, exc)
            return None
        likely, cautious = ([decibels(e[i], f) for e, f in zip(solver.error, fields)] for i in (0, 1))
        bound = [float(e[2].max()/max(np.abs(f).max(), 1e-300)) for e, f in zip(solver.error, fields)]
        self.residuals, self.condition = solver.residual, solver.condition
        self.evidence.update(solver.stats, tolerance=tol, solves=self.evidence['solves']+1,
                             estimated_error_db=cautious, likely_error_db=likely, sampled_error_bound=bound)
        if not np.all(np.isfinite(fields)) or not np.all(np.isfinite(cautious)):
            self.reason = 'Non-finite fields.'
            return None
        self.stop = False
        worst, residual = SAFETY*max(cautious), max(r.max() for r in self.residuals)
        if worst <= target() and residual <= RESIDUAL:
            return fields
        self.reason = ('Estimated error {:.1e} dB (times {:g}; target {:g} dB) and sampled residual {:.1e} (limit {:g}) '
                       'at tolerance {:g}.').format(max(cautious), SAFETY, target(), residual, RESIDUAL, tol)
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
        source = self.shared.sources[self.index]
        source.skeleton_rejected, source.skeleton_reason = True, self.shared.reason or 'Densities were requested.'
        readmit()
        operator = runtime.build(source, self.shared.xy)
        if self.evidence['solves']:
            operator.evidence['skeleton_attempt'] = dict(self.evidence)
        return operator

    def direct_fields(self, angles, observations, evidence, diagnostics=None, label=''):
        """(amplitudes, relative residuals), or None when the error target is out of reach."""
        from ghost_backend.twod.solver import _record_dense_backend_event
        fields = self.shared.amplitudes(np.asarray(angles, float), observations)
        if fields is None:
            return None
        fields = fields[self.index]
        if diagnostics is not None:
            diagnostics.pop('condition_balance_blocks', None)
            diagnostics.update(condition_est=self.shared.condition[self.index], condition_label=label,
                               condition_method='equilibrated_1norm_sampled_unknowns',
                               linear_backward_error=self.evidence['elimination_error'],
                               linear_backward_error_limit=RESIDUAL,
                               linear_backward_error_scope='eliminations, one random solution each')
        event = dict(unknowns=self.n, factorizations=1, rhs_batches=1, max_rhs_columns=len(angles),
                     compressed=self.evidence, preconditioners=[])
        if evidence is not None:
            evidence.append(event)
        _record_dense_backend_event(requested='cpu', used='cpu_skeleton', n=self.n, factorizations=1,
                                    rhs_columns=len(angles), compressed=event)
        return fields, self.shared.residuals[self.index]


def storage_model(mesh, infos):
    """What the ranks depend on, from the mesh: per bisection level and cluster, the size of its relation.

    A cluster needs up to ``1.25 |k| L/pi`` functionals per medium for a contour of
    length L (only the skin of a lossy medium counts), 20 per doubling of its
    panels for the near fields of its neighbours, and its sampled and near
    unknowns. That covers the last system of every case in the study, which
    is often half as large, and nine of ten smaller ones.
    """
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
    k = np.array([key[1] for key in media])
    skin = 40/np.maximum(np.abs(k.imag), 1e-12)
    levels, clusters = [], [np.arange(len(length))]
    while len(clusters) < 1024 and max(map(len, clusters)) > 64:
        halves = []
        for c in clusters:
            by = c[np.argsort(centre[c, np.argmax(np.ptp(centre[c], axis=0))])] if len(c) > 1 else c
            halves += [by[:len(by)//2], by[len(by)//2:]]
        clusters = halves
        sizes = [np.sum(1.25*np.abs(k)/np.pi*np.minimum(member[:, c] @ length[c], skin)
                        + 20*np.log2(1+member[:, c].sum(1)))+40+64/len(clusters) for c in clusters]
        levels.append(np.add(sizes[::2], sizes[1::2]).max())     # the largest pair to be joined
    return dict(joined=[int(x) for x in levels] or [2*len(length)], media=len(k))


def forecast(n, d, count, threads, resources):
    """Memory plan of a skeleton solve; ``readmit`` prices the default operator if it takes over."""
    from ghost_backend.compressed.memory import MIB, retained_overhead
    joined = np.array(resources['skeleton_storage']['joined'], float)
    threads = max(1, int(threads))
    # The last system and its right-hand sides, or one merge per thread with the path below it.
    # A leaf takes tens of MiB, more with several unknowns per node.
    at_once = np.minimum(threads, 2.**np.arange(len(joined)))
    work = max(16*(4.5*joined[0]+count+64)*joined[0], (at_once[1:]*16*6*joined[1:]**2).max(initial=0) if threads > 1 else 0)
    overhead = retained_overhead(n, count, resources)
    peak = int(math.ceil(overhead+work+threads*(32+16*(d/n)**2)*MIB))
    phases = dict.fromkeys(('assembly', 'factorization', 'solve'), peak)
    return dict(model=MODEL, peak_bytes=peak, system_dofs=int(d), phase_bytes=phases,
                nonstorage_phase_bytes=dict(phases), process_geometry_bytes=int(overhead),
                operator_bytes=0, operator_allowance_bytes=0, resident_operator_bytes=0, temporary_disk_bytes=0,
                final_system=int(joined[0]), storage_fits=True, sampled=False, samples=0,
                storage_policy='no_operator_storage')


def readmit():
    """Admit the default operator in place of the skeleton solver before it is built."""
    from ghost_backend.compressed.runtime import planned_forecast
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
    plan = planned_forecast(resources['nodes'], resources['system_dofs'], count, min(configured_batch_size(), count),
                            get_assembly_threads(), resources)
    record_plan(plan)
    state.memory_estimates.append(plan)
    ledger.require(plan['peak_bytes']/1024**3, 'The default operator in place of the skeleton solver')


def operators(oracle, xy, checkpoint):
    """(operator or pair, None), or (None, reason) when the equation is not supported."""
    from ghost_backend.compressed.skeleton_functionals import Unsupported
    sources = getattr(oracle, 'oracles', None)
    if not all(expected(s) for s in sources or [oracle]):
        return None, None
    try:
        shared = SharedSolve(oracle, xy, checkpoint)
    except Unsupported as exc:
        for source in sources or [oracle]:
            source.skeleton_rejected, source.skeleton_reason = True, str(exc)
        readmit()
        return None, 'Skeleton solver: {}'.format(exc)
    made = [SkeletonOperator(shared, i) for i in range(len(shared.sources))]
    return (tuple(made) if sources else made[0]), None
