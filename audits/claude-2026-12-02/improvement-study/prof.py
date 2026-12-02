"""Profile one frequency in-process.  python prof.py --root <tree> --geo g.geo --freq 2.0 --out results/x [--factorization ..] [--basis n] [--budget G] [--cpus n] [--angles n]
Writes <out>.txt (cProfile, cumulative and own time), <out>.json (wall, peak RSS, metadata timings)."""
import argparse, cProfile, io, json, os, pstats, resource, sys, time
from pathlib import Path
ap = argparse.ArgumentParser()
ap.add_argument("--root", required=True); ap.add_argument("--geo", required=True); ap.add_argument("--freq", type=float, required=True); ap.add_argument("--out", required=True)
ap.add_argument("--factorization", default="dense"); ap.add_argument("--basis", type=int, default=1); ap.add_argument("--storage", default="auto"); ap.add_argument("--budget", type=float, default=None)
ap.add_argument("--cpus", type=int, default=0); ap.add_argument("--angles", type=int, default=180); ap.add_argument("--noprofile", action="store_true"); ap.add_argument("--set", action="append", default=[]); ap.add_argument("--precision", default="double")
a = ap.parse_args(); sys.path.insert(0, str(Path(a.root).resolve() / "tools" / "GHOST"))
import numpy as np
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution import options as opt
from ghost_backend.execution.options import cpu_allocation_scope, execution_scope, fresh_cpu_budget
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey as solve
snap = build_geometry_snapshot(*parse_geometry(Path(a.geo).read_text()))
o = dict(opt.EFFICIENT_DEFAULTS, factorization=a.factorization, mesh_strategy="global", basis_order=a.basis, mesh_grading=False, dense_residual_storage=a.storage, ram_budget_gib=a.budget)
for kv in a.set:
    k, v = kv.split("=", 1); o[k] = json.loads(v)
o = opt.validate_options(o)
kw = dict(geometry_snapshot=snap, frequencies_ghz=[a.freq], elevations_deg=[float(x) for x in np.linspace(0.0, 360.0, a.angles, endpoint=False)], geometry_units="meters")
import threading, collections
class Stacks(threading.Thread):
    """Every 20 ms: for each other thread, the leaf frame and the innermost ghost_backend frames.  Threads idle in wait/acquire count as 'idle'."""
    def __init__(self): super().__init__(daemon=True); self.stop = threading.Event(); self.leaf = collections.Counter(); self.chain = collections.Counter(); self.n = 0; self.busy = collections.Counter()
    def run(self):
        me = threading.get_ident()
        while not self.stop.wait(0.02):
            self.n += 1; active = 0
            for tid, fr in sys._current_frames().items():
                if tid == me: continue
                names = []; f = fr
                while f is not None: names.append((os.path.basename(f.f_code.co_filename), f.f_code.co_name, f.f_lineno, "ghost_backend" in f.f_code.co_filename)); f = f.f_back
                if names[0][1] in ("wait", "acquire", "_worker", "get", "select", "result", "_wait_for_tstate_lock", "join", "as_completed"): continue
                active += 1; g = [f"{n[0]}:{n[1]}" for n in names if n[3]][:4]
                self.leaf[f"{names[0][0]}:{names[0][1]}:{names[0][2]}"] += 1; self.chain[" < ".join(g)] += 1
            self.busy[active] += 1
budget = a.cpus or fresh_cpu_budget(interactive=True); pr = cProfile.Profile(); st = Stacks(); a.noprofile or st.start(); t = time.perf_counter(); c0 = os.times()
with cpu_allocation_scope(budget), execution_scope(o, limit_blas=True), linear_precision(a.precision), compact_samples():
    if a.noprofile: res = solve(**kw)
    else: res = pr.runcall(solve, **kw)
wall = time.perf_counter() - t; c1 = os.times(); meta = res.get("metadata", {})
rp = meta.get("runtime_profile"); keep = {k: v for k, v in meta.items() if isinstance(v, (int, float, str, bool)) or k in ("timings", "profile", "linear_backend", "frequency_profiles")}
fields = {}
for source, ch in (("VV", "TE"), ("HH", "TM")):
    s = res.get("co_solved_samples", {}).get(source)
    if s is not None: fields[ch] = np.array([complex(x["rcs_amp_real"], x["rcs_amp_imag"]) for x in s])
np.savez(a.out + ".npz", **fields)
json.dump(meta, open(a.out + ".meta.json", "w"), indent=1, default=lambda v: str(v)[:400])
json.dump(dict(argv=sys.argv[1:], wall=wall, cpu_user=c1.user - c0.user + c1.children_user - c0.children_user, cpu_sys=c1.system - c0.system, peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, cpus=budget, runtime_profile=rp, memory_accounting=meta.get("memory_accounting"), meta=keep, meta_keys=sorted(meta)), open(a.out + ".json", "w"), indent=1, default=str)
if not a.noprofile:
    st.stop.set(); st.join()
    with open(a.out + ".txt", "w") as f:
        f.write(f"samples {st.n} (20 ms); python threads busy at once: {dict(sorted(st.busy.items()))}\n-- innermost ghost_backend frames (thread-samples)\n")
        for k, v in st.chain.most_common(40): f.write(f"{v:7d} {v * 0.02:8.1f}s  {k}\n")
        f.write("-- leaf frames\n")
        for k, v in st.leaf.most_common(40): f.write(f"{v:7d} {v * 0.02:8.1f}s  {k}\n")
        for key in ("cumulative", "tottime"):
            s = io.StringIO(); pstats.Stats(pr, stream=s).strip_dirs().sort_stats(key).print_stats(45); f.write(s.getvalue())
print(f"{a.out}: wall {wall:.1f} s cpu {c1.user - c0.user:.1f} peak {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:.0f} MiB")
