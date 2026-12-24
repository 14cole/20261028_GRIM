"""GHOST's own forecast of tiled storage against the cap that the tile builder enforces.

    python tile_forecast.py airfoil 8 [STUDY_FOLDER]

Runs only the bounded sampling step of runtime.admit_tile_fallback (about 100 tiles).
"""
import sys, time
from pathlib import Path
study = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(__file__).resolve().parents[2]
sys.path.insert(0, str(study.resolve()))
from systems import capture, study_scope
from ghost_backend.compressed import memory, runtime

for polarization in ('TE', 'TM'):
    s = capture(sys.argv[1], float(sys.argv[2]), polarization)
    with study_scope():
        started = time.perf_counter()
        f = memory.sample_operator(s.oracle, s.coordinates, 512)
        print('{} {} GHz {}: {} unknowns, forecast tiles {:.0f} MiB, with allowance {:.0f} MiB, cap {:.0f} MiB, {} sampled tiles, {:.1f} s'.format(
            sys.argv[1], sys.argv[2], polarization, s.n, f['operator_bytes']/2**20, f['operator_allowance_bytes']/2**20,
            runtime.storage_budget()/2**20, f['samples'], time.perf_counter()-started))
