"""Construction-only probe, fixed first adaptive mesh and production retained blocks."""
import argparse
import json
import platform
import resource
import time
from pathlib import Path

import numpy as np
import scipy
from scipy.linalg import get_lapack_funcs
from threadpoolctl import threadpool_limits

from ghost_backend.compressed.hmatrix_factor import HMatrixFactor
from ghost_backend.execution import options
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.twod import solver, adaptive_geometry

class Measured(BaseException):
    pass


def condition(block):
    norm = np.linalg.norm(block, 1)
    factor, estimate = get_lapack_funcs(('getrf', 'gecon'), (block,))
    lu, piv, info = factor(block, overwrite_a=True)
    assert info >= 0
    if info > 0:
        return dict(norm1=float(norm), singular_pivot=int(info))
    rcond, info = estimate(lu, norm)
    assert info == 0
    return dict(norm1=float(norm), rcond1=float(rcond))


def inspect(factor, tolerance):
    op = factor.a
    n = op.n
    rows, cols, _ = op.equilibrate()
    if factor.diagnostics.get('condition_balance_blocks') is not None:
        rows, cols, _ = op.balanced_scaling(rows, cols, factor.diagnostics['condition_balance_blocks'])
        rec['regional_balance'] = True
    rec.update(n=int(n), oracle=type(op.oracle).__name__, oracle_kind=getattr(op.oracle, 'kind', None),
               label=str(factor.label), seconds_to_operator=time.monotonic()-start)
    i = np.arange(n)
    subsets = {'left': i[:n//2], 'right': i[n//2:], 'left_left': i[:n//4],
               'left_right': i[n//4:n//2]}
    # Exchange the second and third quadrant. This only tests the consequences of
    # changing the split on the same retained operator, not a complete solver.
    subsets['outer_quarters'] = np.r_[i[:n//4], i[3*n//4:]]
    with threadpool_limits(limits=4, user_api='blas'):
        for name, ids in subsets.items():
            before = time.monotonic()
            block = np.empty((len(ids), len(ids)), dtype=complex, order='F')
            for k in range(0, len(ids), 96):
                block[:, k:k+96] = op._get_positions(ids, ids[k:k+96])
            samples = dict(stage=name, size=len(ids))
            if name == 'left_left':
                s = np.linalg.svd(block, compute_uv=False)
                samples.update(raw_cond2=float(s[0]/s[-1]), sigma_min=float(s[-1]), sigma_max=float(s[0]))
            ids_original = op.order[ids]
            scaled = block.copy(order='F')
            for k in range(0, len(ids), 96):
                scaled[:, k:k+96] /= rows[ids_original, None]
                scaled[:, k:k+96] /= cols[ids_original[k:k+96]][None, :]
            samples['raw'] = condition(block)
            del block
            samples['scaled'] = condition(scaled)
            del scaled
            samples['seconds'] = time.monotonic()-before
            rec['subblocks'].append(samples)
            Path(args.out).write_text(json.dumps(rec, indent=2))
            print(name, samples, flush=True)
    raise Measured()


p = argparse.ArgumentParser()
p.add_argument('geo', type=Path)
p.add_argument('freq', type=float)
p.add_argument('degree', type=int)
p.add_argument('out')
args = p.parse_args()
start = time.monotonic()
rec = dict(geometry=args.geo.name, degree=args.degree, GHz=args.freq, numpy=np.__version__,
           scipy=scipy.__version__, platform=platform.platform(), subblocks=[])
snap = build_geometry_snapshot(*parse_geometry(args.geo.read_text()))
snap['_2d_hp_coarsening'] = adaptive_geometry.initial_coarsening(snap)
snap['_2d_hp_refinements'] = {}
rec['coarsening'] = snap['_2d_hp_coarsening']
HMatrixFactor._build = inspect
opts = dict(options.EFFICIENT_DEFAULTS, factorization='compressed', basis_order=args.degree,
            mesh_strategy='local', ram_budget_gib=13.)
with options.cpu_allocation_scope(4), options.execution_scope(options.validate_options(opts), limit_blas=True):
    try:
        solver.solve_monostatic_rcs_2d(snap, [args.freq], list(range(0,360,2)), geometry_units='meters',
                                        compute_condition_number=True, strict_quality_gate=True)
    except Measured:
        rec['completed'] = True
    finally:
        rec.update(seconds=time.monotonic()-start, peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
        Path(args.out).write_text(json.dumps(rec, indent=2))
if not rec.get('completed'):
    raise ValueError('Did not encounter the expected retained operator')
