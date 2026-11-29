"""One complete job in a fresh process: geometry in, final complex fields out, every refinement level charged.

  GRIM_ROOT=<0ebf027> python job.py <method> <fixture> <GHz> <target> <out_prefix>

method: automatic | dense | compressed      shipping solver, Automatic mesh search at the Standard target
        ghost_ladder | hp_ladder            shipping Dense on specified meshes under this study's stopping rule
        nystrom | nystrom_repair            Codex's prototype, LU or with my off-boundary equations at every level
        fem                                 finite elements + PML
Stopping rule for the ladders: refine until two successive levels differ by less than <target> in both polarizations
(max |dF| / max |F|), at most three refinements.  The finer of the last pair is the result.
"""
import json, os, sys, time
t_start = time.perf_counter()
import numpy as np
import methods, fixtures

method, fixture, ghz, target, prefix = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
A = np.arange(0.0, 360.0, 2.0)
outer, core, eps, mu = fixtures.get(fixture)
lam1 = fixtures.C0 / (ghz * 1e9) / abs(np.sqrt(complex(eps) * complex(mu)))
levels, final, converged = [], None, None


def ladder(run_level, settings):
    global final, converged
    previous = None
    for i, s in enumerate(settings):
        t = time.perf_counter(); r = run_level(s); dt = time.perf_counter() - t
        change = None if previous is None else max(methods.rel(previous[p], r[p]) for p in ("TE", "TM"))
        levels.append(dict(settings=s, seconds=dt, change_from_previous=change, unknowns=r["info"].get("unknowns") or r["info"].get("dofs")))
        final = r
        if change is not None and change < target:
            converged = True; return
        previous = r
    converged = False


if method in ("automatic", "dense", "compressed"):
    opts = {} if method == "automatic" else dict(factorization=method)
    t = time.perf_counter(); final = methods.ghost(fixtures.geo_text(fixture, 20), ghz, A, threads=2, certified=True, **opts)
    levels.append(dict(settings="certified Standard", seconds=time.perf_counter() - t, unknowns=final["info"]["unknowns"]))
    converged = bool(final["info"]["certified"])
elif method == "ghost_ladder":
    ladder(lambda s: methods.ghost(fixtures.geo_text(fixture, s["ppw"]), ghz, A, threads=2, factorization="dense", basis_order=3),
           [dict(ppw=p) for p in (5, 10, 20, 40)])
elif method == "hp_ladder":
    def level(s):
        br = fixtures.graded_breaks(lam1 / 5, s["layers"], 0.5)
        return methods.ghost(fixtures.geo_text(fixture, pieces=dict(outer=br, core=br)), ghz, A, threads=2, factorization="dense", basis_order=3)
    ladder(level, [dict(layers=L) for L in (0, 2, 4, 8)])
elif method in ("nystrom", "nystrom_repair"):
    import nystrom_tools as nt
    nt.Problem.DIAGNOSTICS = False
    probes = nt.random_probes(outer, core, 2026) if method == "nystrom_repair" else None
    def level(s):
        prob = nt.Problem(outer, core, ghz, eps, mu, order=s["order"], depth=s["depth"])
        out = {}
        for pol in ("TE", "TM"):
            x, f, info, d = prob.solve(pol, A, probes)
            out[pol] = f
        out["info"] = dict(unknowns=2 * prob.n + prob.m)
        return out
    ladder(level, [dict(order=o, depth=d) for o, d in ((6, 2), (8, 3), (10, 4), (12, 6))])
elif method == "fem":
    import fem
    ladder(lambda s: fem.solve(outer, core, ghz, eps, mu, A, ppw=s["ppw"], corner_ratio=0.3), [dict(ppw=p) for p in (8, 12, 18, 27)])
else:
    raise SystemExit("unknown method")
np.savez_compressed(prefix + ".npz", angles_deg=A, TE=final["TE"], TM=final["TM"])
wall = time.perf_counter() - t_start
hwm = [int(l.split()[1]) for l in open("/proc/self/status") if l.startswith("VmHWM")][0] / 1024
report = dict(method=method, fixture=fixture, ghz=ghz, target=target, wall_s=round(wall, 2), peak_rss_mib=round(hwm, 1),
              converged=converged, levels=levels, info={k: v for k, v in final["info"].items() if isinstance(v, (int, float, str, bool, type(None)))})
json.dump(report, open(prefix + ".json", "w"), indent=1, default=str)
print(json.dumps({k: report[k] for k in ("method", "fixture", "ghz", "target", "wall_s", "peak_rss_mib", "converged")}), [l.get("unknowns") for l in levels])
