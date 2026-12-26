"""Measure restarted GMRES and the cost of regenerating matrix entries.

This experiment observes one physical right-hand side during a standard
checked solve. It cannot replace the production solution or its diagnostics.
Use --stream to measure an exact tiled product, or --stream-solve to also
run GMRES without a retained operator (potentially very expensive).
"""
import argparse
import json
import os
from pathlib import Path
import sys
from time import perf_counter
from unittest.mock import patch
import warnings

import numpy as np
from scipy.linalg import LinAlgWarning, lu_factor, lu_solve
from scipy.sparse.linalg import LinearOperator, gmres

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ghost_backend.execution.options import execution_scope
from ghost_backend.linalg import sweep
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from scripts.benchmark_twod_asymmetric import geometry


class StreamedProduct:
    """Physical coefficients, bounded square queries, no full matrix cache."""

    def __init__(self, oracle, order, checkpoint, width=512):
        if not 1 <= width <= 512:
            raise ValueError('Invalid tile width')
        self.oracle, self.checkpoint = oracle, checkpoint
        self.blocks = [order[i:i+width] for i in range(0, len(order), width)]
        self.calls = 0
        self.max_tile_bytes = 0
        self.dropped_bound = 0.

    def __call__(self, x):
        self.calls += 1
        result = np.zeros_like(x, dtype=complex)
        for rows in self.blocks:
            for cols in self.blocks:
                self.checkpoint()
                a, tail = self.oracle.get_with_error(rows, cols)
                if not np.isfinite(a).all() or not np.isfinite(tail).all() or np.any(tail < 0):
                    raise ValueError('Invalid streamed coefficients.')
                self.max_tile_bytes = max(self.max_tile_bytes, a.nbytes + tail.nbytes)
                self.dropped_bound = max(self.dropped_bound, float(tail.max()))
                result[rows] += a @ x[cols]
                del a, tail
        return result


def block_jacobi(operator):
    """Use only diagonal leaf blocks, evaluated independently of the H inverse."""
    tree = operator.tree
    blocks = []
    with warnings.catch_warnings():
        warnings.simplefilter('error', LinAlgWarning)
        for k in np.flatnonzero(tree.left < 0):
            operator.checkpoint()
            ids = operator.order[tree.start[k]:tree.stop[k]]
            a, _ = operator.oracle.get_with_error(ids, ids)
            blocks.append((ids, lu_factor(a)))

    def apply(x):
        y = np.empty_like(x, dtype=complex)
        for ids, factor in blocks:
            y[ids] = lu_solve(factor, x[ids])
        return y

    size = sum(lu.nbytes+piv.nbytes for _, (lu, piv) in blocks)
    return LinearOperator(operator.shape, matvec=apply, dtype=complex), size


def measure(product, preconditioner, b, reference, norm, steps):
    """One RHS with a true residual test and a strict inner iteration cap."""
    residuals = []
    start = perf_counter()
    matrix = LinearOperator(preconditioner.shape, matvec=product, dtype=complex)
    x, status = gmres(matrix, b, M=preconditioner, restart=min(20, steps), maxiter=steps,
                      rtol=1e-12, atol=0., callback=residuals.append, callback_type='legacy')
    elapsed = perf_counter()-start
    residual = b-product(x)
    error = np.max(abs(residual))/(norm*np.max(abs(x))+np.max(abs(b)))
    return dict(seconds=elapsed, iterations=len(residuals), status=int(status),
                backward_error=float(error), converged=bool(status == 0 and error <= 1e-12),
                relative_solution_l2=float(np.linalg.norm(x-reference)/np.linalg.norm(reference)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', choices=['step', 'trap', 'foil', 'foil2', 'large', 'small'])
    parser.add_argument('--stream', action='store_true')
    parser.add_argument('--stream-solve', action='store_true')
    parser.add_argument('--steps', type=int, default=60)
    args = parser.parse_args()
    if args.steps < 1:
        parser.error('--steps must be positive')
    case = {'small': 'step', 'large': 'foil2'}.get(args.case, args.case)
    snapshot, directory, frequency, units = geometry(case)
    frequency = {'small': 15., 'large': 2.}.get(args.case, frequency)
    result = dict(case=args.case, frequency_ghz=frequency)
    original = sweep.solve

    def probe(factor, rhs, *a, **kw):
        start = perf_counter()
        solution = original(factor, rhs, *a, **kw)
        if 'unknowns' in result:
            return solution
        result['checked_rhs_seconds'] = perf_counter()-start
        h, b, x = factor.a, rhs[:, 0], solution[:, 0]
        result.update(unknowns=h.n, operator_bytes=h.bytes, inverse_bytes=factor.factor.bytes)
        start = perf_counter()
        preconditioner, size = block_jacobi(h)
        result.update(preconditioner_seconds=perf_counter()-start, preconditioner_bytes=size)
        norm = float(h.row_norm.max())
        result['retained_gmres'] = measure(h.matmul, preconditioner, b, x, norm, args.steps)
        if args.stream or args.stream_solve:
            stream = StreamedProduct(h.oracle, h.order, h.checkpoint, min(512, h.n//2))
            start = perf_counter()
            y = stream(x)
            result['streamed_product_seconds'] = perf_counter()-start
            result['streamed_backward_error'] = float(
                np.max(abs(b-y))/(norm*np.max(abs(x))+np.max(abs(b))))
            if args.stream_solve:
                result['streamed_gmres'] = measure(stream, preconditioner, b, x, norm, args.steps)
            result.update(streamed_products=stream.calls, max_tile_bytes=stream.max_tile_bytes,
                          max_dropped_entry_bound=stream.dropped_bound)
        return solution

    options = dict(basis_order=1, mesh_strategy='global', factorization='compressed',
                   assembly_threads=1, blas_threads=1, rhs_compression='off')
    env = dict(GHOST_2D_MIRROR_LU='0', GHOST_2D_FMM='0', GHOST_HMATRIX_MIN_UNKNOWNS='1')
    with patch.dict(os.environ, env), execution_scope(options, limit_blas=True), patch.object(sweep, 'solve', probe):
        checked = solve_monostatic_rcs_2d(snapshot, [frequency], [35.], material_base_dir=directory,
                                          geometry_units=units, compute_condition_number=True)
    meta = checked['metadata']
    if meta['linear_backend'] != 'cpu_hmatrix' or not meta['quality_gate']['passed']:
        raise RuntimeError('Checked reference failed or did not use the hierarchical backend.')
    result['reference_quality_passed'] = True
    print(json.dumps(result, allow_nan=False, indent=2))


if __name__ == '__main__':
    main()
