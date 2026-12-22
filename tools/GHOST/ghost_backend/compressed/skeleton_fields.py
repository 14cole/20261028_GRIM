"""Opt-in use of the skeleton solver by the 2-D field path.

``GHOST_COMPRESSED_FORMAT=skeleton`` with the ``compressed`` factorization makes
``runtime.hierarchical`` return a ``SkeletonOperator`` (one per polarization)
in place of an H-matrix. It holds no coefficients: ``twod.fields`` asks it for
amplitudes directly, and the first request solves both polarizations. A
request it cannot serve (densities, condition estimates, adaptive meshing)
builds the default operator instead, and so does an equation without a
separated description. Defaults are unchanged.
"""
import math
import numpy as np
from ghost_backend.execution.options import environment_value


def selected():
    value = environment_value('GHOST_COMPRESSED_FORMAT', 'hmatrix').strip().lower()
    if value not in ('', 'hmatrix', 'skeleton'):
        raise ValueError('GHOST_COMPRESSED_FORMAT must be hmatrix or skeleton.')
    return value == 'skeleton'


def tolerance():
    value = float(environment_value('GHOST_SKELETON_TOLERANCE', '1e-7'))
    if not (math.isfinite(value) and 1e-12 <= value <= 1e-3):
        raise ValueError('GHOST_SKELETON_TOLERANCE must lie between 1e-12 and 1e-3.')
    return value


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
            solver = SkeletonSolver(self.oracle, self.xy, angles, tol=self.evidence['tolerance'],
                                    workers=get_assembly_threads(), checkpoint=self.checkpoint)
            self.fields = solver.solve(observations)
            self.key = key
            self.evidence.update(solver.stats, solves=self.evidence['solves']+1)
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

    def direct_fields(self, angles, observations, diagnostics, label, evidence):
        from ghost_backend.twod.solver import _record_dense_backend_event
        fields = self.shared.amplitudes(np.asarray(angles, float), observations)[self.index]
        if not np.all(np.isfinite(fields)):
            raise ArithmeticError('Skeleton solve of the {} produced nonfinite fields.'.format(label))
        event = dict(unknowns=self.n, factorizations=1, rhs_batches=1, max_rhs_columns=len(angles),
                     compressed=self.evidence, preconditioners=[])
        if evidence is not None:
            evidence.append(event)
        _record_dense_backend_event(requested='cpu', used='cpu_skeleton', n=self.n, factorizations=1,
                                    rhs_columns=len(angles), compressed=event)
        return fields, np.zeros(len(angles))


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
