"""Complete jobs for the follow-up experiment, one fresh process each.

  GRIM_ROOT=<0ebf027> python job_auto.py <method> <case> <out_prefix>

case    wedge_2.5 | wedge_15 | mixed_x1_2.5 | mixed_x1_15 | mixed_x2_15
method  auto_std_L<n>      shipping Automatic, Standard target; input edges graded n layers toward every corner
                           and junction (n = 0: as submitted).  Every primitive keeps wavelength-based density.
        auto_tight_L<n>    the same search with a 1e-4 complex-change policy (methods.TIGHT_POLICY)
        graded_<backend>_<target>   my ladder: third order, fixed elements of a fifth of the shortest wavelength,
                           layers 0, 2, 4, 8, 12; stop when two levels differ by < target; backend dense|compressed
        uniform_<backend>_<target>  third order, GHOST's uniform meshes at 5, 10, 20, 40 points per wavelength
"""
import json, sys, time
t_start = time.perf_counter()
import numpy as np
import methods, mixed

method, case, prefix = sys.argv[1], sys.argv[2], sys.argv[3]
A = np.arange(0.0, 360.0, 2.0)
kind, *rest = case.split("_")
ghz = float(rest[-1]); scale = float(rest[0][1:]) if kind == "mixed" else 1.0
make = (lambda **kw: mixed.text(scale=scale, **kw)) if kind == "mixed" else (lambda **kw: mixed.wedge_text(**kw))
lam = mixed.shortest_wavelength(ghz, mixed.MEDIA if kind == "mixed" else {1: (3.2 - 0.15j, 1.0)})
levels, final, converged, failure = [], None, None, None

try:
    if method.startswith("auto_"):
        _, target, layers = method.split("_"); layers = int(layers[1:])
        final = methods.automatic(make(layers=layers), ghz, A, policy=None if target == "std" else methods.TIGHT_POLICY)
        converged = bool(final["info"]["certified"])
        levels = final["info"]["steps"] or [dict(degree=final["info"]["degree"], nodes=final["info"]["unknowns"], seconds=final["info"]["wall_s"])]
    else:
        family, backend, target = method.split("_"); target = float(target)
        settings = [dict(layers=n) for n in (0, 2, 4, 8, 12)] if family == "graded" else [dict(ppw=n) for n in (5, 10, 20, 40)]
        previous = None; converged = False
        for s in settings:
            text = make(layers=s["layers"], fixed=lam / 5) if family == "graded" else make(density=s["ppw"])
            t = time.perf_counter(); r = methods.ghost(text, ghz, A, threads=2, factorization=backend, basis_order=3)
            change = None if previous is None else max(methods.rel(previous[p], r[p]) for p in ("TE", "TM"))
            levels.append(dict(settings=s, seconds=time.perf_counter() - t, change_from_previous=change, nodes=r["info"]["unknowns"], backend=r["info"]["backend"]))
            final = r
            if change is not None and change < target: converged = True; break
            previous = r
except Exception as exc:
    failure = type(exc).__name__ + ": " + str(exc)[:400]
wall = time.perf_counter() - t_start
hwm = [int(l.split()[1]) for l in open("/proc/self/status") if l.startswith("VmHWM")][0] / 1024
report = dict(method=method, case=case, wall_s=round(wall, 2), peak_rss_mib=round(hwm, 1), converged=converged, failure=failure, levels=levels,
              info=None if final is None else {k: v for k, v in final["info"].items() if isinstance(v, (int, float, str, bool, type(None)))})
if final is not None and failure is None:
    np.savez_compressed(prefix + ".npz", angles_deg=A, TE=final["TE"], TM=final["TM"])
json.dump(report, open(prefix + ".json", "w"), indent=1, default=str)
print(json.dumps({k: report[k] for k in ("method", "case", "wall_s", "peak_rss_mib", "converged", "failure")}))
