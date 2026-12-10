"""Material sweep for the creeping-wave step study.  No command line: edit the settings below and run
    python sweep_materials.py

For every (eps_real, eps_imag, mu_real, mu_imag) in the bounds it puts that material into the coating of
the clean and the stepped cylinder, solves both at one look angle over the frequency list, and writes

    OUTPUT_DIR/clean/<material>.csv         clean cylinder
    OUTPUT_DIR/step/<material>.csv          stepped cylinder
    OUTPUT_DIR/subtracted/<material>.csv    stepped - clean  (coherent, complex)
    OUTPUT_DIR/sweep_log.csv                one line per material: status, conditioning, seconds

<material> = er<eps_real>_ei<eps_imag>_mr<mu_real>_mi<mu_imag>, e.g. er15.000_ei-1.000_mr2.000_mi-1.500
The bare-metal pair is written as pec.csv (the reference for the heat maps).
Columns: frequency_ghz, VV_real, VV_imag, HH_real, HH_imag   (complex scattering amplitude).
VV = electric field in the plane of the cut; this is the polarization that carries the creeping wave.

Loss is a NEGATIVE imaginary part (GHOST convention): eps = 15 - 1j is eps_real 15, eps_imag -1.
Materials already in OUTPUT_DIR/subtracted are skipped, so the sweep can be stopped and restarted.
"""
import csv, itertools, sys, tempfile, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent

# ------------------------------------------------------------------ settings
GHOST_ROOT = None                      # folder that contains ghost_backend; None = find it above this file

CLEAN_GEO = HERE / "geometry" / "coated_clean.geo"      # coated cylinder, no step (0.030 in coating)
STEP_GEO = HERE / "geometry" / "coated_step.geo"        # coated cylinder with the step on the back
PEC_CLEAN_GEO = HERE / "geometry" / "pec_clean.geo"     # bare-metal reference pair; set both to None to skip
PEC_STEP_GEO = HERE / "geometry" / "pec_step.geo"
GEOMETRY_UNITS = "inches"
MATERIAL_FLAG = 1                      # the row "1 eps_re eps_im mu_re mu_im" under Dielectrics: is replaced

OUTPUT_DIR = HERE / "sweep_output"

#            start  stop  step      (stop is included; step 0 = just the start value)
EPS_REAL = (15.0, 15.0, 0.0)
EPS_IMAG = (-1.0, -1.0, 0.0)
MU_REAL = (1.0, 5.0, 1.0)
MU_IMAG = (0.0, -4.0, -1.0)

FREQUENCIES_GHZ = [4.0, 6.0, 8.0, 10.0, 12.0]
LOOK_ANGLE_DEG = 0.0                   # the step is at 180 deg, so 0 deg keeps it in the shadow

BASIS_ORDER = 2                        # P2
PANELS_PER_WAVELENGTH = 10
THREADS = 4
RAM_BUDGET_GIB = 10
CONDITION_LIMIT = 1.0e7                # GHOST's own limit is 1e6; thin high-index coatings sit at 1e6-1e7.
#                                        Results above this are not saved. Use 1.0e6 for GHOST's limit.
# ---------------------------------------------------------------------------


def values(bounds):
    start, stop, step = (float(v) for v in bounds)
    if step == 0.0 or start == stop:
        return [start]
    if (stop - start) * step < 0:
        raise SystemExit(f"Bounds {bounds}: the step has the wrong sign to get from start to stop.")
    count = int(np.floor((stop - start) / step + 1e-9)) + 1
    return [round(start + i * step, 9) + 0.0 for i in range(count)]


def material_name(er, ei, mr, mi):
    return f"er{er:.3f}_ei{ei:.3f}_mr{mr:.3f}_mi{mi:.3f}"


def find_ghost():
    if GHOST_ROOT:
        return Path(GHOST_ROOT).expanduser().resolve()
    for parent in HERE.parents:
        for candidate in (parent, parent / "tools" / "GHOST"):
            if (candidate / "ghost_backend").is_dir():
                return candidate
    raise SystemExit("Set GHOST_ROOT at the top of this script to the folder that contains ghost_backend.")


def geometry_with_material(geo_path, material):
    """Text of the geometry file with the MATERIAL_FLAG row under 'Dielectrics:' replaced."""
    lines = Path(geo_path).read_text().splitlines()
    inside = False; replaced = False
    for i, line in enumerate(lines):
        word = line.strip()
        if word.endswith(":") and " " not in word:
            inside = word == "Dielectrics:"
        elif inside and word.split()[:1] == [str(MATERIAL_FLAG)]:
            lines[i] = f"{MATERIAL_FLAG} {material[0]:.9g} {material[1]:.9g} {material[2]:.9g} {material[3]:.9g}"
            replaced = True
    if not replaced:
        raise SystemExit(f"{geo_path}: no row starting with {MATERIAL_FLAG} under 'Dielectrics:' to replace.")
    return "\n".join(lines) + "\n"


