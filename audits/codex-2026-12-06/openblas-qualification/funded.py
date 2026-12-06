"""Public single-mesh Dense control for the base mesh of the 15 GHz channel."""
import argparse
import functools
import hashlib
import json
from pathlib import Path
import time

import numpy as np
from ghost_backend.execution import options
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod import solver
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey

parser = argparse.ArgumentParser()
parser.add_argument("--budget", type=float, required=True)
parser.add_argument("--out", type=Path, required=True)
args = parser.parse_args()
reference = Path(__file__).resolve().parent / "reference"
expected_mesh = "878f141c41918e6bed97fc7220d6c6b977fa0bf020eb45970793e861e5ceb930"
mesh_digests = []
qualify = solver._qualify_panel_lengths

@functools.wraps(qualify)
def verify_mesh(mesh, *args, **kwargs):
    digest = hashlib.sha256()
    for element in mesh.elements:
        digest.update(np.asarray([element.p0, element.p1], dtype="<f8").tobytes())
        digest.update(str(element.primitive_key).encode() + bytes(1))
    mesh_digests.append(digest.hexdigest())
    assert len(mesh.elements) == 23319 and mesh_digests[-1] == expected_mesh
    return qualify(mesh, *args, **kwargs)

solver._qualify_panel_lengths = verify_mesh
start = time.perf_counter()
job = dict(
    geometry_snapshot=build_geometry_snapshot(*parse_geometry((reference / "case.geo").read_text())),
    frequencies_ghz=[15.0],
    elevations_deg=list(range(0, 360, 2)),
    geometry_units="meters",
)
config = options.validate_options(dict(options.EFFICIENT_DEFAULTS, factorization="dense",
    basis_order=1, mesh_strategy="global", assembly_threads=2, blas_threads=2,
    ram_budget_gib=args.budget))
with options.cpu_allocation_scope(2), options.execution_scope(config, limit_blas=True), linear_precision("double"), compact_samples():
    result = run_fresh(solve_monostatic_rcs_2d_survey, job, config, "double", False, frequency_workers=1)
meta = result["metadata"]
report = {key: meta.get(key) for key in ("panel_count", "polynomial_degree", "quality_gate",
    "condition_est_max", "residual_norm_max", "mesh_convergence_certified", "linear_backend")}
report["elapsed_seconds"] = time.perf_counter() - start
report["errors"] = {}
report["mesh_digests"] = mesh_digests
assert mesh_digests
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
