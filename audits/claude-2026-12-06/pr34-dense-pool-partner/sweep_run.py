"""One fresh multi-frequency sweep with frequency workers, traced.  Run under launch.py (true return code, process-tree RSS).
python sweep_run.py <root> <geo> <f1,f2,..> <out> --budget GIB --workers N --store recovery|memory [--mode dense] [--certified]
Writes <out>.events.jsonl (fsynced: start, each completed frequency with its metadata, end), <out>.json, <out>.npz (fields)."""
import argparse, json, os, sys, time, traceback
from pathlib import Path
T = time.monotonic()
p = argparse.ArgumentParser(); p.add_argument("root"); p.add_argument("geo"); p.add_argument("freqs"); p.add_argument("out")
p.add_argument("--budget", type=float, required=True); p.add_argument("--workers", type=int, required=True)
p.add_argument("--store", choices=("recovery", "memory"), required=True); p.add_argument("--mode", default="dense")
p.add_argument("--certified", action="store_true"); p.add_argument("--step", type=float, default=2.0)
a = p.parse_args()
if __name__ == "__main__":
    sys.path.insert(0, str(Path(a.root) / "tools/GHOST"))
    import numpy as np
    from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
    from ghost_backend.execution import options as opt
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.execution.recovery import RecoveryRun
    from ghost_backend.linalg.refined_lu import linear_precision
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.twod import solver as S
    ev = open(a.out + ".events.jsonl", "w")
    def record(event, **kw):
        ev.write(json.dumps(dict(t=round(time.monotonic() - T, 3), event=event, **kw), default=str) + "\n"); ev.flush(); os.fsync(ev.fileno())
    freqs = [float(x) for x in a.freqs.split(",")]
    angles = [float(x) for x in np.arange(0.0, 360.0, a.step)]
    kwargs = dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(Path(a.geo).read_text())), frequencies_ghz=freqs,
                  elevations_deg=angles, geometry_units="meters")
    options = opt.validate_options(dict(opt.EFFICIENT_DEFAULTS, factorization=a.mode, ram_budget_gib=a.budget))
    solve = S.solve_monostatic_rcs_2d_certified if a.certified else S.solve_monostatic_rcs_2d
    recovery = None
    KEEP = ("frequency_worker", "linear_backend", "panel_count", "polynomial_degree", "condition_est_max", "residual_norm_max", "warnings",
            "mesh_convergence_certified", "dense_mesh_rejections", "linear_precision", "dense_memory", "paired_assembly")
    def slim(meta):
        out = {k: meta.get(k) for k in KEEP if k in meta}
        out["quality_gate_passed"] = (meta.get("quality_gate") or {}).get("passed")
        rp = meta.get("runtime_profile") or {}
        out["stage_calls"] = rp.get("stage_calls"); out["stage_seconds"] = {k: round(v, 2) for k, v in (rp.get("stage_seconds") or {}).items()}
        out["worker_peak_rss"] = rp.get("sampled_peak_process_rss_bytes"); out["wall_seconds"] = rp.get("wall_seconds")
        am = meta.get("adaptive_mesh") or {}
        if am: out["adaptive_steps"] = [{k: s.get(k) for k in ("panels", "degree", "backend", "status", "error_type")} for s in (am.get("steps") or [])]
        mc = meta.get("mesh_convergence")
        if mc: out["mesh_convergence"] = mc if len(json.dumps(mc, default=str)) < 1500 else str(mc)[:1500]
        return out
    def done(frequency, result):
        if result is None and recovery is not None:
            result = recovery.load(frequency)
        record("frequency_done", frequency=frequency, **slim((result or {}).get("metadata", {})))
    # Log every unit handed to the worker pool: time, frequency and the RAM booking it carries (parent side only).
    from ghost_backend.execution import frequency_sweep as FS
    class LoggingPool(FS.ProcessPoolExecutor):
        def submit(self, fn, payload, *args, **kw):
            record("submit", frequency=payload.get("frequency"), memory_gib=payload.get("memory_gib"), cpus=payload.get("cpus"),
                   spool=payload.get("temporary_disk_bytes"), paired_memory_gib=payload.get("paired_memory_gib"))
            return super().submit(fn, payload, *args, **kw)
    FS.ProcessPoolExecutor = LoggingPool
    rec = dict(root=a.root, geometry=a.geo, frequencies=freqs, budget=a.budget, workers=a.workers, store=a.store, mode=a.mode, certified=a.certified, angles=len(angles))
    record("start", **rec)
    try:
        with opt.cpu_allocation_scope(4), opt.execution_scope(options, limit_blas=True), linear_precision("double"), compact_samples():
            if a.store == "recovery":
                recovery = RecoveryRun.create(a.out + ".recovery", kwargs, options, "double", a.certified)
            result = run_fresh(solve, kwargs, options, "double", a.certified, frequency_workers=a.workers, recovery=recovery, on_frequency_complete=done)
            record("sweep_returned")
            m = result["metadata"]
            rec.update(outcome="published", frequency_execution=m.get("frequency_execution"), warnings=m.get("warnings"))
            fields = {}
            for name, ch in (("TE", "VV"), ("TM", "HH")):
                rows = list(result["co_solved_samples"][ch])
                for f in freqs:
                    sel = [r for r in rows if abs(float(r["frequency_ghz"]) - f) < 1e-9]
                    fields[f"{name}_{f:g}"] = np.array([complex(r["rcs_amp_real"], r["rcs_amp_imag"]) for r in sel])
            np.savez(a.out + ".npz", **fields); rec["field_counts"] = {k: int(v.size) for k, v in fields.items()}
    except BaseException as exc:
        rec.update(outcome="raised", error=type(exc).__name__, message=str(exc)[:3000], traceback=traceback.format_exc()[-6000:])
    rec["wall_seconds"] = time.monotonic() - T
    Path(a.out + ".json").write_text(json.dumps(rec, indent=1, default=str)); record("end", outcome=rec["outcome"], error=rec.get("error"))
    print(a.out, rec["outcome"], rec.get("error", ""), str(rec.get("message", ""))[:300], "| %.0f s" % rec["wall_seconds"])
