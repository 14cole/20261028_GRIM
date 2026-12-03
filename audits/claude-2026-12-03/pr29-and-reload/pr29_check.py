"""PR #29 check: one sweep through run_fresh, then the deferral record in three places.

  [REVIEW_REFUSE_GHZ=9.5] python pr29_check.py --root <tree> --geo results/thin1500.geo --out results/<name>
  python pr29_check.py --root <tree> --open <recovery folder> --out results/<name>      (open-only, e.g. a folder written by main)

Places: (1) solver_report_text(live result metadata); (2) solver_report_text(RecoveryRun.open(folder).result() metadata);
(3) the combined .grim written by export_run: its metadata JSON and solver_report_text of that."""
import argparse, json, os, sys, time, zipfile
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument("--root", required=True); ap.add_argument("--geo"); ap.add_argument("--open"); ap.add_argument("--out", required=True)
ap.add_argument("--freqs", default="9.0,9.5,10.0"); ap.add_argument("--budget", type=float, default=3.0); ap.add_argument("--workers", type=int, default=2)
a = ap.parse_args(); sys.path.insert(0, str(Path(a.root).resolve() / "tools" / "GHOST"))
import numpy as np
from ghost_backend.execution import options as opt
from ghost_backend.execution.recovery import RecoveryRun
from ghost_backend.runs.quality import solver_report_text
MARK = "deferred to the parent after worker memory errors"
rec = dict(argv=sys.argv[1:], refuse=os.environ.get("REVIEW_REFUSE_GHZ", ""))


def describe(label, metadata):
    text = solver_report_text(metadata); fx = metadata.get("frequency_execution") or {}
    lines = text.splitlines(); at = [i for i, line in enumerate(lines) if MARK in line]
    block = lines[at[0]:at[0] + 1 + len(fx.get("memory_deferrals") or [])] if at else []
    rec[label] = dict(header_lines=len(at), block=block, units_deferred_for_memory=fx.get("units_deferred_for_memory"),
                      memory_deferrals=fx.get("memory_deferrals"), has_frequency_execution="frequency_execution" in metadata,
                      message_occurrences={d["message"]: text.count(d["message"]) for d in (fx.get("memory_deferrals") or [])})
    Path(a.out + "." + label + ".report.txt").write_text(text)


def fields(result):
    out = {}
    for source, channel in (("VV", "TE"), ("HH", "TM")):
        out[channel] = np.array([complex(r["rcs_amp_real"], r["rcs_amp_imag"]) for r in result["co_solved_samples"][source]])
    return out


if a.open: folder = Path(a.open)
else:
    from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
    from ghost_backend.execution.options import cpu_allocation_scope, execution_scope, fresh_cpu_budget
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.linalg.refined_lu import linear_precision
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey as solve
    options = opt.validate_options(dict(opt.EFFICIENT_DEFAULTS, factorization="compressed", mesh_strategy="global", basis_order=1, mesh_grading=False, ram_budget_gib=a.budget))
    kwargs = dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(Path(a.geo).read_text())), frequencies_ghz=[float(x) for x in a.freqs.split(",")],
                  elevations_deg=[float(x) for x in range(0, 360, 2)], geometry_units="meters")
    root = Path(a.out + ".runs"); root.mkdir(parents=True, exist_ok=True); done = []; t0 = time.perf_counter()
    with cpu_allocation_scope(fresh_cpu_budget(interactive=False)), execution_scope(options, limit_blas=True), linear_precision("double"), compact_samples():
        recovery = RecoveryRun.create(root, kwargs, options, "double", False)
        live = run_fresh(solve, kwargs, options, "double", False, frequency_workers=a.workers, recovery=recovery,
                         on_frequency_complete=lambda f, r: done.append([float(f), round(time.perf_counter() - t0, 1), "worker" if r is None else "parent"]))
    rec.update(wall_seconds=time.perf_counter() - t0, published=done, mode=live["metadata"]["frequency_execution"].get("mode"),
               computed_frequencies=live["metadata"]["frequency_execution"].get("computed_frequencies"))
    describe("live", live["metadata"]); np.savez(a.out + ".live.npz", **fields(live)); folder = recovery.directory
rec["recovery_folder"] = str(folder)
run = RecoveryRun.open(folder); rec["manifest_state"] = run.manifest["state"]; rec["manifest_has_frequency_execution"] = "frequency_execution" in run.manifest
reopened = run.result(); describe("reopened", reopened["metadata"]); np.savez(a.out + ".reopened.npz", **fields(reopened))
try:
    from ghost_backend.execution.recovery_export import export_run
    from ghost_backend.io.solver_export import export_solver_result
    grim = Path(a.out + ".combined.grim").resolve()
    if grim.exists(): grim.unlink()
    paths = export_run(reopened, [str(grim)], lambda single, path: export_solver_result(single, path, source_path=str(a.geo or "review.geo"), history="review"))
    rec["export_paths"] = [str(p) for p in paths]
    with zipfile.ZipFile(grim) as z:
        rec["grim_members"] = len(z.namelist()); found = None
        import io
        if "solver_metadata_json.npy" in z.namelist():
            raw = str(np.load(io.BytesIO(z.read("solver_metadata_json.npy")), allow_pickle=False)[()]); data = json.loads(raw)
            meta = data if "run_recovery" in data else data.get("metadata", {})
            rec["grim_metadata_top_keys"] = sorted(data)[:12]
            if "run_recovery" in meta: found = ("solver_metadata_json.npy", meta)
        if found: rec["grim_metadata_member"] = found[0]; describe("grim", found[1]); rec["grim_raw_message_occurrences"] = {d["message"]: raw.count(d["message"]) for d in (found[1].get("frequency_execution", {}).get("memory_deferrals") or [])}
        else: rec["grim"] = "no metadata member with run_recovery found"
    after = RecoveryRun.open(folder); rec["manifest_state_after_export"] = after.manifest["state"]; describe("reopened_after_export", after.result()["metadata"])
except Exception as exc:
    import traceback; rec["export_error"] = type(exc).__name__ + ": " + str(exc)[:500]; rec["export_traceback"] = traceback.format_exc()[-1500:]
json.dump(rec, open(a.out + ".json", "w"), indent=1, default=str)
for k in ("published", "live", "reopened", "grim", "reopened_after_export", "export_error", "manifest_state", "manifest_state_after_export"):
    if k in rec: print(k, json.dumps(rec[k], default=str)[:700])
