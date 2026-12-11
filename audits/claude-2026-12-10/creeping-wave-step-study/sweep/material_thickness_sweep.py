"""Step and clean coated cylinder for every material file at every thickness, over a frequency sweep.
No command line: edit the settings and run   python material_thickness_sweep.py

For each material and thickness it draws the coated cylinder (clean and with the step on the back),
solves both, and writes one .grim file (all frequencies) into each of
    OUTPUT_DIR/step/step_<material>_<thickness>in.grim
    OUTPUT_DIR/clean/clean_<material>_<thickness>in.grim
    OUTPUT_DIR/subtraction/subtraction_<material>_<thickness>in.grim     (step - clean, coherent)
plus the bare-metal case (subtraction_bare_metal.grim) and OUTPUT_DIR/scoreboard.csv:
step - clean in dB relative to bare metal (VV), one row per material and thickness, one column per frequency.
Negative = less visible than on bare metal. Cases already in subtraction/ are skipped.
Plot the curves with line_plot.py (REFERENCE = "subtraction_bare_metal.grim").
The solve is the same single-mesh, uncertified solve as run_local_monostatic_exploratory.py.
"""
import csv, sys, tempfile
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent

# ---------------- settings ----------------
REPO_ROOT = r"C:\path\to\repository"        # folder that contains GRIM_Backend and tools
OUTPUT_DIR = HERE / "material_output"

# label: material file (columns frequency_hz,eps_real,eps_imag,mu_real,mu_imag; must cover the sweep)
MATERIALS = {
    "magram_a": r"C:\data\materials\magram_a.csv",
    "magram_b": r"C:\data\materials\magram_b.csv",
}
THICKNESSES_IN = [0.020, 0.030, 0.040, 0.060]

FREQUENCY_GHZ = (4.0, 12.0, 0.5)      # start, stop, step (stop is included)
AZIMUTHS_DEG = [0.0]                  # the step is at 180 deg, so 0 deg keeps it in the shadow

RADIUS_IN = 1.25                      # metal cylinder radius
STEP_HEIGHT_IN = 0.10                 # step in the metal; the coating follows it
BASIS_ORDER = 2
PANELS_PER_WAVELENGTH = 10
# ------------------------------------------

sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(REPO_ROOT) / "tools" / "GHOST"))
sys.path.insert(0, str(HERE.parent))                      # build_geometry.py
from build_geometry import write_geo
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.runs.exploratory import select_exploratory_mesh
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.io.grim import export_result_to_grim
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.io.loaders import load_dataset

FREQUENCIES = [round(float(f), 9) for f in np.arange(FREQUENCY_GHZ[0], FREQUENCY_GHZ[1] + FREQUENCY_GHZ[2] / 2, FREQUENCY_GHZ[2])]


def solve(geo_file, output):
    """Solve one geometry at every frequency and save one .grim file."""
    snapshot = build_geometry_snapshot(*parse_geometry(Path(geo_file).read_text()))
    folder = str(Path(geo_file).parent)
    grids = []
    with tempfile.TemporaryDirectory() as temp:
        for frequency in FREQUENCIES:
            mesh, options, _ = select_exploratory_mesh(
                snapshot, frequency, mesh_mode="global", geometry_units="inches", material_base_dir=folder,
                factorization="dense", panels_per_wavelength=PANELS_PER_WAVELENGTH, basis_order=BASIS_ORDER,
                mesh_grading=False)
            with linear_precision("double"):
                result = solve_monostatic_rcs_2d(
                    geometry_snapshot=mesh, frequencies_ghz=[frequency], elevations_deg=AZIMUTHS_DEG,
                    geometry_units="inches", material_base_dir=folder,
                    strict_quality_gate=False, compute_condition_number=False, execution_options=options)
            grids.append(load_dataset(export_result_to_grim(result, str(Path(temp) / f"{frequency:g}GHz.grim"))[0]))
        joined = RcsGrid.join_many(*grids) if len(grids) > 1 else grids[0]      # concatenate the frequencies
        output.parent.mkdir(parents=True, exist_ok=True)
        joined.save(str(output))
    return joined


def run_case(name, coating):
    """Clean and stepped body for one coating (None = bare metal); returns the subtraction dataset."""
    target = OUTPUT_DIR / "subtraction" / f"subtraction_{name}.grim"
    if target.exists():
        print(f"{name}: already done")
        return load_dataset(str(target))
    shape = dict(radius=RADIUS_IN, step_angle=180.0, ramp_span=90.0, arc_step=2.0, coating=coating, config_dir=HERE)
    step_geo = write_geo(OUTPUT_DIR / "geometry" / f"step_{name}.geo", step_height=STEP_HEIGHT_IN, **shape)
    clean_geo = write_geo(OUTPUT_DIR / "geometry" / f"clean_{name}.geo", step_height=0.0, **shape)
    step = solve(step_geo, OUTPUT_DIR / "step" / f"step_{name}.grim")
    clean = solve(clean_geo, OUTPUT_DIR / "clean" / f"clean_{name}.grim")
    target.parent.mkdir(parents=True, exist_ok=True)
    difference = step.coherent_subtract(clean)
    difference.save(str(target))
    print(f"{name}: saved {target.name}", flush=True)
    return difference


def vv_power(dataset):
    return np.asarray(dataset.power[0, 0, :, dataset.polarizations.tolist().index("VV")], float)


bare = vv_power(run_case("bare_metal", None))
rows = [["material", "thickness_in"] + [f"{f:g} GHz" for f in FREQUENCIES] + ["band average"]]
for label, material_file in MATERIALS.items():
    for thickness in THICKNESSES_IN:
        power = vv_power(run_case(f"{label}_{thickness:.3f}in", dict(thickness_in=thickness, file=str(material_file))))
        rows.append([label, thickness] + [f"{v:.1f}" for v in 10 * np.log10(power / bare)]
                    + [f"{10 * np.log10(power.mean() / bare.mean()):.1f}"])
with open(OUTPUT_DIR / "scoreboard.csv", "w", newline="") as handle:
    csv.writer(handle).writerows(rows)
print(f"scoreboard -> {OUTPUT_DIR / 'scoreboard.csv'}")
