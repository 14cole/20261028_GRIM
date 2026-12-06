"""Candidate-only certified channel integration check. Collect intermediate P1 fields."""
from functools import wraps
import json
import sys
import time
from pathlib import Path
import platform

import numpy as np
import psutil
import scipy.linalg
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.execution import options as opt
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod import solver
from ghost_backend.twod.samples import compact_samples
from windows_runtime import actual_getrf

base = Path(__file__).parent
results = Path(sys.argv[1])
results.mkdir(exist_ok=True, parents=True)
reference = base / "reference"
candidate_hash = json.loads((base / "windows-pe.json").read_text())["candidate_dll_sha256"]
config = opt.validate_options(dict(opt.EFFICIENT_DEFAULTS, factorization="dense", ram_budget_gib=13,
                                   assembly_threads=2, blas_threads=2))
geometry = build_geometry_snapshot(*parse_geometry((reference/"case.geo").read_text()))
request = dict(geometry_snapshot=geometry, frequencies_ghz=[15.0], elevations_deg=list(range(0,360,2)),
               geometry_units="meters")
start = time.perf_counter()
log = results/"channel.jsonl"
def record(event, **data):
    with log.open("a") as stream:
        print(json.dumps(dict(event=event, seconds=time.perf_counter()-start, **data), default=str), file=stream)

original_lu = scipy.linalg.lu_factor
target_lus = []
@wraps(original_lu)
def observe_lu(matrix, *args, **kwargs):
    if matrix.shape == (23319,23319):
        identity = actual_getrf(candidate_hash, "0.3.34")
        record("base_lu_begin", shape=list(matrix.shape), dtype=str(matrix.dtype), identity=identity)
        if identity["threads"] != 2:
            raise RuntimeError(f"Wrong active thread count: {identity}")
    result = original_lu(matrix,*args,**kwargs)
    if matrix.shape == (23319,23319):
        record("base_lu_return")
        target_lus.append("return")
    return result

original_channel = solver.solve_monostatic_rcs_2d_single_polarization
errors = {}
stage_errors = {}
@wraps(original_channel)
def observe_channel(*args, **kwargs):
    result = original_channel(*args, **kwargs)
    metadata = result["metadata"]
    panels = metadata.get("panel_count")
    degree = opt.current_options().get("basis_order")
    pol = kwargs["polarization"]
    key = f"dense.p{degree}.dense.{pol}.{panels}"
    ref = reference/f"{key}.npz"
    if ref.is_file():
        fields = np.array([complex(row["rcs_amp_real"], row["rcs_amp_imag"]) for row in result["samples"]])
        with np.load(ref) as saved:
            baseline = saved["field"]
        if fields.shape != baseline.shape or fields.shape != (180,):
            raise RuntimeError(f"Incomplete {key}")
        err = float(np.max(abs(fields - baseline)) / np.max(abs(baseline)))
        stage_errors[key] = err
        np.savez(results/f"{key}.npz", field=fields)
        record("stage_field", key=key, error=err, condition=metadata.get("condition_est_max"),
               residual=metadata.get("residual_norm_max"), numerical_quality=metadata.get("quality_gate"))
        if panels == 23319 and degree == 1:
            errors[pol] = err
    return result

scipy.linalg.lu_factor = observe_lu
solver.solve_monostatic_rcs_2d_single_polarization = observe_channel
record("start", python=platform.python_version(), host=platform.platform(), memory_bytes=psutil.virtual_memory().total)
with opt.cpu_allocation_scope(2), opt.execution_scope(config, limit_blas=True), linear_precision("double"), compact_samples():
    identity = actual_getrf(candidate_hash, "0.3.34")
    if identity["threads"] != 2:
        raise RuntimeError(str(identity))
    record("verified_library", runtime=identity)
    try:
        run_fresh(solver.solve_monostatic_rcs_2d_certified, request, config, "double", True, frequency_workers=1)
    except MemoryError as exc:
        if "34966" not in str(exc) or "GiB" not in str(exc):
            raise
        outcome = str(exc)
    else:
        raise RuntimeError("Expected the 34,966-unknown fine mesh to exceed 13 GiB")
assert len(stage_errors) == len(list(reference.glob("dense.p*.npz"))) == 11 and all(v <= 1e-9 for v in stage_errors.values()), stage_errors
assert set(errors) == {"TE","TM"} and all(v <= 1e-9 for v in errors.values()) and len(target_lus) >= 2, errors
summary = {"outcome":"fine mesh declined for memory", "message":outcome, "elapsed_seconds":time.perf_counter()-start,
           "base_mesh_lu_returns":len(target_lus), "peak_process_mib":psutil.Process().memory_info().peak_wset/2**20,
           "stage_errors":stage_errors, "base_mesh_field_error":errors, "provider":identity}
(results/"channel-summary.json").write_text(json.dumps(summary,indent=2)+"\n")
print(json.dumps(summary))
