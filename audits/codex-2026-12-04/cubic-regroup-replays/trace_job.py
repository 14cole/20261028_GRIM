"""Observe one complete, unmodified Claude cert.py job in a fresh process.

Usage: python trace_job.py TRACE.jsonl /path/to/cert.py ROOT GEO FREQ OUT [cert.py options]
"""
import hashlib
import json
from pathlib import Path
import runpy
import sys
import time


def install(product, trace):
    sys.path.insert(0, str(product / "tools/GHOST"))
    sys.path.insert(0, str(product))
    import numpy as np
    from ghost_backend.compressed import hmatrix as hm
    from ghost_backend.compressed.factor import CompressedFactor
    from ghost_backend.compressed.hmatrix_factor import HMatrixFactor

    clock = time.monotonic()

    def record(kind, **data):
        print(json.dumps(dict(kind=kind, elapsed=time.monotonic() - clock, **data), default=str),
              file=trace, flush=True)

    def digest(values):
        if values is None:
            return None
        values = np.asarray(values)
        # Store size/strides as well as bytes. Native C- or F-contiguous arrays
        # can be read without copying; do not allocate a copy of a large matrix.
        if not (values.flags.c_contiguous or values.flags.f_contiguous):
            return dict(shape=values.shape, strides=values.strides, sha=None)
        native = values.ravel(order='K')
        return dict(shape=values.shape, strides=values.strides,
                    sha=hashlib.sha256(memoryview(native).cast('B')).hexdigest()[:24])

    def identity(operator):
        return dict(unknowns=operator.n, polarization=getattr(operator.oracle, 'pol', None),
                    order=digest(operator.order))

    def context(factor):
        return dict(**identity(factor.a), tolerance=getattr(factor, 'tolerance', None),
                    phase=getattr(factor, '_solve_phase', None),
                    rhs_batches=factor.event.get('rhs_batches', 0))

    original_evidence = hm.HMatrixOperator._evidence

    def evidence(operator, *args, **kwargs):
        result = original_evidence(operator, *args, **kwargs)
        record('assembled', **identity(operator), coordinates=digest(operator.coordinates),
               sampled_rows=digest(operator.sample_rows), sampled_values=digest(operator.sample_values))
        return result

    original_build = HMatrixFactor._build

    def build(factor, requested):
        record('build_requested', **context(factor), requested=requested, budget_bytes=factor.budget)
        try:
            result = original_build(factor, requested)
        except Exception as exc:
            record('build_refused', **context(factor), reason=str(exc))
            raise
        inverse = factor.factor
        root_lu = getattr(inverse.root, 'lu', None)
        record('build_completed', **context(factor), inverse_bytes=inverse.bytes,
               max_rank=inverse.evidence.get('max_rank'), leaf_count=inverse.evidence.get('leaves'),
               root_lu=digest(root_lu[0]) if root_lu is not None else None)
        return result

    original_fresh = CompressedFactor._fresh_build

    def fresh(factor, *args, **kwargs):
        try:
            return original_fresh(factor, *args, **kwargs)
        finally:
            if isinstance(factor, HMatrixFactor):
                detail = {k: factor.event.get(k) for k in
                          ('preconditioner_hint', 'coarse_rejection', 'compact_preconditioner')}
                record('fresh_inverse', **context(factor), detail=detail)

    original_upgrade = CompressedFactor._upgrade_preconditioner

    def upgrade(factor):
        previous = factor.event.get('preconditioner_upgrade')
        result = original_upgrade(factor)
        entry = factor.event.get('preconditioner_upgrade')
        if isinstance(factor, HMatrixFactor) and entry is not previous and entry is not None:
            record('upgrade_decision', **context(factor), storage_budget_bytes=factor.budget,
                   decision=entry, returned=bool(result))
        return result

    original_errors = HMatrixFactor._backward_errors

    def errors(factor, x, rhs, residual, trans):
        result = original_errors(factor, x, rhs, residual, trans)
        if getattr(factor, '_solve_phase', None) == 'condition_probe' and factor.event.get('rhs_batches', 0) == 0:
            record('condition_residual', **context(factor), trans=trans, worst=float(np.max(result[0])),
                   rhs=digest(rhs), iterate=digest(x), residual=digest(residual))
        return result

    original_gmres = CompressedFactor._gmres

    def gmres(factor, rhs, x, trans):
        watching = isinstance(factor, HMatrixFactor) and getattr(factor, '_solve_phase', None) == 'condition_probe'
        if watching:
            record('condition_gmres_enter', **context(factor), trans=trans,
                   rhs=digest(rhs), iterate=digest(x))
        try:
            return original_gmres(factor, rhs, x, trans)
        except Exception as exc:
            if watching:
                record('condition_gmres_refused', **context(factor), trans=trans, reason=str(exc))
            raise

    hm.HMatrixOperator._evidence = evidence
    HMatrixFactor._build = build
    CompressedFactor._fresh_build = fresh
    CompressedFactor._upgrade_preconditioner = upgrade
    HMatrixFactor._backward_errors = errors
    CompressedFactor._gmres = gmres


if __name__ == '__main__':
    if len(sys.argv) < 7:
        raise SystemExit(__doc__)
    output, script, product, *arguments = sys.argv[1:]
    output, script, product = Path(output), Path(script).resolve(), Path(product).resolve()
    with output.open('x') as stream:
        install(product, stream)
        sys.path.insert(0, str(script.parent))
        sys.argv = [str(script), str(product), *arguments]
        runpy.run_path(str(script), run_name='__main__')
