"""Literal geometry preserved, custom dyadic/geometric grading on its 11 original edges."""
import argparse
import json
import os
from pathlib import Path
import resource
import sys
import time

import numpy as np

HERE = Path(__file__).resolve().parent
POLARIZATIONS = ('TE', 'TM')
ANGLES = np.arange(0., 360., 2.)

def graded_geometry(text, base, depth, ratio, floor):
    result = []
    active = False
    lengths = []
    for line in text.splitlines():
        if line.lower().startswith('segment:'):
            active = False
        if line.lower().startswith('properties:'):
            tokens = line.split()
            tokens[2] = '1'
            result.append(' '.join(tokens))
            active = True
            continue
        if line.lower() in ('ibcs:', 'dielectrics:', 'ibcs_resistances:'):
            active = False
        if active and line.strip():
            start, end = np.array(line.split(), float).reshape(2, 2)
            edge = end - start
            length = np.linalg.norm(edge)
            breaks = list(np.linspace(0., 1., base + 1))
            for layer in range(1, depth + 1):
                t = ratio**layer/base
                if t*length >= floor:
                    breaks.extend((t, 1.-t))
            points = [start + edge*t for t in sorted(set(breaks))]
            points[0], points[-1] = start, end
            for a, b in zip(points[:-1], points[1:]):
                result.append(' '.join(f'{v:.17g}' for v in (*a, *b)))
                lengths.append(float(np.linalg.norm(b-a)))
        else:
            result.append(line)
    return '\n'.join(result)+'\n', lengths

def solve(args):
    sys.path.insert(0, str(args.repo.resolve()/'tools'/'GHOST'))
    from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
    from ghost_backend.execution.options import cpu_allocation_scope
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    stem=f'p{args.p}-n{args.n}-d{args.d}-r{args.r:g}-f{args.floor:g}'
    directory = HERE/'results'/stem
    directory.mkdir(exist_ok=True, parents=True)
    started = time.monotonic()
    text, lengths = graded_geometry((HERE/'near.geo').read_text(), args.n, args.d, args.r, args.floor)
    (directory/'input.geo').write_text(text)
    body = build_geometry_snapshot(*parse_geometry(text))
    execution = dict(mesh_strategy='global', mesh_grading=False, basis_order=args.p,
        factorization='dense', assembly_threads=1, blas_threads=1, rhs_compression='off', angle_batch_size=256)
    metrics = dict(p=args.p, n=args.n, d=args.d, ratio=args.r, floor_m=args.floor,
        frequency_GHz=5., input_panels=len(lengths), minimum_length_m=min(lengths),
        maximum_length_m=max(lengths))
    try:
        with cpu_allocation_scope(1):
            r = solve_monostatic_rcs_2d(body,[5.],ANGLES.tolist(), geometry_units='meters',
                strict_quality_gate=True, compute_condition_number=True, execution_options=execution)
        out = {}
        for pol, col in zip(POLARIZATIONS, ('VV','HH')):
            out[pol] = np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in r['co_solved_samples'][col]])
            assert out[pol].shape==(180,) and np.isfinite(out[pol]).all()
        np.savez_compressed(directory/'fields.npz', angles=ANGLES, **out)
        m = r['metadata']
        metrics.update(returned=True, solver={k:m.get(k) for k in ('quality_gate','panel_count','dense_largest_system','polynomial_degree','condition_est_max','residual_norm_max')})
    except (ValueError, RuntimeError) as exc:
        metrics.update(returned=False, error=f'{type(exc).__name__}: {exc}')
    metrics['seconds_from_geometry_to_export'] = time.monotonic()-started
    metrics['peak_MiB'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    (directory/'record.json').write_text(json.dumps(metrics,indent=2,default=str)+'\n')
    print(stem,metrics['returned'],metrics.get('error',''),len(lengths),metrics['seconds_from_geometry_to_export'],metrics['peak_MiB'],flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('repo',type=Path)
    p.add_argument('p',type=int)
    p.add_argument('n',type=int)
    p.add_argument('d',type=int)
    p.add_argument('r',type=float)
    p.add_argument('floor',type=float,default=6e-8,nargs='?')
    solve(p.parse_args())
