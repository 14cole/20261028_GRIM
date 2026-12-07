"""Drive frequency_sweep.compute_parallel with a fake pool and a virtual clock.
python sim_scheduler.py <root> <store recovery|memory> <first_seed> <count> <out.jsonl>
Replaced: the planner forecast (select_backend), the process pool, `wait`, and the retained-bytes meter. Everything else
(width search, funding, launch loop, completion handling) is the product code of <root>. Same seed = same scenario on any tree."""
import json, random, sys
from concurrent.futures import Future
from pathlib import Path
from unittest.mock import patch
root, store, first, count, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
sys.path.insert(0, str(Path(root) / "tools/GHOST"))
from ghost_backend.execution import frequency_sweep as fs, options, selection
from ghost_backend.twod import solver
import ghost_backend.twod.checkpoints as ck
GIB = 1024**3

def scenario(seed):
    r = random.Random(seed)
    w = r.randint(3, 6); n = r.randint(4, 14)
    jobs = []
    for i in range(n):
        lean = round(r.uniform(0.3, 3.0), 3)
        kind = r.random()
        paired = None if kind < 0.2 else round(lean * r.uniform(0.9, 1.6), 3)      # absent, below lean, or above
        jobs.append(dict(f=float(i + 1), lean=lean, paired=paired, cost=round(r.uniform(1, 100), 2), ticks=r.randint(1, 12),
                         result_gib=round(r.uniform(0.0, 0.25), 3)))
    leans = sorted((j["lean"] for j in jobs), reverse=True)[:w]
    targets = sorted((max(j["lean"], j["paired"] or 0) for j in jobs), reverse=True)[:w]
    available = r.uniform(0.85 * sum(leans), 1.15 * sum(targets))
    if r.random() < 0.25: available = r.choice([sum(targets), sum(leans), sum(targets) - 1e-9, sum(leans) + 1e-9])
    return dict(seed=seed, workers=w, slots=r.choice([w, w, w + 1, 2 * w]), jobs=jobs, budget=available + w * fs.WORKER_GIB)

def run(sc):
    jobs = {j["f"]: j for j in sc["jobs"]}
    clock, log, live = [0], [], {}
    def forecast(arguments, _options, _certified):
        j = jobs[arguments["frequencies_ghz"][0]]
        plan = {"paired_worker_reservation_bytes": int(j["paired"] * GIB)} if j["paired"] else {}
        return dict(selected="dense", candidates={"dense": dict(peak_gb=j["lean"] / 1.25, cost=j["cost"])},
                    meshes=[dict(polarization="TE", formulation="multi_region", backend_memory_plans={"dense": plan})], retry_order=[])
    class Pool:
        def __init__(self, *a, **k): pass
        def submit(self, _fn, payload):
            f = payload["frequency"]; fut = Future(); live[fut] = (f, clock[0] + jobs[f]["ticks"])
            log.append(dict(f=f, t=clock[0], running_before=len(live) - 1, memory_gib=payload["memory_gib"]))
            return fut
        def shutdown(self, *a, **k): pass
    def wait(running, timeout=None, return_when=None):
        clock[0] += 1
        done = set()
        for fut in list(running):
            f, end = live[fut]
            if end <= clock[0]:
                fut.set_result(dict(frequency=f, result=None if store == "recovery" else {"f": f}, profile=None, warning=None))
                done.add(fut); del live[fut]
        return done, set(running) - done
    retained = lambda unsaved: int(sum(jobs[f]["result_gib"] for f in unsaved) * GIB) if isinstance(unsaved, dict) and all(k in jobs for k in unsaved) else 0
    profile = options.validate_options(dict(options.EFFICIENT_DEFAULTS, factorization="dense"))
    with patch.object(options, "fresh_cpu_budget", return_value=sc["slots"]), patch.object(options, "blas_core_budget", return_value=sc["slots"]), \
            patch.object(selection, "select_backend", side_effect=forecast), patch.object(ck, "_retained_bytes", side_effect=retained), \
            patch.object(fs, "ProcessPoolExecutor", Pool), patch.object(fs, "wait", wait):
        try:
            res = fs.compute_parallel(solver.solve_monostatic_rcs_2d, dict(frequencies_ghz=[j["f"] for j in sc["jobs"]], elevations_deg=[0.0]),
                                      None, None, profile, "double", False, sc["workers"], sc["budget"],
                                      recovery_directory="sim-run" if store == "recovery" else None)
        except Exception as exc:
            return dict(seed=sc["seed"], error=type(exc).__name__ + ": " + str(exc)[:200], log=log)
    if res is None:
        return dict(seed=sc["seed"], result=None, log=log)
    d = res["details"]
    return dict(seed=sc["seed"], log=log, completed=res["completed"], pending=res["pending"], workers=d["workers"],
                max_active=d["maximum_active_workers"], peak_reserved=d["peak_reserved_gib"], budget=sc["budget"],
                deferred=d["units_deferred_for_memory"], ticks=clock[0])

if __name__ == "__main__":
    with open(out, "w") as fh:
        for seed in range(first, first + count):
            fh.write(json.dumps(run(scenario(seed))) + "\n")
    print("wrote", out)