def solve(geo_text):
    """Monostatic 2-D solve at LOOK_ANGLE_DEG. Returns {VV: complex array, HH: complex array}, conditioning."""
    from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
    from ghost_backend.execution import options as opt
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.linalg.refined_lu import linear_precision
    from ghost_backend.runs.controls import specified_mesh_snapshot
    from ghost_backend.twod import solver as S
    snapshot = specified_mesh_snapshot(build_geometry_snapshot(*parse_geometry(geo_text)),
                                       {"panels_per_wavelength": int(PANELS_PER_WAVELENGTH)})
    options = opt.validate_options(dict(opt.EFFICIENT_DEFAULTS, mesh_strategy="global", basis_order=int(BASIS_ORDER),
                                        factorization="dense", enforce_mesh_density=False, ram_budget_gib=RAM_BUDGET_GIB))
    freqs = [float(f) for f in FREQUENCIES_GHZ]
    kw = dict(geometry_snapshot=snapshot, frequencies_ghz=freqs, elevations_deg=[float(LOOK_ANGLE_DEG)],
              geometry_units=GEOMETRY_UNITS, material_base_dir=tempfile.gettempdir(),
              strict_quality_gate=False, compute_condition_number=True)
    with opt.cpu_allocation_scope(int(THREADS)), opt.execution_scope(options, limit_blas=True), linear_precision("double"):
        result = run_fresh(S.solve_monostatic_rcs_2d, kw, options, "double", False, frequency_workers="auto")
    condition = float(result["metadata"].get("condition_est_max") or 0.0)
    if condition > CONDITION_LIMIT:
        raise ValueError(f"conditioning estimate {condition:.3g} is above CONDITION_LIMIT {CONDITION_LIMIT:g}")
    fields = {}
    for pol in ("VV", "HH"):
        by_f = {round(float(s["frequency_ghz"]), 9): complex(s["rcs_amp_real"], s["rcs_amp_imag"])
                for s in result["co_solved_samples"][pol]}
        fields[pol] = np.array([by_f[round(f, 9)] for f in freqs])
    return fields, condition


def save(path, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["frequency_ghz", "VV_real", "VV_imag", "HH_real", "HH_imag"])
        for i, f in enumerate(FREQUENCIES_GHZ):
            writer.writerow([f"{float(f):g}"] + [f"{v:.12e}" for pol in ("VV", "HH")
                                                  for v in (fields[pol][i].real, fields[pol][i].imag)])


def run_pair(name, clean_text, step_text):
    """Solve both bodies and write the three files. Returns (status, conditioning)."""
    clean, c1 = solve(clean_text)
    step, c2 = solve(step_text)
    save(OUTPUT_DIR / "clean" / f"{name}.csv", clean)
    save(OUTPUT_DIR / "step" / f"{name}.csv", step)
    save(OUTPUT_DIR / "subtracted" / f"{name}.csv", {pol: step[pol] - clean[pol] for pol in clean})
    return "ok", max(c1, c2)


def main():
    sys.path.insert(0, str(find_ghost()))
    try:                                              # stop now, not once per material, if GHOST is missing or too old
        from ghost_backend.runs.controls import specified_mesh_snapshot  # noqa: F401
    except ImportError as exc:
        raise SystemExit(f"GHOST at {find_ghost()} cannot be used ({exc}). It must include the fixed-order "
                         "specified-mesh solver (main at or after PR #42).")
    jobs = []
    if PEC_CLEAN_GEO and PEC_STEP_GEO:
        jobs.append(("pec", None))
    for er, ei, mr, mi in itertools.product(values(EPS_REAL), values(EPS_IMAG), values(MU_REAL), values(MU_IMAG)):
        jobs.append((material_name(er, ei, mr, mi), (er, ei, mr, mi)))
    print(f"{len(jobs)} cases, {len(FREQUENCIES_GHZ)} frequencies each -> {OUTPUT_DIR}")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    log_path = OUTPUT_DIR / "sweep_log.csv"
    if not log_path.exists():
        log_path.write_text("material,status,condition_estimate,seconds,message\n")
    for n, (name, material) in enumerate(jobs, 1):
        if (OUTPUT_DIR / "subtracted" / f"{name}.csv").exists():
            print(f"[{n}/{len(jobs)}] {name}: already done"); continue
        started = time.monotonic(); condition = ""; message = ""
        try:
            if material is None:
                status, condition = run_pair(name, Path(PEC_CLEAN_GEO).read_text(), Path(PEC_STEP_GEO).read_text())
            else:
                status, condition = run_pair(name, geometry_with_material(CLEAN_GEO, material),
                                             geometry_with_material(STEP_GEO, material))
            condition = f"{condition:.3g}"
        except Exception as exc:                      # a refused material must not stop the sweep
            status = "failed"; message = f"{type(exc).__name__}: {exc}".replace("\n", " ").replace(",", ";")[:300]
        seconds = time.monotonic() - started
        with open(log_path, "a") as handle:
            handle.write(f"{name},{status},{condition},{seconds:.1f},{message}\n")
        print(f"[{n}/{len(jobs)}] {name}: {status} in {seconds:.1f} s {message}", flush=True)


if __name__ == "__main__":
    main()
