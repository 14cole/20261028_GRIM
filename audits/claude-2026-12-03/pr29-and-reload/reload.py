"""One ordinary single-frequency co-polarized solve through run_fresh, with a probe on the second polarization's spool reload.

  python reload.py --root <tree> --geo <file.geo> --freq 3.0 --budget <GiB> --out <prefix>
        [--factorization compressed] [--far verified_cur|full] [--storage-mib 0] [--trim] [--cores 4]

Run-time wrapping only (nothing in the tree is changed):
  build_pair               whether the tile pair was built, and each operator's payload / spool bytes
  SpooledOperator.load     before the reload admission: RSS, glibc heap in use / free (mallinfo2), live tile operators after a
                           garbage collection, the ledger reservation; the refusal text if it raises
  --trim                   call malloc_trim(0) at that point, before the unchanged admission (prototype)."""
import argparse, ctypes, gc, json, os, sys, threading, time, traceback
from pathlib import Path
T0 = time.perf_counter()
ap = argparse.ArgumentParser()
ap.add_argument("--root", required=True); ap.add_argument("--geo", required=True); ap.add_argument("--freq", type=float, required=True); ap.add_argument("--out", required=True)
ap.add_argument("--budget", type=float, default=None); ap.add_argument("--factorization", default="compressed"); ap.add_argument("--far", default="verified_cur")
ap.add_argument("--storage-mib", type=int, default=0); ap.add_argument("--trim", action="store_true"); ap.add_argument("--cores", type=int, default=4)
a = ap.parse_args(); sys.path.insert(0, str(Path(a.root).resolve() / "tools" / "GHOST"))
import numpy as np
now = lambda: round(time.perf_counter() - T0, 2)
rss = lambda: int(open("/proc/self/statm").read().split()[1]) * 4096
libc = ctypes.CDLL("libc.so.6")
class Mallinfo2(ctypes.Structure):
    _fields_ = [(n, ctypes.c_size_t) for n in ("arena", "ordblks", "smblks", "hblks", "hblkhd", "usmblks", "fsmblks", "uordblks", "fordblks", "keepcost")]
libc.mallinfo2.restype = Mallinfo2


class Sampler(threading.Thread):
    def __init__(self): super().__init__(daemon=True); self.stop = threading.Event(); self.peak = 0
    def run(self):
        while not self.stop.wait(0.1): self.peak = max(self.peak, rss())


