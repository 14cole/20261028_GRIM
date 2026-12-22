"""Opt-in use of the skeleton solver by the 2-D field path.

``GHOST_COMPRESSED_FORMAT=skeleton`` with the ``compressed`` factorization makes
``runtime.hierarchical`` return a ``SkeletonOperator`` (one per polarization)
in place of an H-matrix. It holds no coefficients: ``twod.fields`` asks it for
amplitudes directly, and the first request solves both polarizations. A
request it cannot serve (densities, condition estimates, adaptive meshing)
builds the default operator instead, and so does an equation without a
separated description. Defaults are unchanged.

``GHOST_SKELETON_TOLERANCE`` (1e-8) is the relative interpolation tolerance.
The solver estimates its own field error from a sample of true coefficients.
Unless ``SAFETY`` times that is below ``GHOST_SKELETON_TARGET_DB`` (1e-4 dB, for
fields within 60 dB of the peak) the solve is repeated with a tolerance 30
times smaller, and the default operator takes over if 1e-11 does not reach the
target either.
"""
import math
import numpy as np
from ghost_backend.execution.options import environment_value


SAFETY = 3.         # the estimate is a sample: right on average, within this factor in the study


def selected():
    value = environment_value('GHOST_COMPRESSED_FORMAT', 'hmatrix').strip().lower()
    if value not in ('', 'hmatrix', 'skeleton'):
        raise ValueError('GHOST_COMPRESSED_FORMAT must be hmatrix or skeleton.')
    return value == 'skeleton'


def tolerance():
    value = float(environment_value('GHOST_SKELETON_TOLERANCE', '1e-8'))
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
        from ghost_backend.compressed.skeleton_functionals import media_of
        self.oracle, self.xy, self.checkpoint = oracle, np.asarray(xy, float), checkpoint
        self.sources = list(getattr(oracle, 'oracles', [oracle]))
        for source in self.sources:
            media_of(source)            # Unsupported is raised here, before anything is built
        self.key = self.fields = None
        self.evidence = dict(operator='skeleton', tolerance=tolerance(), solves=0)

    def amplitudes(self, angles, observations):
        key = (angles.tobytes(), None if observations is None else observations.tobytes())
        if key != self.key:
            from ghost_backend.compressed.skeleton import SkeletonSolver
            from ghost_backend.twod.operators import get_assembly_threads
            self.key = self.fields = None
            tol, limit = tolerance(), target()/SAFETY
            while True:
                solver = SkeletonSolver(self.oracle, self.xy, angles, observations, tol=tol,
                                        workers=get_assembly_threads(), checkpoint=self.checkpoint)
                fields = solver.solve()
                estimate, cautious = ([decibels(e[i], f) for e, f in zip(solver.error, fields)] for i in (0, 1))
                bound = [float(e[2].max()/max(np.abs(f).max(), 1e-300)) for e, f in zip(solver.error, fields)]
                self.evidence.update(solver.stats, tolerance=tol, solves=self.evidence['solves']+1,
                                     estimated_error_db=estimate, cautious_error_db=cautious,
                                     sampled_error_bound=bound)
                if max(estimate) <= limit or tol <= 1e-11 or not np.all(np.isfinite(fields)):
                    break
                tol = max(tol/30, 1e-11)
            self.residuals, self.key = solver.residual, key
            self.fields = fields if max(estimate) <= limit else None        # NaN fails too
        return self.fields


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
        """The default compressed operator of this polarization."""
        from ghost_backend.compressed import runtime
        source = self.shared.sources[self.index]
        source.skeleton_rejected = True
        return runtime.build(source, self.shared.xy)

    def direct_fields(self, angles, observations, evidence):
        """(amplitudes, relative residuals), or None when the error target is out of reach."""
        from ghost_backend.twod.solver import _record_dense_backend_event
        fields = self.shared.amplitudes(np.asarray(angles, float), observations)
        if fields is None:
            return None
        fields = fields[self.index]
        event = dict(unknowns=self.n, factorizations=1, rhs_batches=1, max_rhs_columns=len(angles),
                     compressed=self.evidence, preconditioners=[])
        if evidence is not None:
            evidence.append(event)
        _record_dense_backend_event(requested='cpu', used='cpu_skeleton', n=self.n, factorizations=1,
                                    rhs_columns=len(angles), compressed=event)
        return fields, self.shared.residuals[self.index]


def operators(oracle, xy, checkpoint):
    """(operator or pair, None), or (None, reason) when the equation is not supported."""
    from ghost_backend.compressed.skeleton_functionals import Unsupported
    sources = getattr(oracle, 'oracles', None)
    if any(getattr(s, 'skeleton_rejected', False) for s in sources or [oracle]):
        return None, None
    try:
        shared = SharedSolve(oracle, xy, checkpoint)
    except Unsupported as exc:
        for source in sources or [oracle]:
            source.skeleton_rejected = True
        return None, 'Skeleton solver: {}'.format(exc)
    made = [SkeletonOperator(shared, i) for i in range(len(shared.sources))]
    return (tuple(made) if sources else made[0]), None
