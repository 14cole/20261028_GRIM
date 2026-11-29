"""Codex's direct-trace prototype on every fixture under this study's stopping rule, and what my off-boundary
equations change and cost away from a resonance.   GRIM_ROOT=<0ebf027> python study_nystrom.py results/nystrom

Per case: levels (order, depth) = (6,2) (8,3) (10,4) (12,6); stop when two successive levels differ by < 1e-3
(standard) and continue to < 1e-4 (tight); every level is scored against the independent reference.
At the standard-converged level the repair (generic probes, seed 2026) is solved too; reported are the largest
change it makes to the far field, both validation residuals (probes seed 7), and both solve times.
"""
import json, sys, time, resource
from pathlib import Path
import numpy as np
import methods, fixtures, nystrom_tools as nt

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
LEVELS = ((6, 2), (8, 3), (10, 4), (12, 6))
CASES = {  # case: (fixture, GHz, reference case, panel wavelengths, sides)
    "wedge_2.5": ("wedge", 2.5, "wedge_2.5", 1.0, 1440), "wedge_15": ("wedge", 15.0, "wedge_15", 1.0, 1440),
    "wedge_magnetic_2.5": ("wedge_magnetic", 2.5, "wedge_magnetic_2.5", 1.0, 1440),
    "gap_2.5": ("gap", 2.5, "gap_2.5", 1.0, 1440), "gap_2.5_quarter": ("gap", 2.5, "gap_2.5", 0.25, 1440),
    "shell_2.5": ("shell", 2.5, "bare_core_2.5", 1.0, 1440), "shell_15": ("shell", 15.0, "bare_core_15", 1.0, 1440),
}
rows, save = [], {}
for case, (name, ghz, refcase, pw, sides) in CASES.items():
    z = np.load(f"results/ref/{refcase}.npz"); A = z["angles_deg"]
    outer, core, eps, mu = fixtures.get(name, sides)
    probes, check = nt.random_probes(outer, core, 2026), nt.random_probes(outer, core, 7)
    previous, done = None, {}
    for order, depth in LEVELS:
        prob = nt.Problem(outer, core, ghz, eps, mu, order=order, depth=depth, panel_wavelengths=pw)
        t = time.perf_counter(); res = {p: prob.solve(p, A) for p in ("TE", "TM")}; lu_s = time.perf_counter() - t
        f = {p: res[p][1] for p in res}
        change = None if previous is None else max(methods.rel(previous[p], f[p]) for p in f)
        row = dict(case=case, order=order, depth=depth, panel_wavelengths=pw, unknowns=2 * prob.n + prob.m, total_s=lu_s,
                   error={p: methods.rel(f[p], z["ref_" + p]) for p in f}, change_from_previous=change,
                   relative_residual=max(res[p][2]["relative_residual"] for p in res),
                   heldout_collocation=max(res[p][2]["heldout_collocation_residual"] for p in res),
                   validation={p: prob.validation(p, res[p][0], res[p][3], check) for p in res})
        for target, tag in ((1e-3, "standard"), (1e-4, "tight")):
            if change is not None and change < target and tag not in done:
                done[tag] = True; row["stops_" + tag] = True
        if row.get("stops_standard"):
            t = time.perf_counter(); rep = {p: prob.solve(p, A, probes) for p in ("TE", "TM")}; rep_s = time.perf_counter() - t
            row["repair"] = dict(total_s=rep_s, far_field_change={p: methods.rel(rep[p][1], f[p]) for p in f},
                                 error={p: methods.rel(rep[p][1], z["ref_" + p]) for p in f},
                                 trace_change={p: float(np.max(abs(rep[p][0] - res[p][0])) / np.max(abs(res[p][0]))) for p in f},
                                 validation={p: prob.validation(p, rep[p][0], rep[p][3], check) for p in f},
                                 solve_s={p: (res[p][2]["solve_s"], rep[p][2]["solve_s"]) for p in f})
        for p in f: save[f"{case}_o{order}_d{depth}_{p}"] = f[p]
        row["peak_rss_mib_so_far"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
        rows.append(row); previous = f
        print(case, order, depth, row["unknowns"], "%.1f s" % lu_s, {p: "%.1e" % v for p, v in row["error"].items()},
              "change", change and "%.1e" % change, {k: v for k, v in row.items() if k.startswith("stops")},
              row.get("repair") and {k: row["repair"][k] for k in ("total_s", "far_field_change", "trace_change")}, flush=True)
        json.dump(rows, open(out / "rows.json", "w"), indent=1, default=float)
        if "tight" in done: break
np.savez_compressed(out / "fields.npz", **save)
