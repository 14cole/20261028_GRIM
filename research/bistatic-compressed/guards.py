"""Check support boundaries on the public API and compare the shipping conditioning gate."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/GHOST"))

from ghost_backend.execution.options import automatic_run
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.formulations import sheet
from ghost_backend.twod.solver import solve_bistatic_rcs_2d_survey


def attempt(cfg, snap, base, frequency):
    return solve_bistatic_rcs_2d_survey(geometry_snapshot=snap, frequencies_ghz=[frequency],
        geometry_units="meters", material_base_dir=base, incidence_angles_deg=[0.,30.],
        observation_angles_deg=[-20.,75.,120.], execution_options=cfg)


def main(output, nested):
    examples = ROOT / "tools/GHOST/ghost_backend/geometry/geometries/material_examples"
    snap, base = load_geometry_snapshot(str(examples / "type1_impedance_sheet.geo"), {})
    for pair in snap["segments"][0]["point_pairs"]:
        for y in ("y1","y2"):
            pair[y] = float(pair[y]) + 0.09
    square, _ = load_geometry_snapshot(str(examples / "type2_pec.geo"), {})
    snap["segments"].extend(square["segments"])
    cfg = dict(automatic_run("bistatic")["execution_options"], assembly_threads=1, blas_threads=1, ram_budget_gib=5)
    rec = {}
    dense = attempt(dict(cfg, factorization="dense", basis_order=1), snap, base, 1.0)
    assert dense["metadata"]["quality_gate"]["passed"]
    rec["separate_sheet_plus_pec_dense_p1"] = "published"
    for degree in (1,2,3):
        with patch.object(sheet, "assemble_system", side_effect=AssertionError("reached incompatible assembly")):
            try:
                attempt(dict(cfg, factorization="compressed", basis_order=degree), snap, base, 1.0)
            except ValueError as error:
                assert "Select Dense and P1" in str(error)
                rec["separate_sheet_plus_pec_compressed_p"+str(degree)] = str(error)
            else:
                raise AssertionError("Expected early refusal")
    if nested:
        snap, base = load_geometry_snapshot(str(nested), {})
        for mode in ("dense", "compressed"):
            try:
                attempt(dict(cfg, factorization=mode, basis_order=1), snap, base, 18.)
            except ValueError as error:
                assert "condition_est_max" in str(error) and "exceeds limit 1e+06" in str(error)
                rec["nested_"+mode] = str(error)
            else:
                raise AssertionError("Expected conditioning refusal")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(rec, indent=2)+"\n")
    print(json.dumps(rec, indent=2))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--nested", type=Path, help="Optional nested pentagon used by the documented condition check")
    args = parser.parse_args()
    main(args.output, args.nested)
