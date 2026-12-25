"""Same-mesh reference and direct flux trials on two asymmetric dielectrics.

Run each solve in a new process from tools/GHOST, for example
  python scripts/benchmark_twod_direct_flux.py apart520 dense --save lu.npz
  python scripts/benchmark_twod_direct_flux.py apart520 compressed --reference lu.npz
  python scripts/benchmark_twod_direct_flux.py apart520 compressed --direct --reference lu.npz
  python scripts/benchmark_twod_direct_flux.py probe17 compressed --direct

The finest mesh, apart1040, needs over 4 GiB per dense complex matrix.
The original compressed assembly can also exceed memory limits on that mesh.
"""
import argparse
from contextlib import nullcontext
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import benchmark_twod_asymmetric as benchmark
from ghost_backend.compressed import hmatrix
from ghost_backend.execution.options import execution_scope
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d


def geometry(case):
    snapshot, directory, _, units = benchmark.geometry('bodies100mm')
    for i, segment in enumerate(snapshot['segments']):
        segment['properties'][1] = case[5:]
        if case.startswith('apart'):
            # Preserve the two materials and increase the air gap to 160 mm.
            if i:
                for pair in segment['point_pairs']:
                    pair['x1'] += .060
                    pair['x2'] += .060
        else:
            a = np.linspace(0., -2*np.pi, 129)[:-1]
            x = (-.143 if i == 0 else .153) + (.057-.006*i)*np.cos(a) + .006*np.sin(2*a+.12*i)
            y = .052*np.sin(a) + .007*np.cos(a+.33*i) + .0015*np.sin(3*a) - .012*i
            segment['point_pairs'] = [
                dict(x1=x[j], y1=y[j], x2=x[(j+1) % len(x)], y2=y[(j+1) % len(y)])
                for j in range(len(a))]
    return snapshot, directory, units


def peak_mib():
    if sys.platform == 'win32':
        import psutil
        return psutil.Process().memory_info().peak_wset / 2**20
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (2**20 if sys.platform == 'darwin' else 1024)


def run(args):
    snapshot, directory, units = geometry(args.case)
    opts = dict(basis_order=1, mesh_strategy='global', factorization=args.method,
                assembly_threads=args.threads, blas_threads=args.threads,
                angle_batch_size=48, rhs_compression='auto', dense_residual_storage='memory')
    if args.case.startswith('apart'):
        opts['mesh_grading'] = False
    angles = np.linspace(0., 360., 12, endpoint=False).tolist()
    rng = np.random.default_rng(args.seed)

    def draw(bits):
        return int(rng.integers(2**bits, dtype=np.uint64))

    # In the Windows check, require a successful native Hessian evaluation.
    # Avoid recording calls with a Mock, which would retain the tile arrays.
    native_used = False
    trace = nullcontext()
    if args.check_native:
        from ghost_backend.twod.assembly.native import far
        original = far.far_block

        def checked_block(*values, **options):
            nonlocal native_used
            result = original(*values, **options)
            if options.get('direct_flux') and result is not None and len(result) == 4:
                native_used = True
            return result

        trace = patch.object(far, 'far_block', checked_block)

    # Fix validation draws only within this benchmark.
    with patch.dict(os.environ, GHOST_2D_MIRROR_LU='0', GHOST_2D_FMM='0', GHOST_HMATRIX_PROJECTION_CHECK='1',
                    GHOST_HMATRIX_EXPERIMENT='standard', GHOST_2D_DIRECT_FLUX=str(int(args.direct))), \
         patch.object(hmatrix.secrets, 'randbits', draw), trace, \
         execution_scope(opts, limit_blas=True), compact_samples():
        start = time.perf_counter()
        result = solve_monostatic_rcs_2d(snapshot, [4.], angles, geometry_units=units,
            material_base_dir=directory, compute_condition_number=True, strict_quality_gate=True)
        seconds = time.perf_counter()-start
    meta = result['metadata']
    expected = 'cpu_hmatrix' if args.method == 'compressed' else 'cpu'
    if meta['linear_backend'] != expected or not meta['quality_gate']['passed']:
        raise RuntimeError('Unexpected backend or failed numerical gate')
    fields = np.array([complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in result['samples']])
    if not np.isfinite(fields).all() or len(fields) != 2*len(angles):
        raise RuntimeError('Incomplete or invalid far fields')
    report = dict(case=args.case, dofs=meta['dense_largest_system'], direct=args.direct,
                  threads=args.threads, seed=args.seed, backend=expected, seconds=seconds,
                  peak_mib=peak_mib())
    if args.method == 'compressed':
        factors = meta['compressed_factors']
        operators = [item['compressed'] for item in factors]
        report.update(max_rank=max(item['max_rank'] for item in operators),
                      inverse_rank=max(p['max_rank'] for f in factors for p in f['preconditioners']),
                      coefficients=int(sum(item['geometry_coefficients']/item['shared_query_targets']
                                           for item in operators)),
                      sampled_backward_error=max(f['max_sampled_backward_error'] for f in factors))
    if args.reference:
        with np.load(args.reference, allow_pickle=False) as ref:
            if str(ref['case']) != args.case:
                raise ValueError('The reference must use the same geometry and mesh')
            report['relative_peak_error'] = benchmark.compare(fields, ref['fields'])
    if args.check_native:
        if not native_used:
            raise RuntimeError('No eligible native direct-flux evaluation')
        report['native_flux_used'] = True
        if not all(error <= 1.e-10 for error in report['relative_peak_error'].values()):
            raise RuntimeError(f"Direct flux failed dense comparison: {report}")
    if args.save:
        np.savez(args.save, case=args.case, fields=fields)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', choices=('apart260', 'apart520', 'apart1040', 'probe17'))
    parser.add_argument('method', choices=('dense', 'compressed'))
    parser.add_argument('--direct', action='store_true')
    parser.add_argument('--threads', type=int, default=4)
    parser.add_argument('--seed', type=int, default=501782)
    parser.add_argument('--save', type=Path)
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--check-native', action='store_true',
                        help='require native direct flux and dense agreement within 1e-10 per channel')
    args = parser.parse_args()
    if args.check_native and not (args.direct and args.reference):
        parser.error('--check-native requires --direct and --reference')
    print(json.dumps(run(args), indent=2, allow_nan=False))
