"""Public single-mesh Dense control for the base mesh of the 15 GHz channel."""
import argparse
import json
from pathlib import Path
import time

import numpy as np
from ghost_backend.execution import options
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey

parser = argparse.ArgumentParser()
parser.add_argument("--budget", type=float, required=True)
parser.add_argument("--out", type=Path, required=True)
args = parser.parse_args()
reference = Path(__file__).resolve().parent / "reference"
start = time.perf_counter()
job = dict(
    geometry_snapshot=build_geometry_snapshot(*parse_geometry((reference / "case.geo").read_text())),
    frequencies_ghz=[15.0],
    elevations_deg=list(range(0, 360, 2)),
    geometry_units="meters",
)
config = options.validate_options(dict(options.EFFICIENT_DEFAULTS, factorization="dense",
    basis_order=1, mesh_strategy="global", mesh_grading=False, assembly_threads=2, blas_threads=2,
    ram_budget_gib=args.budget))
with options.cpu_allocation_scope(2), options.execution_scope(config, limit_blas=True), linear_precision("double"), compact_samples():
    result = run_fresh(solve_monostatic_rcs_2d_survey, job, config, "double", False, frequency_workers=1)
meta = result["metadata"]
report = {key: meta.get(key) for key in ("panel_count", "polynomial_degree", "quality_gate",
    "condition_est_max", "residual_norm_max", "mesh_convergence_certified", "linear_backend")}
report["elapsed_seconds"] = time.perf_counter() - start
report["errors"] = {}
fields = {}
for label, pol in [("TE", "VV"), ("TM", "HH")]:
    rows = result["co_solved_samples"][pol]
    fields[label] = np.array([complex(row["rcs_amp_real"], row["rcs_amp_imag"]) for row in rows])
    target = np.load(reference / f"dense.p1.dense.{label}.23319.npz")["field"]
    assert target.shape == fields[label].shape == (180,)
    report["errors"][label] = float(np.max(abs(fields[label] - target)) / np.max(abs(target)))
np.savez(args.out / "fields.npz", **fields)
(args.out / "comparison.json").write_text(json.dumps(report, indent=2, default=str) + "\n")
print({key: report[key] for key in ("panel_count", "condition_est_max", "residual_norm_max", "errors")}, flush=True)
assert report["panel_count"] == 23319 and report["quality_gate"]["passed"]
assert float(report["residual_norm_max"]) < 1e-10 and all(error <= 1e-9 for error in report["errors"].values())
