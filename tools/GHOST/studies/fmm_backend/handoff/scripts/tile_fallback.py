"""What happens after a rejection, with the storage setting that the app uses.

    python tile_fallback.py airfoil 8               # compressed_storage_mib 0, as in the GUI and run scripts
    python tile_fallback.py airfoil 8 --storage 2048  # the default of a direct library call

Rejects the hierarchical matrix at once, so that the solve goes straight to
GHOST's own tiled fallback. One angle, both polarizations, 4 threads.
"""
import argparse, json, os, sys, time
from pathlib import Path
from unittest.mock import patch

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument('geometry'); p.add_argument('frequency', type=float); p.add_argument('--storage', type=int, default=0)
o = p.parse_args()
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import pipeline
from systems import geometry
from ghost_backend.compressed import hmatrix, runtime
from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.controls import specified_mesh_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d


def reject(*args, **kwargs):
    raise hmatrix.HMatrixRejected('forced for this test')


original, start = runtime.admit_tile_fallback, time.perf_counter()


def admit(oracle, xy, reason):
    result = original(oracle, xy, reason)
    print('{:6.0f} s  fallback admitted, tile cap {:.0f} MiB'.format(time.perf_counter()-start, runtime.storage_budget()/2**20), flush=True)
    return result


snapshot, directory, units, _ = geometry(o.geometry)
snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=20))
options = dict(basis_order=1, mesh_strategy='global', factorization='compressed', compressed_storage_mib=o.storage,
               assembly_threads=4, blas_threads=4)
print('{} {:g} GHz, compressed_storage_mib {}'.format(o.geometry, o.frequency, o.storage), flush=True)
try:
    with execution_scope(options, limit_blas=True), patch.object(hmatrix, 'build_pair', reject), \
            patch.object(hmatrix, 'HMatrixOperator', reject), patch.object(runtime, 'admit_tile_fallback', admit):
        meta = solve_monostatic_rcs_2d(snapshot, [o.frequency], [0.], material_base_dir=directory, geometry_units=units,
                                       compute_condition_number=False)['metadata']
    end = 'finished, {} unknowns, gate {}'.format(meta['dense_largest_system'], meta['quality_gate']['passed'])
except MemoryError as exc:
    end = 'MemoryError: {}'.format(exc)
print('{:6.0f} s  {}; peak {:.0f} MiB'.format(time.perf_counter()-start, end, pipeline.peak_mib()), flush=True)
