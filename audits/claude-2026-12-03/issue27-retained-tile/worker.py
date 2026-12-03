"""Replay one Compressed frequency worker under the booking a pool plan gives it, with a trace of the storage allowance.

  python worker.py --root <tree> --geo <file.geo> --freqs 3.0,3.06 --replay 3.0 --out <prefix>
        [--budget 9] [--workers 2] [--cores 4] [--grant <GiB>] [--measure] [--stop-after-first]

Plans the sweep exactly as compute_parallel does (frequency_sweep._plan with budget - workers*WORKER_GIB), then runs
frequency_sweep._compute for one frequency in this process with that record. Nothing in the tree is modified on disk; the
trace is taken by wrapping functions at run time:
  sample_operator   forecast of each sampled operator
  record_plan       every memory plan the ledger receives
  storage_budget    every distinct allowance handed out, with the ledger's reservation at that moment
  StreamedOperator  budget at construction, payload at finalize, and the first refused tile
--grant overrides the planned booking (to learn what a larger booking does).
--measure keeps assembling past the cap instead of raising (MEASUREMENT ONLY: it exceeds the allowance on purpose to learn
the final payload; fields from such a run are not a product result).
--probe records, at each tile-fallback admission, the process RSS, the live StreamedOperator objects after a garbage
collection, and what glibc reports as free heap (mallinfo2). --trim additionally calls malloc_trim(0) there (prototype of
the fix; the product patch is trim-before-admission.patch)."""
import argparse, json, os, sys, threading, time, traceback
from pathlib import Path
T0 = time.perf_counter()
ap = argparse.ArgumentParser()
ap.add_argument("--root", required=True); ap.add_argument("--geo", required=True); ap.add_argument("--freqs", required=True)
ap.add_argument("--replay", type=float, required=True); ap.add_argument("--out", required=True)
ap.add_argument("--budget", type=float, default=9.0); ap.add_argument("--workers", type=int, default=2); ap.add_argument("--cores", type=int, default=4)
ap.add_argument("--grant", type=float, default=None); ap.add_argument("--measure", action="store_true")
ap.add_argument("--factorization", default="compressed"); ap.add_argument("--probe", action="store_true"); ap.add_argument("--trim", action="store_true")
a = ap.parse_args()
sys.path.insert(0, str(Path(a.root).resolve() / "tools" / "GHOST"))
os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", GHOST_MAX_SOLVE_GB=str(a.budget))
import numpy as np
now = lambda: round(time.perf_counter() - T0, 2)


def tree():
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
    return sum(rss.get(p, 0) for p in keep)


class Sampler(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True); self.stop = threading.Event(); self.peak = 0
    def run(self):
        while not self.stop.wait(0.25): self.peak = max(self.peak, tree())


rec = dict(argv=sys.argv[1:], trace=[]); trace = rec["trace"]; sampler = Sampler(); sampler.start()
first = {}


class Progress:
    def put_nowait(self, event):
        m = str(event[-1])
        for ch in ("VV", "HH"):
            if ch + ":" in m and "solved" in m:
                first.setdefault(ch + "_first_solved", now())
                if "solved 180 of 180" in m: first.setdefault(ch + "_all_solved", now())
        rec["last_progress"] = [now(), m[:200]]


