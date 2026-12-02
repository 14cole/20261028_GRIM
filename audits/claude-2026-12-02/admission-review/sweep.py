"""One frequency sweep through the desktop's entry point, in this (fresh) process.

  python sweep.py --root <tree> --geo <file.geo> --freqs 2.0,2.2 --out <prefix> [--factorization dense|compressed]
        [--basis 1] [--storage auto|disk|memory] [--tmp <dir>] [--workers 1|2|auto] [--budget <GiB>] [--no-interactive]

Mirrors ghost_backend/ui/solver.py: cpu_allocation_scope(fresh_cpu_budget(interactive)), execution_scope(options,
limit_blas=True), linear_precision, compact_samples, then run_fresh(solve_monostatic_rcs_2d_survey, ...) with a
run-owned RecoveryRun.  Writes <prefix>.json (record) and <prefix>.npz (fields of whatever was returned or recovered)."""
import argparse, json, os, shutil, sys, threading, time, traceback
from pathlib import Path
T0 = time.perf_counter()
ap = argparse.ArgumentParser()
ap.add_argument("--root", required=True); ap.add_argument("--geo", required=True); ap.add_argument("--freqs", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--factorization", default="dense"); ap.add_argument("--basis", type=int, default=1); ap.add_argument("--storage", default="auto")
ap.add_argument("--tmp", default=""); ap.add_argument("--workers", default="auto"); ap.add_argument("--budget", type=float, default=None)
ap.add_argument("--no-interactive", action="store_true"); ap.add_argument("--grading", action="store_true")
a = ap.parse_args()
sys.path.insert(0, str(Path(a.root).resolve() / "tools" / "GHOST"))
import numpy as np


def tree():
    """(process count, summed RSS bytes) of this process and its descendants, from /proc."""
    me = os.getpid(); parent = {}; rss = {}
    for p in os.listdir("/proc"):
        if not p.isdigit(): continue
        try:
            s = open(f"/proc/{p}/stat").read(); r = s[s.rindex(")") + 2:].split(); parent[int(p)] = int(r[1]); rss[int(p)] = int(r[21]) * 4096
        except (OSError, ValueError): pass
    keep = {me}; grew = True
    while grew:
        grew = False
        for p, q in parent.items():
            if q in keep and p not in keep: keep.add(p); grew = True
    return len(keep), sum(rss.get(p, 0) for p in keep)


class Sampler(threading.Thread):
    def __init__(self, tmp):
        super().__init__(daemon=True); self.tmp = tmp; self.stop = threading.Event(); self.peak_rss = 0; self.peak_procs = 0; self.min_free = None; self.max_files = 0; self.timeline = []
    def run(self):
        last = None
        while not self.stop.wait(0.05):
            n, r = tree(); self.peak_rss = max(self.peak_rss, r); self.peak_procs = max(self.peak_procs, n); free = files = None
            if self.tmp:
                try: free = shutil.disk_usage(self.tmp).free; files = len(os.listdir(self.tmp))
                except OSError: pass
                if free is not None: self.min_free = free if self.min_free is None else min(self.min_free, free); self.max_files = max(self.max_files, files or 0)
            key = (n, None if free is None else free >> 26)
            if key != last: self.timeline.append([round(time.perf_counter() - T0, 2), n, round(r / 2**20), None if free is None else round(free / 2**20)]); last = key


rec = dict(argv=sys.argv[1:], pid=os.getpid(), cpus=os.cpu_count(), affinity=len(os.sched_getaffinity(0)))
free0 = shutil.disk_usage(a.tmp).free if a.tmp else None; rec["scratch_free_before_mib"] = None if free0 is None else free0 / 2**20
sampler = Sampler(a.tmp); sampler.start(); fields = {}; done = []; messages = []
try:
    from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
    from ghost_backend.execution import options as opt
    from ghost_backend.execution.options import cpu_allocation_scope, execution_scope, fresh_cpu_budget
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.execution.recovery import RecoveryRun
    from ghost_backend.linalg.refined_lu import linear_precision
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey as solve
    snap = build_geometry_snapshot(*parse_geometry(Path(a.geo).read_text())); freqs = [float(x) for x in a.freqs.split(",")]
    options = dict(opt.EFFICIENT_DEFAULTS, factorization=a.factorization, mesh_strategy="global", basis_order=a.basis, mesh_grading=bool(a.grading),
                   dense_residual_storage=a.storage, temporary_directory=a.tmp, ram_budget_gib=a.budget)
    options = opt.validate_options(options); rec["options"] = options
    kwargs = dict(geometry_snapshot=snap, frequencies_ghz=freqs, elevations_deg=[float(x) for x in np.arange(0.0, 360.0, 2.0)], geometry_units="meters",
                  progress_callback=lambda d, t, m: (messages.append([round(time.perf_counter() - T0, 2), str(m)[:160]]) if not messages or messages[-1][1] != str(m)[:160] else None))
    workers = a.workers if a.workers == "auto" else int(a.workers); recovery_root = Path(a.out + ".runs"); recovery_root.mkdir(parents=True, exist_ok=True)
    try: interactive = dict(interactive=not a.no_interactive); budget = fresh_cpu_budget(**interactive)
    except TypeError: budget = fresh_cpu_budget()                                    # older signature
    rec["cpu_budget"] = budget
    with cpu_allocation_scope(budget), execution_scope(options, limit_blas=True), linear_precision("double"), compact_samples():
        recovery = RecoveryRun.create(recovery_root, kwargs, options, "double", False); rec["recovery_directory"] = str(recovery.directory)
        def on_done(frequency, result): done.append([float(frequency), round(time.perf_counter() - T0, 2), result is None])
        t1 = time.perf_counter()
        try:
            result = run_fresh(solve, kwargs, options, "double", False, frequency_workers=workers, recovery=recovery, on_frequency_complete=on_done)
            rec.update(outcome="returned", solve_seconds=time.perf_counter() - t1)
            meta = result.get("metadata", {}); rec["frequency_execution"] = meta.get("frequency_execution")
            rec["metadata_keys"] = sorted(meta)[:80]
            for key in ("residual_norm_max", "panel_count", "dense_largest_system", "linear_backend", "polynomial_degree", "quality_gate", "warnings"):
                if key in meta: rec[key] = meta[key]
            rec["storage_metadata"] = {k: (v if isinstance(v, (int, float, str, bool, type(None))) else str(v)[:300]) for k, v in meta.items() if any(w in k for w in ("residual_storage", "disk", "spool", "memory_plan", "angle_batch"))}
            rec["result_frequencies"] = list(result.get("frequencies_ghz", meta.get("frequencies_ghz", [])))
            for source, channel in (("VV", "TE"), ("HH", "TM")):
                s = result.get("co_solved_samples", {}).get(source)
                if s is not None:
                    try: fields[channel] = np.array([complex(x["rcs_amp_real"], x["rcs_amp_imag"]) for x in s])
                    except (TypeError, KeyError, IndexError): rec["samples_type_" + channel] = str(type(s)) + " " + str(getattr(s, "keys", lambda: "")())[:300]
        except BaseException as exc:
            rec.update(outcome="raised", solve_seconds=time.perf_counter() - t1, exception_type=type(exc).__name__, exception_text=str(exc)[:1500],
                       traceback=traceback.format_exc()[-3000:])
        try:
            manifest = json.loads((recovery.directory / "run.json").read_text()); rec["recovery_state"] = manifest.get("state"); rec["recovery_error"] = str(manifest.get("error", manifest.get("message", "")))[:600]
            rec["recovery_manifest_keys"] = sorted(manifest); rec["recovery_frequency_files"] = sorted(p.name for p in (recovery.directory / "frequencies").iterdir())
            rec["recovery_completed_files"] = sorted(p.name for p in (recovery.directory / "completed").iterdir())
        except OSError as exc: rec["recovery_read_error"] = str(exc)
        if rec["outcome"] == "raised":                                              # what can be recovered afterwards
            try:
                part = recovery.result(); rec["recovered_metadata_keys"] = sorted(part.get("metadata", {}))[:60]; rec["recovered_frequencies"] = list(part.get("frequencies_ghz", []))
            except BaseException as exc: rec["recover_exception"] = type(exc).__name__ + ": " + str(exc)[:600]
except BaseException as exc:
    rec.update(outcome="driver error", exception_type=type(exc).__name__, exception_text=str(exc)[:1500], traceback=traceback.format_exc()[-3000:])
time.sleep(0.3); sampler.stop.set(); sampler.join()
rec.update(completed=done, wall_seconds=time.perf_counter() - T0, peak_tree_rss_mib=sampler.peak_rss / 2**20, peak_processes=sampler.peak_procs, timeline=sampler.timeline[:400], progress=messages[-40:],
           progress_count=len(messages))
if a.tmp:
    rec.update(scratch_free_after_mib=shutil.disk_usage(a.tmp).free / 2**20, scratch_min_free_mib=None if sampler.min_free is None else sampler.min_free / 2**20,
               scratch_files_after=sorted(os.listdir(a.tmp)), scratch_max_files=sampler.max_files)
np.savez(a.out + ".npz", **fields); json.dump(rec, open(a.out + ".json", "w"), indent=1, default=str)
print(a.out, rec.get("outcome"), rec.get("exception_type", ""), str(rec.get("exception_text", ""))[:200], "| done", done, "| wall %.1f s peak %.0f MiB procs %d" % (rec["wall_seconds"], rec["peak_tree_rss_mib"], rec["peak_processes"]))
