"""One certified (quadratic + cubic) monostatic solve through run_fresh, with probes on the retained-operator spool.

  python polyrun.py --root <tree> --geo <file.geo> --freq 3.0 --budget <GiB> --out <prefix> [--pair auto|off]
        [--factorization compressed|dense] [--hmin N] [--storage-mib 0] [--cores 4]

Run-time wrapping only: RetainedOperatorSpool.__init__ / restore record the operator class, the ledger charge
(payload_bytes), the operator's stated bytes, bytes of tile arrays really held, ledger total and RSS; a refusal is recorded."""
import argparse, json, os, sys, time, traceback
from pathlib import Path
T0 = time.perf_counter()
ap = argparse.ArgumentParser()
ap.add_argument("--root", required=True); ap.add_argument("--geo", required=True); ap.add_argument("--freq", type=float, default=3.0); ap.add_argument("--out", required=True)
ap.add_argument("--budget", type=float, default=None); ap.add_argument("--factorization", default="compressed"); ap.add_argument("--pair", default="off")
ap.add_argument("--hmin", type=int, default=None); ap.add_argument("--storage-mib", type=int, default=0); ap.add_argument("--cores", type=int, default=4)
a = ap.parse_args(); sys.path.insert(0, str(Path(a.root).resolve() / "tools" / "GHOST"))
if a.pair != "off": os.environ["GHOST_POLYNOMIAL_PAIR"] = a.pair
else: os.environ.pop("GHOST_POLYNOMIAL_PAIR", None)
if a.hmin is not None: os.environ["GHOST_HMATRIX_MIN_UNKNOWNS"] = str(a.hmin)
import numpy as np
now = lambda: round(time.perf_counter() - T0, 2)
rss = lambda: int(open("/proc/self/statm").read().split()[1]) * 4096
rec = dict(argv=sys.argv[1:], trace=[]); trace = rec["trace"]; fields = {}; peak = [0]

def find(value, key, out):
    if isinstance(value, dict):
        for k, v in value.items():
            if k == key: out.append(v)
            else: find(v, key, out)
    elif isinstance(value, (list, tuple)):
        for v in value: find(v, key, out)
    return out

try:
    from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
    from ghost_backend.execution import options as opt, memory_budget
    from ghost_backend.execution.memory_budget import payload_bytes
    from ghost_backend.execution.options import cpu_allocation_scope, execution_scope
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.linalg.refined_lu import linear_precision
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified as solve
    from ghost_backend.compressed import retained_storage as rs

    def snap(event, op, **extra):
        s = memory_budget.current(); e = dict(t=now(), event=event, cls=type(op).__name__, unknowns=getattr(op, "n", None), operator_bytes=op.bytes,
            charged=payload_bytes(op), live_tile_bytes=sum(v.nbytes for p in op.tiles.values() if p is not None for v in p if v is not None),
            spooled_payload_bytes=getattr(op, "spooled_payload_bytes", None), rss=rss(), **extra)
        if s is not None:
            e.update(ledger_numeric=s.construction_numeric(), reservation_gib=s.stable(), baseline_rss=s.baseline_rss)
        peak[0] = max(peak[0], e["rss"]); trace.append(e); return e
    _init, _restore = rs.RetainedOperatorSpool.__init__, rs.RetainedOperatorSpool.restore
    def init(self, operator, directory):
        snap("before save", operator); _init(self, operator, directory); snap("on disk", operator, disk_bytes=self.disk_bytes)
    def restore(self):
        op = self.operator
        if op is not None: snap("before restore", op, disk_bytes=self.disk_bytes)
        try: out = _restore(self)
        except BaseException as exc:
            trace.append(dict(t=now(), event="restore refused", error=type(exc).__name__, message=str(exc))); raise
        snap("restored", out); return out
    rs.RetainedOperatorSpool.__init__, rs.RetainedOperatorSpool.restore = init, restore

    options = opt.validate_options(dict(opt.EFFICIENT_DEFAULTS, factorization=a.factorization,
                                        ram_budget_gib=a.budget, compressed_storage_mib=a.storage_mib))
    rec["options"] = options; messages = []
    kwargs = dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(Path(a.geo).read_text())), frequencies_ghz=[a.freq], elevations_deg=[float(x) for x in range(0, 360, 2)],
                  geometry_units="meters", progress_callback=lambda d, t, m: messages.append([now(), str(m)[:140]]) if not messages or messages[-1][1] != str(m)[:140] else None)
    with cpu_allocation_scope(a.cores), execution_scope(options, limit_blas=True), linear_precision("double"), compact_samples():
        t = time.perf_counter()
        try:
            result = run_fresh(solve, kwargs, options, "double", True, frequency_workers=1); meta = result["metadata"]
            rec.update(outcome="published", solve_seconds=time.perf_counter() - t, quality_gate=meta.get("quality_gate"), panel_count=meta.get("panel_count"),
                       residual_norm_max=meta.get("residual_norm_max"), linear_backend=meta.get("linear_backend"), warnings=meta.get("warnings"),
                       polynomial_pair=find(meta, "polynomial_pair", []), adaptive_steps=[{k: st.get(k) for k in ("polynomial_degree", "panels", "nodes", "backend", "seconds", "status", "failed_backends")} for st in (meta.get("adaptive_mesh") or {}).get("steps", [])],
                       memory_checks=[c for c in (meta.get("memory_accounting") or {}).get("checks", []) if not c.get("admitted", True)],
                       metadata_keys=sorted(meta), adaptive_mesh={k: v for k, v in (meta.get("adaptive_mesh") or {}).items() if k != "steps"})
            for source, channel in (("VV", "TE"), ("HH", "TM")):
                fields[channel] = np.array([complex(r["rcs_amp_real"], r["rcs_amp_imag"]) for r in result["co_solved_samples"][source]])
        except BaseException as exc:
            rec.update(outcome="raised", solve_seconds=time.perf_counter() - t, error=type(exc).__name__, message=str(exc)[:1200], traceback=traceback.format_exc()[-3000:])
    rec["progress_tail"] = messages[-6:]
except BaseException as exc:
    rec.update(outcome="driver error", error=type(exc).__name__, message=str(exc)[:1200], traceback=traceback.format_exc()[-3000:])
rec.update(wall_seconds=now(), max_rss_gib=__import__("resource").getrusage(__import__("resource").RUSAGE_SELF).ru_maxrss / 2**20)
if fields: np.savez(a.out + ".npz", **fields)
json.dump(rec, open(a.out + ".json", "w"), indent=1, default=str)
acts = [(e.get("action"), (e.get("reason") or "")[:80]) for group in rec.get("polynomial_pair", []) for e in (group if isinstance(group, list) else [group])]
print(a.out, rec["outcome"], rec.get("error", ""), str(rec.get("message", ""))[:300], "| wall", rec["wall_seconds"], "maxrss %.2f GiB" % rec["max_rss_gib"], acts,
      [(e["event"], e.get("cls"), e.get("charged"), e.get("live_tile_bytes")) for e in trace])
