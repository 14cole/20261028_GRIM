"""Compare certified monostatic cylinder fields to analytical backscatter widths."""

import csv
from functools import partial
from pathlib import Path
import sys

import numpy as np

GHOST_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GHOST_DIR))

from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.execution.options import automatic_run, execution_scope
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
from ghost_backend.validation.cylinder import (
    sigma_coated_pec_cylinder,
    sigma_dielectric_cylinder,
    sigma_pec_cylinder,
)

FREQUENCIES_GHZ = (4.0, 10.0)
LOOK_ANGLES_DEG = (0.0, 11.0, 47.0, 90.0, 137.0, 180.0)
POLARIZATIONS = {"VV": "TE", "HH": "TM"}
CORE_RADIUS = 1.25 * 0.0254
OUTER_RADIUS = (1.25 + 0.040) * 0.0254
REFERENCE_LIMIT_DB = 0.01  # Regression tolerance for these four bundled geometries only.
REFERENCES = {
    "pec_cylinder": partial(sigma_pec_cylinder, CORE_RADIUS),
    "outer_radius_pec_cylinder": partial(sigma_pec_cylinder, OUTER_RADIUS),
    "solid_dielectric_cylinder": partial(sigma_dielectric_cylinder, CORE_RADIUS, 2.5 - 0.01j, 1.0),
    "coated_pec_cylinder": partial(sigma_coated_pec_cylinder, CORE_RADIUS, OUTER_RADIUS, 4 - 1.5j, 1.0),
}


def run(out: Path) -> None:
    """Run all four fixtures. The caller supplies an existing output directory."""
    fields_file = out / "cylinder_fields.npz"
    scores_file = out / "cylinder_scores.csv"
    if fields_file.exists() or scores_file.exists():
        raise FileExistsError("Choose a new output directory for this cylinder run.")

    profile = automatic_run("monostatic")
    options = profile["execution_options"]
    precision = profile["lu_precision"]
    shape = (len(REFERENCES), len(FREQUENCIES_GHZ), len(POLARIZATIONS), len(LOOK_ANGLES_DEG))
    fields = np.empty(shape, dtype=np.complex128)
    scores = []
    for case_index, (case, reference) in enumerate(REFERENCES.items()):
        path = Path(__file__).with_name("geometries") / (case + ".geo")
        geometry, material_dir = load_geometry_snapshot(str(path), {})
        for freq_index, freq in enumerate(FREQUENCIES_GHZ):
            print(f"Solving {case} at {freq:g} GHz", flush=True)
            arguments = dict(geometry_snapshot=geometry, geometry_units="inches",
                             material_base_dir=material_dir, frequencies_ghz=[freq],
                             elevations_deg=list(LOOK_ANGLES_DEG))
            with execution_scope(options, limit_blas=True), linear_precision(precision):
                result = run_fresh(solve_monostatic_rcs_2d_certified, arguments, options, precision, True)
            metadata = result["metadata"]
            if not (metadata["quality_gate"]["passed"] and metadata["mesh_convergence_certified"]):
                raise ValueError(f"{case}, {freq:g} GHz did not pass quality and convergence checks.")

            for pol_index, (channel, pol) in enumerate(POLARIZATIONS.items()):
                label = f"{case}, {freq:g} GHz, {channel}"
                rows = sorted(result["co_solved_samples"][channel], key=lambda row: row["theta_inc_deg"])
                for key, expected in (("theta_inc_deg", LOOK_ANGLES_DEG), ("theta_scat_deg", LOOK_ANGLES_DEG),
                                      ("frequency_ghz", [freq] * len(LOOK_ANGLES_DEG))):
                    if not np.array_equal([row[key] for row in rows], expected):
                        raise ValueError(f"{label} has unexpected {key} labels.")
                amplitudes = np.array([complex(row["rcs_amp_real"], row["rcs_amp_imag"]) for row in rows])
                widths_db = np.array([row["rcs_db"] for row in rows])
                reference_width = float(reference(freq * 1e9, pol))
                if not np.isfinite(reference_width) or reference_width <= 0:
                    raise ValueError(f"{label} has invalid reference width {reference_width}.")
                if not np.isfinite(amplitudes).all() or not np.isfinite(widths_db).all():
                    raise ValueError(f"{label} contains a nonfinite field or scattering width.")
                reference_db = 10.0 * np.log10(reference_width)
                error_db = float(np.max(np.abs(widths_db - reference_db)))
                if error_db > REFERENCE_LIMIT_DB:
                    raise ValueError(f"{label} differs from the analytical width by {error_db:g} dB "
                                     f"(limit {REFERENCE_LIMIT_DB:g} dB).")
                fields[case_index, freq_index, pol_index] = amplitudes
                scores.append(dict(case=case, frequency_ghz=freq, polarization=channel,
                                   reference_width_m=reference_width, max_width_error_db=error_db,
                                   aspect_span_db=float(np.ptp(widths_db))))

    with fields_file.open("xb") as stream:
        np.savez_compressed(stream, cases=list(REFERENCES), frequencies_ghz=FREQUENCIES_GHZ,
                            polarizations=list(POLARIZATIONS), look_angles_deg=LOOK_ANGLES_DEG,
                            amplitude=fields)
    with scores_file.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(scores[0]))
        writer.writeheader()
        writer.writerows(scores)
