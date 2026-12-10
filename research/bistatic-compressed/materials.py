"""Run the shipped example for each boundary model through both specified-mesh backends."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/GHOST"))
from ghost_backend.execution.options import automatic_run
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.solver import solve_bistatic_rcs_2d_survey

MODELS = ["type1_impedance_sheet", "type1_thin_dielectric", "type2_pec",
          "type2_ibc", "type3_magnetic_dielectric", "type4_ibc_backed_coating",
          "type4_pec_backed_coating", "type5_two_dielectrics"]


def run(mode, degree, snap, material_dir):
    cfg = dict(automatic_run("bistatic")["execution_options"], factorization=mode, basis_order=degree,
               assembly_threads=1, blas_threads=1, ram_budget_gib=3)
    res = solve_bistatic_rcs_2d_survey(
        geometry_snapshot=snap, material_base_dir=material_dir, geometry_units="meters",
        frequencies_ghz=[1.0], incidence_angles_deg=[41., -17., 8.5],
        observation_angles_deg=[99., -13.5, 8.5, -17., 41., 0., 154.], execution_options=cfg)
    field = {}
    systems = {}
    for pol in ("VV", "HH"):
        rows = res["co_solved_samples"][pol]
        field[pol] = np.array([complex(r["rcs_amp_real"], r["rcs_amp_imag"]) for r in rows])
        ch = res["metadata"]["channel_metadata"][pol]
        assert ch["quality_gate"]["passed"] and ch["polynomial_degree"] == degree
        assert np.isfinite(field[pol]).all() and len(field[pol]) == 21
        systems[pol] = ch["linear_backend"]
    return field, systems


def main(output):
    directory = ROOT / "tools/GHOST/ghost_backend/geometry/geometries/material_examples"
    records = []
    for model in MODELS:
        snap, materials = load_geometry_snapshot(str(directory / (model + ".geo")), {})
        for degree in (1, 2, 3):
            rec = dict(model=model, order=degree)
            fields = {}
            for mode in ("dense", "compressed"):
                try:
                    fields[mode], rec[mode] = run(mode, degree, snap, materials)
                except (ValueError, MemoryError, RuntimeError, np.linalg.LinAlgError) as exc:
                    rec[mode] = dict(refusal=type(exc).__name__, reason=str(exc))
            if len(fields) == 2:
                rec["max_diff_over_dense_peak"] = {k: float(np.max(abs(v - fields["dense"][k]))
                     / np.max(abs(fields["dense"][k]))) for k,v in fields["compressed"].items()}
            records.append(rec)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(records, indent=2) + "\n")
    for row in records:
        print(row["model"],row["order"],row.get("max_diff_over_dense_peak", row["compressed"]))
    for row in records:
        if "max_diff_over_dense_peak" in row:
            assert max(row["max_diff_over_dense_peak"].values()) < 1e-8, row
            assert set(row["compressed"].values()) <= {"cpu_compressed","cpu_hmatrix"}, row
        elif row["model"] == "type1_thin_dielectric" and row["order"] > 1:
            assert all("Select P1." in row[k]["reason"] for k in ("dense", "compressed")), row
        else:
            raise AssertionError(row)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    main(parser.parse_args().output)
