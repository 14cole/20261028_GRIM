"""One Windows desktop survey solve in a fresh process."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("geometry", type=Path)
    ap.add_argument("mode", choices=("dense", "compressed", "automatic"))
    ap.add_argument("prefix", type=Path)
    args = ap.parse_args()
    sys.path.insert(0, str(args.root.resolve() / "tools" / "GHOST"))
    import numpy as np
    from threadpoolctl import threadpool_info
    from ghost_backend.execution import options as opt
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.execution.recovery import RecoveryRun
    from ghost_backend.execution.selection import select_backend
    from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
    from ghost_backend.linalg.refined_lu import linear_precision
    from ghost_backend.twod.assembly.native import near, far, table, library_path
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey

    assert near.available() and far.tile_library() and table.library()
    libraries = {name: hashlib.sha256(Path(library_path(name)).read_bytes()).hexdigest()
                 for name in ("near", "far", "table")}
    geometry = build_geometry_snapshot(*parse_geometry(args.geometry.read_text()))
    common = dict(opt.EFFICIENT_DEFAULTS, basis_order=1, mesh_strategy="global", mesh_grading=False)
    options = opt.validate_options(dict(common, factorization=args.mode))
    automatic = opt.validate_options(dict(common, factorization="automatic"))
    angles = np.arange(0.0, 360.0, 2.0).tolist()
    job = dict(geometry_snapshot=geometry, frequencies_ghz=[9.0], elevations_deg=angles, geometry_units="meters")
    slots = opt.fresh_cpu_budget(interactive=True)
    recovery_root = args.prefix.with_suffix(".runs")
    recovery_root.mkdir()
    with opt.cpu_allocation_scope(slots), opt.execution_scope(automatic, limit_blas=True), linear_precision("double"):
        selection = select_backend(job, automatic)
    choice = {k: selection.get(k) for k in ("selected", "reason", "ranking", "candidates", "model")}
    print("CHOICE", args.prefix.name, json.dumps(choice), flush=True)
    with opt.cpu_allocation_scope(slots), opt.execution_scope(options, limit_blas=True), linear_precision("double"), compact_samples():
        recovery = RecoveryRun.create(recovery_root, job, options, "double", False)
        start = time.perf_counter()
        result = run_fresh(solve_monostatic_rcs_2d_survey, job, options, "double", False,
                           frequency_workers=1, recovery=recovery)
        solve_seconds = time.perf_counter() - start
        pools = [{k: p.get(k) for k in ("user_api", "internal_api", "num_threads", "version")}
                 for p in threadpool_info() if p["user_api"] == "blas"]
    meta = result["metadata"]
    assert meta["quality_gate"]["passed"] and meta["frequency_execution"]["computed_frequencies"] == 1
    samples = {}
    for label, channel in (("VV", "TE"), ("HH", "TM")):
        rows = result["co_solved_samples"][label]
        samples[channel] = np.array([complex(s["rcs_amp_real"], s["rcs_amp_imag"]) for s in rows])
        assert samples[channel].shape == (180,) and np.isfinite(samples[channel]).all()
    np.savez(args.prefix.with_suffix(".npz"), **samples)
    summary = {
        "cpu_budget": slots, "time_inside_run_fresh_s": solve_seconds, "threads": meta.get("execution_threads"),
        "blas_pools_inside_scope": pools, "shipped_dll_sha256": libraries, "automatic": choice,
        "backend": meta["linear_backend"], "panels": meta["panel_count"],
        "condition": meta["condition_est_max"], "residual": meta["residual_norm_max"],
        "solver_unknowns": meta.get("dense_largest_system"), "mode": args.mode,
        "fixed_mesh_gate_passed": True,
    }
    args.prefix.with_suffix(".json").write_text(json.dumps(summary, default=str))


if __name__ == "__main__":
    main()
