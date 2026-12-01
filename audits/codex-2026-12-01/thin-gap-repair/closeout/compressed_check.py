"""Replay the held-out coated body at placement B through the requested factorization."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("review_tree", type=Path)
parser.add_argument("candidate", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
audit = args.review_tree.resolve() / "audits"
fixture = audit / "claude-2026-12-01/pr11-review"
sys.path[:0] = [str(args.candidate.resolve() / "tools/GHOST"), str(fixture),
    str(audit / "claude-2026-11-30/survey-rebuttal"),
    str(audit / "claude-2026-11-30/precision-review"),
    str(audit / "claude-2026-11-29/discretization-study"),
    str(audit / "claude-2026-11-29/discretization-study/vendor")]
import body
import multi
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod.assembly import thin_gap
from ghost_backend.twod.assembly.native import near
from ghost_backend.twod.solver import solve_monostatic_rcs_2d

calls = []
original = thin_gap.thin_gap_moments
def counted(obs, src, *params, **options):
    calls.append(len(obs[0]))
    return original(obs, src, *params, **options)
thin_gap.thin_gap_moments = counted
boundaries, media = body.placed("gapped", "B")
geometry = multi.geo(boundaries, media, fixed=(1 / 5, 8), ghz=5.)
args.output.mkdir(parents=True, exist_ok=True)
(args.output / "placed_B.geo").write_text(geometry)
angles = np.arange(0., 360., 2.)
with cpu_allocation_scope(2):
    result = solve_monostatic_rcs_2d(build_geometry_snapshot(*parse_geometry(geometry)), [5.], angles.tolist(),
             geometry_units="meters", strict_quality_gate=True, execution_options=dict(assembly_threads=2, blas_threads=2,
             mesh_strategy="global", basis_order=3, factorization="compressed"))
meta = result["metadata"]
(args.output / "metadata.json").write_text(json.dumps(meta,default=str))
fields = {p:np.array([complex(row["rcs_amp_real"],row["rcs_amp_imag"])
          for row in result["co_solved_samples"][label]]) for label,p in (("VV","TE"),("HH","TM"))}
np.savez(args.output / "fields.npz",angles=angles,**fields)
with np.load(fixture / "results/gapped_pr11_B_5_8.npz") as dense:
    errors={p:float(np.max(np.abs(vals-dense[p]))/np.max(np.abs(dense[p]))) for p,vals in fields.items()}
summary = dict(pairs=sum(calls),calls=len(calls),native=near.available(),panels=meta["panel_count"],
    residual=meta.get("residual_norm_max"),quality=meta["quality_gate"]["passed"],vs_dense=errors)
(args.output / "summary.json").write_text(json.dumps(summary,indent=2)+"\n")
print(summary,flush=True)
