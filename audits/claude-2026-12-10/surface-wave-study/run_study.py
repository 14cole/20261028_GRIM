"""Run every shape x material in study_config.py and save one dataset per case.

python run_study.py                 run everything that is not already in OUTPUT_DIR
python run_study.py --force         re-run everything
python run_study.py --only teardrop:pec,teardrop:lossy_diel

Each case writes  <OUTPUT_DIR>/<shape>__<material>.npz  with
    frequencies_ghz [F], angles_deg [A], VV [F, A] and HH [F, A] (complex amplitude), VV_db, HH_db (2-D RCS, dB)
and a .json beside it (panels, order, certified, time, warnings). summary.csv lists all cases.
VV = electric field in the plane of the cut (the polarization that carries surface waves on a conductor); HH = along the axis."""
import sys, json, time, csv
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import study_config as C
from build_geometry import write_geo


def ghost_root():
    import os
    root = os.environ.get("GHOST_ROOT") or C.GHOST_ROOT
    if root:
        return Path(root).expanduser().resolve()
    for parent in HERE.parents:
        if (parent / "tools" / "GHOST" / "ghost_backend").is_dir():
            return parent / "tools" / "GHOST"
    raise SystemExit("Set GHOST_ROOT in study_config.py to the folder that contains ghost_backend.")


def solve(geo, base_dir):
    from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
    from ghost_backend.execution import options as opt
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.linalg.refined_lu import linear_precision
    from ghost_backend.twod import solver as S
    snap = build_geometry_snapshot(*parse_geometry(Path(geo).read_text()))
    kw = dict(geometry_snapshot=snap, frequencies_ghz=[float(f) for f in C.FREQUENCIES_GHZ],
              elevations_deg=[float(a) for a in C.ANGLES_DEG], geometry_units="inches", material_base_dir=str(base_dir))
    if C.MESH == "automatic":
        o = opt.validate_options(dict(opt.EFFICIENT_DEFAULTS, ram_budget_gib=C.RAM_BUDGET_GIB))
        fn, certified = S.solve_monostatic_rcs_2d_certified, True
    elif C.MESH == "specified":
        from ghost_backend.runs.controls import specified_mesh_snapshot
        o = opt.validate_options(dict(opt.EFFICIENT_DEFAULTS, mesh_strategy="global", basis_order=int(C.BASIS_ORDER),
                                      enforce_mesh_density=False, ram_budget_gib=C.RAM_BUDGET_GIB))
        kw["geometry_snapshot"] = specified_mesh_snapshot(snap, {"panels_per_wavelength": int(C.PANELS_PER_WAVELENGTH)})
        fn, certified = S.solve_monostatic_rcs_2d_survey, False
    else:
        raise SystemExit('MESH must be "automatic" or "specified".')
    with opt.cpu_allocation_scope(int(C.THREADS)), opt.execution_scope(o, limit_blas=True), linear_precision("double"):
        return run_fresh(fn, kw, o, "double", certified, frequency_workers="auto")


def grids(result):
    F, A = [float(f) for f in C.FREQUENCIES_GHZ], [float(a) for a in C.ANGLES_DEG]
    fi = {round(f, 9): i for i, f in enumerate(F)}; ai = {round(a, 9): i for i, a in enumerate(A)}
    out = {}
    for pol in ("VV", "HH"):
        amp = np.full((len(F), len(A)), np.nan, complex); db = np.full((len(F), len(A)), np.nan)
        for row in result["co_solved_samples"][pol]:
            angle = row["elevation_deg"] if "elevation_deg" in row else row["theta_inc_deg"]
            i, j = fi[round(float(row["frequency_ghz"]), 9)], ai[round(float(angle), 9)]
            amp[i, j] = complex(row["rcs_amp_real"], row["rcs_amp_imag"]); db[i, j] = float(row["rcs_db"])
        if np.isnan(db).any():
            raise RuntimeError(f"{pol}: {int(np.isnan(db).sum())} samples missing from the result")
        out[pol], out[pol + "_db"] = amp, db
    return F, A, out


def main():
    args = sys.argv[1:]; force = "--force" in args
    only = set(args[args.index("--only") + 1].split(",")) if "--only" in args else None
    sys.path.insert(0, str(ghost_root()))
    import os
    out = (HERE / os.environ.get("STUDY_OUTPUT_DIR", C.OUTPUT_DIR)).resolve(); (out / "geo").mkdir(parents=True, exist_ok=True)
    if C.BASELINE not in C.MATERIALS:
        raise SystemExit("BASELINE must name an entry of MATERIALS.")
    cases = [(s, m) for s in C.SHAPES for m in C.MATERIALS if only is None or f"{s}:{m}" in only]
    for n, (shape, name) in enumerate(cases, 1):
        tag = f"{shape}__{name}"; target = out / (tag + ".npz")
        if target.exists() and not force:
            print(f"[{n}/{len(cases)}] {tag}: already done (use --force to redo)"); continue
        print(f"[{n}/{len(cases)}] {tag}: solving {len(C.FREQUENCIES_GHZ)} frequencies x {len(C.ANGLES_DEG)} angles …", flush=True)
        record = dict(shape=shape, material=name, spec=C.MATERIALS[name], mesh=C.MESH)
        t = time.monotonic()
        try:
            geo = write_geo(out / "geo" / (tag + ".geo"), shape, C.MATERIALS[name], radius=C.CAP_RADIUS_IN,
                            half_angle_deg=C.TIP_HALF_ANGLE_DEG, step_deg=C.ARC_STEP_DEG, config_dir=HERE,
                            frequencies_ghz=C.FREQUENCIES_GHZ)
            result = solve(geo, geo.parent)
            F, A, g = grids(result); m = result["metadata"]
            record.update(ok=True, seconds=round(time.monotonic() - t, 1), panels=m.get("panel_count"), order=m.get("polynomial_degree"),
                          certified=bool(m.get("mesh_convergence_certified")), backend=m.get("linear_backend"),
                          warnings=[str(w)[:300] for w in (m.get("warnings") or [])])
            np.savez_compressed(target, frequencies_ghz=np.array(F), angles_deg=np.array(A), **g)
            print(f"      done in {record['seconds']} s, panels {record['panels']}, P{record['order']}, certified {record['certified']}")
        except Exception as exc:                                   # keep going; the failure is recorded
            record.update(ok=False, seconds=round(time.monotonic() - t, 1), error=f"{type(exc).__name__}: {exc}"[:800])
            print("      FAILED:", record["error"])
            if "condition_est_max" in record["error"] and C.MATERIALS[name].get("kind") == "coating":
                print('      Hint: GHOST could not solve this drawn coating reliably. Add  model="impedance"  to this material to use its equivalent surface impedance.')
        (out / (tag + ".json")).write_text(json.dumps(record, indent=1, default=str))
    rows = [json.loads(p.read_text()) for p in sorted(out.glob("*__*.json"))]
    with open(out / "summary.csv", "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["shape", "material", "ok", "certified", "panels", "order", "seconds", "error"])
        for r in rows:
            w.writerow([r["shape"], r["material"], r.get("ok"), r.get("certified"), r.get("panels"), r.get("order"), r.get("seconds"), r.get("error", "")])
    print("Wrote", out / "summary.csv")


if __name__ == "__main__":
    main()
