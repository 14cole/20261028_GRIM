"""Step and clean cylinder with an impedance surface, swept over resistance, reactance and frequency.
No command line: edit the settings and run   python ibc_sweep.py

For every (resistance, reactance) it writes one .grim file (all frequencies) into each of
    OUTPUT_DIR/step/step_<R>_<X>.grim
    OUTPUT_DIR/clean/clean_<R>_<X>.grim
    OUTPUT_DIR/subtraction/subtraction_<R>_<X>.grim      (step - clean, coherent)
R = 0, X = 0 is bare metal. Cases already in subtraction/ are skipped.
The solve is the same single-mesh, uncertified solve as run_local_monostatic_exploratory.py.
"""
import sys, tempfile
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent

# ---------------- settings ----------------
REPO_ROOT = r"C:\path\to\repository"        # folder that contains GRIM_Backend and tools
CLEAN_GEO = HERE / "geometry" / "ibc_clean.geo"
STEP_GEO = HERE / "geometry" / "ibc_step.geo"
OUTPUT_DIR = HERE / "ibc_output"

#              start  stop   step     (stop is included)
RESISTANCE = (0.0, 400.0, 100.0)      # ohms
REACTANCE = (-200.0, 400.0, 100.0)    # ohms; positive = inductive (a thin coating on metal)
FREQUENCY_GHZ = (4.0, 12.0, 2.0)

AZIMUTHS_DEG = [0.0]                  # the step is at 180 deg, so 0 deg keeps it in the shadow
GEOMETRY_UNITS = "inches"
BASIS_ORDER = 2
PANELS_PER_WAVELENGTH = 10
# ------------------------------------------

sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(REPO_ROOT) / "tools" / "GHOST"))
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.runs.exploratory import select_exploratory_mesh
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.io.grim import export_result_to_grim
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.io.loaders import load_dataset


def values(start, stop, step):
    return [round(float(v), 9) + 0.0 for v in np.arange(start, stop + step / 2, step)]


def solve(geo_file, resistance, reactance, output):
    """Solve one body at every frequency and save one .grim file."""
    text = Path(geo_file).read_text()
    lines = text.splitlines()
    row = [i for i, line in enumerate(lines) if line.startswith("10 constant")]
    if len(row) != 1:
        raise SystemExit(f'{geo_file}: expected one "10 constant R X 0 0" row under IBCS_Resistances.')
    lines[row[0]] = f"10 constant {resistance:g} {reactance:g} 0 0"
    snapshot = build_geometry_snapshot(*parse_geometry("\n".join(lines) + "\n"))
    grids = []
    with tempfile.TemporaryDirectory() as temp:
        for frequency in values(*FREQUENCY_GHZ):
            mesh, options, _ = select_exploratory_mesh(
                snapshot, frequency, mesh_mode="global", geometry_units=GEOMETRY_UNITS,
                material_base_dir=str(Path(geo_file).parent), factorization="dense",
                panels_per_wavelength=PANELS_PER_WAVELENGTH, basis_order=BASIS_ORDER, mesh_grading=False)
            with linear_precision("double"):
                result = solve_monostatic_rcs_2d(
                    geometry_snapshot=mesh, frequencies_ghz=[frequency], elevations_deg=AZIMUTHS_DEG,
                    geometry_units=GEOMETRY_UNITS, material_base_dir=str(Path(geo_file).parent),
                    strict_quality_gate=False, compute_condition_number=False, execution_options=options)
            written = export_result_to_grim(result, str(Path(temp) / f"{frequency:g}GHz.grim"))
            grids.append(load_dataset(written[0]))
        joined = RcsGrid.join_many(*grids) if len(grids) > 1 else grids[0]      # concatenate the frequencies
        output.parent.mkdir(parents=True, exist_ok=True)
        joined.save(str(output))
    return joined


cases = [(r, x) for r in values(*RESISTANCE) for x in values(*REACTANCE)]
for n, (r, x) in enumerate(cases, 1):
    name = f"{r}_{x}.grim"
    target = OUTPUT_DIR / "subtraction" / f"subtraction_{name}"
    if target.exists():
        print(f"[{n}/{len(cases)}] R {r:g}, X {x:g}: already done")
        continue
    step = solve(STEP_GEO, r, x, OUTPUT_DIR / "step" / f"step_{name}")
    clean = solve(CLEAN_GEO, r, x, OUTPUT_DIR / "clean" / f"clean_{name}")
    target.parent.mkdir(parents=True, exist_ok=True)
    step.coherent_subtract(clean).save(str(target))
    print(f"[{n}/{len(cases)}] R {r:g}, X {x:g}: saved {target.name}", flush=True)
