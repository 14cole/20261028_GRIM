"""Solve the clean and stepped cylinder for PEC and every coating, at one look angle over the frequency sweep.

python run_study.py            PEC + everything in COATINGS
python run_study.py --map NAME PEC + the grid of MAPS[NAME] (e.g. mu_plane, impedance)
python run_study.py --force    redo cases that already exist

Each case writes <OUTPUT_DIR>/cases/<name>.npz:  frequencies_ghz, clean_VV, step_VV, clean_HH, step_HH
(complex amplitudes) and <name>.json. VV = electric field in the plane of the cut (carries the creeping wave);
HH = control."""
import sys, os, json, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import study_config as C
from build_geometry import write_geo


def ghost_root():
    root = os.environ.get("GHOST_ROOT") or C.GHOST_ROOT
    if root:
        return Path(root).expanduser().resolve()
    for parent in HERE.parents:
        if (parent / "tools" / "GHOST" / "ghost_backend").is_dir():
            return parent / "tools" / "GHOST"
    raise SystemExit("Set GHOST_ROOT in study_config.py to the folder that contains ghost_backend.")


def output_dir():
    return (HERE / os.environ.get("STUDY_OUTPUT_DIR", C.OUTPUT_DIR)).resolve()


def map_cases(name):
    """Grid cases of one map: {case_name: coating spec}."""
    m = C.MAPS[name]; (xk, xs), (yk, ys) = m["x"], m["y"]; out = {}
    for i, xv in enumerate(xs):
        for j, yv in enumerate(ys):
            if m["kind"] == "impedance":
                v = {xk: xv, yk: yv}
                spec = dict(thickness_in=m["thickness_in"], ohms=(v["resistance_ohm"], v["reactance_ohm"]))
            else:
                v = dict(m.get("fixed", {}), **{xk: xv, yk: yv})
                spec = dict(thickness_in=m["thickness_in"], eps=(v.get("eps_real", 1.0), v.get("eps_imag", 0.0)),
                            mu=(v.get("mu_real", 1.0), v.get("mu_imag", 0.0)))
            out[f"{name}_x{i}_y{j}"] = spec
    return out


def solve(geo):
    from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
    from ghost_backend.execution import options as opt
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.linalg.refined_lu import linear_precision
    from ghost_backend.runs.controls import specified_mesh_snapshot
    from ghost_backend.twod import solver as S
    snap = specified_mesh_snapshot(build_geometry_snapshot(*parse_geometry(Path(geo).read_text())),
                                   {"panels_per_wavelength": int(C.PANELS_PER_WAVELENGTH)})
    o = opt.validate_options(dict(opt.EFFICIENT_DEFAULTS, mesh_strategy="global", basis_order=int(C.BASIS_ORDER),
                                  factorization="dense", enforce_mesh_density=False, ram_budget_gib=C.RAM_BUDGET_GIB))
    freqs = [float(f) for f in C.FREQUENCIES_GHZ]
    kw = dict(geometry_snapshot=snap, frequencies_ghz=freqs, elevations_deg=[float(C.LOOK_ANGLE_DEG)],
              geometry_units="inches", material_base_dir=str(Path(geo).parent))
    with opt.cpu_allocation_scope(int(C.THREADS)), opt.execution_scope(o, limit_blas=True), linear_precision("double"):
        if C.QUALITY_GATE == "report":
            kw.update(strict_quality_gate=False, compute_condition_number=True)
            r = run_fresh(S.solve_monostatic_rcs_2d, kw, o, "double", False, frequency_workers="auto")
            cond = r["metadata"].get("condition_est_max")
            if cond is not None and cond > C.CONDITION_LIMIT:
                raise ValueError(f"condition estimate {cond:.3g} exceeds CONDITION_LIMIT {C.CONDITION_LIMIT:g}; result not kept")
        elif C.QUALITY_GATE == "strict":
            r = run_fresh(S.solve_monostatic_rcs_2d_survey, kw, o, "double", False, frequency_workers="auto")
        else:
            raise SystemExit('QUALITY_GATE must be "strict" or "report".')
    out = {}
    for pol in ("VV", "HH"):
        by_f = {round(float(x["frequency_ghz"]), 9): complex(x["rcs_amp_real"], x["rcs_amp_imag"]) for x in r["co_solved_samples"][pol]}
        out[pol] = np.array([by_f[round(f, 9)] for f in freqs])
    return out, r["metadata"]


def main():
    args = sys.argv[1:]; force = "--force" in args
    sys.path.insert(0, str(ghost_root()))
    out = output_dir(); (out / "cases").mkdir(parents=True, exist_ok=True)
    cases = {"pec": None}
    if "--map" in args:
        name = args[args.index("--map") + 1] if len(args) > args.index("--map") + 1 else ""
        if name not in C.MAPS:
            raise SystemExit("Use --map with one of: " + ", ".join(C.MAPS))
        cases.update(map_cases(name))
    else:
        cases.update(C.COATINGS)
    geom = dict(radius=C.RADIUS_IN, step_angle=C.STEP_ANGLE_DEG, ramp_span=C.RAMP_SPAN_DEG, arc_step=C.ARC_STEP_DEG)
    for n, (name, coating) in enumerate(cases.items(), 1):
        target = out / "cases" / (name + ".npz")
        if target.exists() and not force:
            print(f"[{n}/{len(cases)}] {name}: already done"); continue
        rec = dict(name=name, coating=coating, step_height_in=C.STEP_HEIGHT_IN, radius_in=C.RADIUS_IN,
                   basis_order=C.BASIS_ORDER, panels_per_wavelength=C.PANELS_PER_WAVELENGTH)
        t = time.monotonic()
        try:
            data = {}
            for body, h in (("clean", 0.0), ("step", C.STEP_HEIGHT_IN)):
                geo = write_geo(out / "geo" / f"{name}__{body}.geo", step_height=h, coating=coating, config_dir=HERE, **geom)
                fields, meta = solve(geo)
                rec[body + "_panels"] = meta.get("panel_count")
                rec["condition_est_max"] = max(rec.get("condition_est_max") or 0.0, float(meta.get("condition_est_max") or 0.0))
                rec[body + "_warnings"] = [str(w)[:200] for w in (meta.get("warnings") or []) if "SURVEY" not in str(w)]
                for pol in fields:
                    data[f"{body}_{pol}"] = fields[pol]
            np.savez(target, frequencies_ghz=np.array(C.FREQUENCIES_GHZ, float), **data)
            rec.update(ok=True, seconds=round(time.monotonic() - t, 1))
            print(f"[{n}/{len(cases)}] {name}: done in {rec['seconds']} s (panels {rec['clean_panels']}/{rec['step_panels']})", flush=True)
        except Exception as exc:
            rec.update(ok=False, seconds=round(time.monotonic() - t, 1), error=f"{type(exc).__name__}: {exc}"[:600])
            print(f"[{n}/{len(cases)}] {name}: FAILED {rec['error']}", flush=True)
        (out / "cases" / (name + ".json")).write_text(json.dumps(rec, indent=1, default=str))


if __name__ == "__main__":
    main()
