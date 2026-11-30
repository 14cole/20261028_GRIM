"""Compute a fixed higher-order GHOST field on the unmodified repository airfoil."""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('main', type=Path)
    parser.add_argument('geometry', type=Path)
    parser.add_argument('ghz', type=int)
    parser.add_argument('coarsen', type=float)
    parser.add_argument('degree', type=int)
    parser.add_argument('backend', choices=('dense', 'compressed'))
    parser.add_argument('out', type=Path)
    parser.add_argument('--counts', action='store_true')
    parser.add_argument('--rhs', choices=('auto', 'off'), default='off')
    return parser.parse_args()


def main():
    args = arguments()
    sys.path.insert(0, str(args.main.resolve() / 'tools/GHOST'))
    from ghost_backend.execution.options import cpu_allocation_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.twod.solver import (
        MaterialLibrary, _build_panels, _mesh_wavelength_for_snapshot,
        solve_monostatic_rcs_2d,
    )

    raw = args.geometry.read_bytes()
    snapshot = build_geometry_snapshot(*parse_geometry(raw.decode('utf-8-sig')))
    snapshot['_2d_hp_coarsening'] = args.coarsen
    snapshot['_2d_hp_refinements'] = {}
    materials = MaterialLibrary.from_entries(snapshot['ibcs'], snapshot['dielectrics'], base_dir=None)
    wavelength, index, flags = _mesh_wavelength_for_snapshot(snapshot, materials, args.ghz)
    panels = _build_panels(
        snapshot, .0254, wavelength, max_panels=100000, materials=materials,
        frequencies_ghz=[args.ghz],
    )
    info = {
        'freq_GHz': args.ghz, 'degree': args.degree, 'input_sha256': hashlib.sha256(raw).hexdigest(),
        'coarsening': args.coarsen, 'panel_preflight': len(panels), 'boundaries': len(snapshot['segments']),
        'material_index': index, 'material_flags': list(flags), 'wavelength_m': wavelength,
        'backend': args.backend, 'rhs_compression': args.rhs,
    }
    print(json.dumps(info), flush=True)
    if args.counts:
        return

    start = time.perf_counter()
    last_log = -1.

    def progress(done, total, message):
        nonlocal last_log
        elapsed = time.perf_counter() - start
        if elapsed - last_log > 20:
            print(f'{elapsed:.1f}s {done}/{total} {message}', flush=True)
            last_log = elapsed

    angles = np.arange(-90., 90.)
    options = dict(basis_order=args.degree, mesh_strategy='global', mesh_grading=False,
                   factorization=args.backend, assembly_threads=1, blas_threads=1,
                   rhs_compression=args.rhs)
    try:
        with cpu_allocation_scope(1):
            solution = solve_monostatic_rcs_2d(
                snapshot, [args.ghz], angles.tolist(), geometry_units='inches',
                progress_callback=progress, strict_quality_gate=True,
                compute_condition_number=True, execution_options=options,
            )
        fields = {}
        for physics, exported in [('TE', 'VV'), ('TM', 'HH')]:
            samples = solution['co_solved_samples'][exported]
            values = np.asarray([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in samples])
            assert values.shape == (180,) and np.isfinite(values).all()
            fields[physics] = values
        meta = solution['metadata']
        keys = ('panel_count', 'polynomial_degree', 'dense_largest_system', 'linear_backend',
                'condition_est_max', 'residual_norm_max', 'quality_gate', 'warnings')
        info['metadata'] = {key: meta.get(key) for key in keys}
        maps = Path('/proc/self/maps').read_text().splitlines()
        info['linux_mapped_libraries'] = sorted({
            Path(line.split()[-1]).name for line in maps
            if any(name in line for name in ('libghost', 'bor_stream', 'openblas'))
        })
        np.savez_compressed(args.out.with_suffix('.npz'), angles=angles, **fields)
        info['ok'] = True
    except Exception as error:
        info.update(ok=False, error=repr(error))
        raise
    finally:
        info['solve_wall_s'] = time.perf_counter() - start
        args.out.with_suffix('.json').write_text(json.dumps(info, indent=2, default=str) + '\n')


if __name__ == '__main__':
    main()
