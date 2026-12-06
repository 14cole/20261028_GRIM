"""Run a small, funded certified Dense solve and save the complex monostatic fields."""
import argparse
import json
import platform
import time
from pathlib import Path
import numpy as np
import psutil
import scipy

from ghost_backend.execution import options as opt
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
from windows_runtime import actual_getrf

folder = Path(__file__).parent
parser = argparse.ArgumentParser()
parser.add_argument("version", choices=["stock", "candidate"])
parser.add_argument("results", type=Path)
args = parser.parse_args()
args.results.mkdir(parents=True, exist_ok=True)
known = json.loads((folder / "windows-pe.json").read_text())
geo = (folder / "diel_auto.geo").read_text()
request = {"geometry_snapshot": build_geometry_snapshot(*parse_geometry(geo)),
           "frequencies_ghz": [3.0], "elevations_deg": list(range(0, 360, 2)), "geometry_units": "meters"}
options = opt.validate_options(dict(opt.EFFICIENT_DEFAULTS, factorization="dense", ram_budget_gib=4, assembly_threads=2))
start = time.perf_counter()
with opt.cpu_allocation_scope(2), opt.execution_scope(options, limit_blas=True), linear_precision("double"), compact_samples():
    library = actual_getrf(known[args.version + "_dll_sha256"], "0.3.30" if args.version == "stock" else "0.3.34")
    if library["threads"] != 2:
        raise RuntimeError(f"Expected two BLAS threads; found {library}")
    result = run_fresh(solve_monostatic_rcs_2d_certified, request, options, "double", True, frequency_workers=1)
meta = result["metadata"]
fields = {ch: np.array([complex(r["rcs_amp_real"], r["rcs_amp_imag"]) for r in result["co_solved_samples"][ch]])
          for ch in ("VV", "HH")}
if any(len(array) != 180 or not np.isfinite(array).all() for array in fields.values()):
    raise RuntimeError("Incomplete field array")
if not meta.get("mesh_convergence_certified") or not meta.get("quality_gate", {}).get("passed"):
    raise RuntimeError("The run did not satisfy the numerical and mesh checks")
record = {"python": platform.python_version(), "platform": platform.platform(), "scipy": scipy.__version__,
          "numpy": np.__version__, "runtime": library, "seconds": time.perf_counter()-start,
          "peak_process_mib": psutil.Process().memory_info().peak_wset/(1024**2),
          "quality_gate_passed": True, "mesh_convergence_certified": True,
          "panel_count": meta["panel_count"], "residual_norm_max": meta["residual_norm_max"],
          "condition_est_max": meta["condition_est_max"], "linear_backend": meta["linear_backend"],
          "native_dlls": [m.path for m in psutil.Process().memory_maps()
                          if any(s in m.path.lower() for s in ("ghost_far", "ghost_table"))]}
if not record["native_dlls"]:
    raise RuntimeError("No packaged GHOST numerical DLL was mapped")
np.savez(args.results / (args.version + ".npz"), **fields)
(args.results / (args.version + ".json")).write_text(json.dumps(record, indent=2)+"\n")
print(json.dumps(record))