try:
    from ghost_backend.execution import options, frequency_sweep as pool, memory_budget
    from ghost_backend.compressed import runtime, memory, operator as op_mod
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.twod.preparation import preparation_scope, sweep_mesh_scope
    from ghost_backend.twod.solver import _solve_memory_limit_gb
    import multiprocessing

    def ledger_state():
        s = memory_budget.current()
        if s is None: return None
        plan = s.plan or {}
        return dict(stable_gib=s.stable(), limits=dict(s.reservation_limits or {}), plan_model=plan.get("model"),
                    plan_nonstorage=plan.get("nonstorage_phase_bytes"), plan_peak=plan.get("peak_bytes"))

    def plan_summary(p):
        keys = ("model", "peak_bytes", "operator_bytes", "operator_allowance_bytes", "inverse_ceiling_bytes", "storage_limit_bytes",
                "nonstorage_phase_bytes", "phase_bytes", "storage_method", "sampled", "samples", "safety", "storage_policy",
                "process_geometry_bytes", "live_residency_adjustment_bytes", "assembly_workspace_bytes", "retained_worker_allowance_bytes")
        return {k: p.get(k) for k in keys if k in p} if p else dict(cleared=True)

    planning = [True]
    _sample = memory.sample_operator
    def sample(oracle, *args, **kw):
        t = time.perf_counter(); r = _sample(oracle, *args, **kw)
        trace.append(dict(t=now(), event="sample_operator", planning=planning[0], pol=getattr(oracle, "pol", None), seconds=time.perf_counter() - t,
                          operator_bytes=r["operator_bytes"], operator_allowance_bytes=r["operator_allowance_bytes"], samples=r["samples"], groups=r["groups"],
                          bands=[(b["first_gap"], b["samples"], round(b["mean_ratio"], 4), round(b["allowance_ratio"], 4)) for b in r["bands"]]))
        return r
    memory.sample_operator = sample

    _record = memory_budget.record_plan
    def record(plan):
        trace.append(dict(t=now(), event="record_plan", planning=planning[0], **plan_summary(plan))); return _record(plan)
    memory_budget.record_plan = record
    for name, module in list(sys.modules.items()):
        if name.startswith("ghost_backend") and getattr(module, "record_plan", None) is _record: module.record_plan = record

    _budget = runtime.storage_budget; seen = [None]
    def storage_budget():
        v = _budget()
        if v != seen[0]:
            seen[0] = v; trace.append(dict(t=now(), event="storage_budget", planning=planning[0], bytes=v, ledger=ledger_state()))
        return v
    runtime.storage_budget = storage_budget

    S = op_mod.StreamedOperator
    _init, _store, _final = S.__init__, S.store_tile, S.finalize
    def init(self, oracle, coordinates, *args, **kw):
        _init(self, oracle, coordinates, *args, **kw)
        if kw.get("assemble", True) is False and kw.get("budget", 0) <= max(16 * 2**20, 192 * oracle.n): return   # forecast shell
        self._trace_pol = getattr(oracle, "pol", None)
        trace.append(dict(t=now(), event="operator_created", planning=planning[0], cls=type(self).__name__, pol=self._trace_pol, budget=getattr(self, "budget", None),
                          geometry_bytes=self.bytes, groups=len(self.groups)))
    def store(self, compressed):
        if a.measure:
            need = self.bytes + sum(x.nbytes for x in compressed[3] if x is not None)
            if need > self.budget:
                if not getattr(self, "_over", None):
                    self._over = dict(t=now(), event="cap_crossed_measure_mode", pol=getattr(self, "_trace_pol", None), tile=[compressed[0], compressed[1]], required=need, allowed=self.budget, tiles_stored=len(self.tiles))
                    trace.append(self._over)
                self._true_budget = getattr(self, "_true_budget", self.budget); self.budget = need
        try: return _store(self, compressed)
        except MemoryError as exc:
            trace.append(dict(t=now(), event="store_refused", pol=getattr(self, "_trace_pol", None), tile=[compressed[0], compressed[1]], message=str(exc), bytes_before=self.bytes,
                              budget=self.budget, tiles_stored=len(self.tiles), tiles_total=len(self.groups) ** 2)); raise
    def final(self, oracle):
        r = _final(self, oracle)
        trace.append(dict(t=now(), event="operator_finalized", cls=type(self).__name__, pol=getattr(oracle, "pol", None), bytes=self.bytes, budget=self.budget,
                          true_budget=getattr(self, "_true_budget", None), tiles=len(self.tiles), spool_bytes=getattr(self, "spool_bytes", None)))
        return r
    S.__init__, S.store_tile, S.finalize = init, store, final

    if a.probe or a.trim:
        import ctypes, gc
        libc = ctypes.CDLL("libc.so.6")
        class Mallinfo2(ctypes.Structure):
            _fields_ = [(n, ctypes.c_size_t) for n in ("arena", "ordblks", "smblks", "hblks", "hblkhd", "usmblks", "fsmblks", "uordblks", "fordblks", "keepcost")]
        libc.mallinfo2.restype = Mallinfo2
        rss = lambda: int(open("/proc/self/statm").read().split()[1]) * 4096
        _admit = runtime.admit_tile_fallback
        def admit(oracle, xy, reason):
            e = dict(t=now(), event="admission_probe", pol=getattr(oracle, "pol", None), rss_before=rss()); unreachable = gc.collect()
            live = [o for o in gc.get_objects() if isinstance(o, S)]
            m = libc.mallinfo2()
            e.update(gc_unreachable=unreachable, rss_after_gc=rss(), live_operators=[dict(pol=getattr(o, "_trace_pol", None), tiles=len(o.tiles), bytes=o.bytes) for o in live],
                     heap_arena=m.arena, heap_in_use=m.uordblks, heap_free=m.fordblks, mmapped=m.hblkhd)
            if a.trim:
                t = time.perf_counter(); e["trim_returned"] = libc.malloc_trim(0); e["trim_seconds"] = time.perf_counter() - t; e["rss_after_trim"] = rss()
            trace.append(e)
            return _admit(oracle, xy, reason)
        runtime.admit_tile_fallback = admit

    freqs = [float(x) for x in a.freqs.split(",")]
    settings = options.validate_options(dict(options.EFFICIENT_DEFAULTS, factorization=a.factorization, mesh_strategy="global", mesh_grading=False, basis_order=1))
    args = dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(Path(a.geo).read_text())), geometry_units="meters",
                frequencies_ghz=freqs, elevations_deg=list(range(0, 360, 2)), solver_method="auto", execution_options=settings)
    with options.cpu_allocation_scope(a.cores), options.execution_scope(settings), preparation_scope(), sweep_mesh_scope(freqs):
        cpus = min(options.fresh_cpu_budget(), options.blas_core_budget()); rec["cpus"] = cpus; rec["solve_limit_gib"] = _solve_memory_limit_gb()
        available = a.budget - a.workers * pool.WORKER_GIB
        t = time.perf_counter(); records = pool._plan(args, settings, False, freqs, a.workers, available, cpus); rec["plan_seconds"] = time.perf_counter() - t
    planning[0] = False
    rec["available_gib"] = available
    rec["worker_plans"] = [{k: r[k] for k in ("frequency", "cpus", "memory_gib", "cost")} for r in records]
    rec["pool_funded"] = len(records) == len(freqs) and sum(sorted(r["memory_gib"] for r in records)[:a.workers]) <= available
    chosen = [r for r in records if r["frequency"] == a.replay]
    if not chosen: rec["outcome"] = "not_planned"
    else:
        chosen = dict(chosen[0]); rec["planned_grant_gib"] = chosen["memory_gib"]
        if a.grant is not None: chosen["memory_gib"] = a.grant
        rec["grant_gib"] = chosen["memory_gib"]
        pool._initialize(multiprocessing.get_context("spawn").Event(), Progress())
        payload = dict(chosen, solver="solve_monostatic_rcs_2d_survey", arguments=args, frequencies=freqs, options=settings, precision="double",
                       directory=None, identity=None, certified=False)
        t = time.perf_counter()
        try:
            reply = pool._compute(payload); rec["outcome"] = "published"; meta = reply["result"]["metadata"]
            rec["quality_gate"] = meta.get("quality_gate"); rec["panel_count"] = meta.get("panel_count")
            fields = {}
            for source, channel in (("VV", "TE"), ("HH", "TM")):
                rows = sorted(reply["result"]["co_solved_samples"][source], key=lambda r: r["theta_inc_deg"])
                fields[channel] = np.array([complex(r["rcs_amp_real"], r["rcs_amp_imag"]) for r in rows])
            np.savez(a.out + ".npz", **fields)
        except MemoryError as exc:
            rec.update(outcome="MemoryError", message=str(exc), traceback=traceback.format_exc()[-2500:])
        rec["worker_seconds"] = time.perf_counter() - t
except BaseException as exc:
    rec.update(outcome="driver error", exception_type=type(exc).__name__, message=str(exc)[:1500], traceback=traceback.format_exc()[-3000:])
sampler.stop.set(); sampler.join(); rec.update(first, wall_seconds=now(), peak_tree_rss_gib=sampler.peak / 2**30, measure_mode=a.measure)
json.dump(rec, open(a.out + ".json", "w"), indent=1, default=str)
print(a.out, rec.get("outcome"), str(rec.get("message", ""))[:220], "| grant", rec.get("grant_gib"), "| wall", rec["wall_seconds"], "peak %.2f GiB" % rec["peak_tree_rss_gib"], first)