rec = dict(argv=sys.argv[1:], trace=[]); trace = rec["trace"]; sampler = Sampler(); sampler.start(); fields = {}
try:
    from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
    from ghost_backend.execution import options as opt, memory_budget
    from ghost_backend.execution.options import cpu_allocation_scope, execution_scope
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.linalg.refined_lu import linear_precision
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey as solve
    from ghost_backend.compressed import polarization_cache as pc, operator as op_mod, runtime
    S = op_mod.StreamedOperator

    _pair = pc.build_pair
    def build_pair(*args, **kw):
        t = time.perf_counter(); pair = _pair(*args, **kw)
        trace.append(dict(t=now(), event="build_pair", seconds=time.perf_counter() - t, budget=kw.get("budget"),
                          operators=[dict(cls=type(o).__name__, bytes=o.bytes, resident=getattr(o, "resident_bytes", None), spool_bytes=getattr(o, "spool_bytes", None), tiles=len(o.tiles), groups=len(o.groups)) for o in pair]))
        return pair
    pc.build_pair = build_pair
    for name, module in list(sys.modules.items()):
        if name.startswith("ghost_backend") and getattr(module, "build_pair", None) is _pair: module.build_pair = build_pair
    _rt_native = runtime.native    # runtime imports build_pair inside functions, so the module attribute above is what it sees

    _load = pc.SpooledOperator.load
    def load(self):
        if self.loaded: return _load(self)
        e = dict(t=now(), event="reload", spool_bytes=self.spool_bytes, operator_bytes=self.bytes, rss_before=rss()); e["gc_unreachable"] = gc.collect()
        m = libc.mallinfo2(); e.update(rss_after_gc=rss(), heap_in_use=m.uordblks, heap_free=m.fordblks, mmapped=m.hblkhd,
            live_tile_operators=[dict(cls=type(o).__name__, tiles=len(o.tiles), bytes=o.bytes, loaded=getattr(o, "loaded", None)) for o in gc.get_objects() if isinstance(o, S)])
        if a.trim:
            t = time.perf_counter(); e["trim_returned"] = libc.malloc_trim(0); e["trim_seconds"] = time.perf_counter() - t; e["rss_after_trim"] = rss()
        s = memory_budget.current()
        if s is not None:
            e["ledger"] = dict(stable_gib=s.stable(), baseline_rss=s.baseline_rss, shared_process=s.shared_process, plan_overhead=(s.plan or {}).get("process_geometry_bytes"),
                               plan_peak=(s.plan or {}).get("peak_bytes"), plan_model=(s.plan or {}).get("model"))
        e["storage_budget"] = runtime.storage_budget(); e["reload_storage_budget"] = getattr(self, "reload_storage_budget", None)
        trace.append(e); t = time.perf_counter()
        try: r = _load(self); e.update(outcome="loaded", seconds=time.perf_counter() - t, rss_after_load=rss())
        except BaseException as exc:
            e.update(outcome="refused", error=type(exc).__name__, message=str(exc)); s = memory_budget.current()
            if s is not None and getattr(s, "last", None): e["ledger_last"] = {k: s.last.get(k) for k in ("binding_constraint", "limit_gib", "stable_reservation_gib", "owned_numeric_gib", "credited_resident_gib", "limits_gib", "available_gib")}
            raise
        return r
    pc.SpooledOperator.load = load

    options = opt.validate_options(dict(opt.EFFICIENT_DEFAULTS, factorization=a.factorization, mesh_strategy="global", basis_order=1, mesh_grading=False,
                                        ram_budget_gib=a.budget, compressed_far_method=a.far, compressed_storage_mib=a.storage_mib))
    rec["options"] = options; messages = []
    kwargs = dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(Path(a.geo).read_text())), frequencies_ghz=[a.freq], elevations_deg=[float(x) for x in range(0, 360, 2)],
                  geometry_units="meters", progress_callback=lambda d, t, m: messages.append([now(), str(m)[:140]]) if not messages or messages[-1][1] != str(m)[:140] else None)
    with cpu_allocation_scope(a.cores), execution_scope(options, limit_blas=True), linear_precision("double"), compact_samples():
        t = time.perf_counter()
        try:
            result = run_fresh(solve, kwargs, options, "double", False, frequency_workers=1); meta = result["metadata"]
            rec.update(outcome="published", solve_seconds=time.perf_counter() - t, quality_gate=meta.get("quality_gate"), panel_count=meta.get("panel_count"),
                       residual_norm_max=meta.get("residual_norm_max"), linear_backend=meta.get("linear_backend"), warnings=meta.get("warnings"),
                       assembled_system_reuses=meta.get("assembled_system_reuses"))
            for source, channel in (("VV", "TE"), ("HH", "TM")):
                fields[channel] = np.array([complex(r["rcs_amp_real"], r["rcs_amp_imag"]) for r in result["co_solved_samples"][source]])
        except BaseException as exc:
            rec.update(outcome="raised", solve_seconds=time.perf_counter() - t, error=type(exc).__name__, message=str(exc)[:1200], traceback=traceback.format_exc()[-2500:])
    rec["progress_tail"] = messages[-6:]
except BaseException as exc:
    rec.update(outcome="driver error", error=type(exc).__name__, message=str(exc)[:1200], traceback=traceback.format_exc()[-2500:])
sampler.stop.set(); sampler.join(); rec.update(wall_seconds=now(), peak_rss_gib=sampler.peak / 2**30)
if fields: np.savez(a.out + ".npz", **fields)
json.dump(rec, open(a.out + ".json", "w"), indent=1, default=str)
ev = [(e["event"], e.get("outcome"), e.get("spool_bytes"), e.get("heap_free"), e.get("rss_before")) for e in trace]
print(a.out, rec["outcome"], rec.get("error", ""), str(rec.get("message", ""))[:260], "| wall", rec["wall_seconds"], "peak %.2f GiB" % rec["peak_rss_gib"], ev)
