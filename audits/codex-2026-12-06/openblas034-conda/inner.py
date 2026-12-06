"""Certified job with crash diagnostics persisted as it runs. No numerical intervention.
python inner.py <root> <geo> <GHz> <out prefix> --budget G [--mode dense] [--dump-every 5]"""
import argparse, faulthandler, hashlib, json, os, sys, time, traceback
from functools import wraps
from pathlib import Path
p = argparse.ArgumentParser(); p.add_argument("root"); p.add_argument("geo"); p.add_argument("freq", type=float); p.add_argument("out")
p.add_argument("--budget", type=float, required=True); p.add_argument("--mode", default="dense"); p.add_argument("--dump-every", type=float, default=5.0)
a = p.parse_args()
fault = open(a.out + ".fault.txt", "w"); faulthandler.enable(file=fault, all_threads=True)
# --dump-every 0 disables the periodic dump. It reads other threads' frames without holding the GIL and
# segfaulted this process once (run2: core shows faulthandler_thread -> _PyFrame_SafeGetCode). Fatal-signal tracing stays on.
if a.dump_every > 0:
    stacks = open(a.out + ".stacks.txt", "w"); faulthandler.dump_traceback_later(a.dump_every, repeat=True, file=stacks)
sys.path.insert(0, str(Path(a.root).resolve() / "tools/GHOST"))
T = time.monotonic(); ev = open(a.out + ".events.jsonl", "a")
def record(event, **data):
    ev.write(json.dumps(dict(t=round(time.monotonic() - T, 2), event=event, **data), default=str) + "\n"); ev.flush(); os.fsync(ev.fileno())
import numpy as np, scipy
record("start", pid=os.getpid(), python=sys.version, numpy=np.__version__, scipy=scipy.__version__, argv=sys.argv)
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution import options as opt, dense_memory
from ghost_backend.execution.options import current_options
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod import solver as S
oq = S._qualify_panel_lengths
@wraps(oq)
def qualify(mesh, *args, **kw):
    o = current_options() or {}; h = hashlib.sha256()
    for e in mesh.elements:
        h.update(np.asarray([e.p0, e.p1], dtype="<f8").tobytes()); h.update(str(e.primitive_key).encode() + b"\x00")
    record("mesh", panels=len(mesh.elements), nodes=len(mesh.nodes), mode=o.get("factorization"), degree=o.get("basis_order"), digest=h.hexdigest())
    return oq(mesh, *args, **kw)
S._qualify_panel_lengths = qualify
oc = S.solve_monostatic_rcs_2d_single_polarization
@wraps(oc)
def channel(*args, **kw):
    o = current_options() or {}; info = dict(pol=kw.get("polarization"), mode=o.get("factorization"), degree=o.get("basis_order"), budget=o.get("ram_budget_gib"))
    record("channel_start", **info)
    try: value = oc(*args, **kw)
    except BaseException as e:
        record("channel_fail", exception=type(e).__name__, reason=str(e)[:1500], **info); raise
    m = value["metadata"]; n = m.get("panel_count")
    np.savez(f"{a.out}.p{info['degree']}.{info['mode']}.{info['pol']}.{n}.npz", field=np.array([complex(r["rcs_amp_real"], r["rcs_amp_imag"]) for r in value["samples"]]))
    record("channel_success", panels=n, condition=m.get("condition_est_max"), residual=m.get("residual_norm_max"), backend=m.get("linear_backend"), **info); return value
S.solve_monostatic_rcs_2d_single_polarization = channel
oa = dense_memory.admit_regional_matrices
@wraps(oa)
def admit(*args, **kw):
    try: v = oa(*args, **kw)
    except BaseException as e:
        record("dense_admission", args=args, raised=type(e).__name__, reason=str(e)[:600]); raise
    record("dense_admission", args=args, result=v); return v
dense_memory.admit_regional_matrices = admit
import ghost_backend.twod.formulations.regions as _r, ghost_backend.twod.assembly.scatter as _s
for mod in (_r, _s):
    if getattr(mod, "admit_regional_matrices", None) is oa: mod.admit_regional_matrices = admit
last = [None]
def progress(done, total, message):
    m = str(message)[:200]
    if m != last[0]: last[0] = m; record("progress", done=done, total=total, message=m)
kwargs = dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(Path(a.geo).read_text())), frequencies_ghz=[a.freq],
              elevations_deg=[float(x) for x in range(0, 360, 2)], geometry_units="meters", progress_callback=progress)
options = opt.validate_options(dict(opt.EFFICIENT_DEFAULTS, factorization=a.mode, ram_budget_gib=a.budget, assembly_threads=4))
rec = dict(root=a.root, geometry=a.geo, frequency_ghz=a.freq, budget=a.budget, mode=a.mode)
try:
    with opt.cpu_allocation_scope(4), opt.execution_scope(options, limit_blas=True), linear_precision("double"), compact_samples():
        result = run_fresh(S.solve_monostatic_rcs_2d_certified, kwargs, options, "double", True, frequency_workers=1)
    m = result["metadata"]; ad = m.get("adaptive_mesh") or {}
    rec.update(outcome="published", quality_gate=(m.get("quality_gate") or {}).get("passed"), condition_est_max=m.get("condition_est_max"),
               residual_norm_max=m.get("residual_norm_max"), linear_backend=m.get("linear_backend"), panel_count=m.get("panel_count"),
               polynomial_degree=m.get("polynomial_degree"), mesh_convergence_certified=m.get("mesh_convergence_certified"), mesh_convergence=m.get("mesh_convergence"),
               steps=ad.get("steps"), dense_mesh_rejections=m.get("dense_mesh_rejections"), warnings=m.get("warnings"))
    np.savez(a.out + ".npz", **{c: np.array([complex(r["rcs_amp_real"], r["rcs_amp_imag"]) for r in result["co_solved_samples"][ch]]) for c, ch in (("TE", "VV"), ("TM", "HH"))})
except BaseException as exc:
    rec.update(outcome="raised", error=type(exc).__name__, message=str(exc)[:3000], traceback=traceback.format_exc()[-6000:], diagnostics=getattr(exc, "solver_diagnostics", {}))
rec["wall_seconds"] = time.monotonic() - T
Path(a.out + ".json").write_text(json.dumps(rec, indent=1, default=str)); record("end", outcome=rec["outcome"], error=rec.get("error"))
print(a.out, rec["outcome"], rec.get("error", ""), str(rec.get("message", ""))[:300], "| %.0f s" % rec["wall_seconds"])
