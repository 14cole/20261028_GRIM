"""One rod-farm solve in a fresh process.

  GRIM_ROOT=<tree> python job.py <label> <dense|compressed> <out_prefix> [panels_per_side]
"""
import json, os, resource, sys, time
from pathlib import Path
import numpy as np
ROOT = Path(os.environ["GRIM_ROOT"]); sys.path.insert(0, str(ROOT / "tools" / "GHOST"))
import fixture
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope
import ghost_backend.twod.solver as solver
import ghost_backend.twod.formulations.regions as regions

label, backend, prefix = sys.argv[1:4]
n = int(sys.argv[4]) if len(sys.argv) > 4 else 3
THREADS = 2
plans = []
real_plan = regions.operator_plan
def plan(layout):
    out = real_plan(layout)
    requests = [r for _, group in out for r in group]
    sets = [r[name] for r in requests for name in ("rows", "s_rows", "k_rows")]
    plans.append(dict(polarization=layout["polarization"], groups=len(out), requests=len(requests),
                      plain=sum(r["kind"] == "plain" for r in requests), weighted=sum(r["kind"] == "weighted" for r in requests),
                      membership_slots=len(sets), distinct_membership_objects=len({id(s) for s in sets}),
                      frozen=sum(isinstance(s, frozenset) for s in sets),
                      membership_entries=int(sum(len(s) for s in sets)),
                      entries_in_distinct_objects=int(sum(len(s) for s in {id(s): s for s in sets}.values())),
                      regions=len(layout["region_ifaces"]), interfaces=len(layout["ifaces"]),
                      distinct_wavenumbers=len({complex(p["k"]) for p in layout["region_props"].values()} if isinstance(layout["region_props"], dict)
                                               else {complex(p["k"]) for p in layout["region_props"]})))
    return out
regions.operator_plan = plan

def status(key):
    return [int(l.split()[1]) for l in open("/proc/self/status") if l.startswith(key)][0] / 1024

parsed = parse_geometry(fixture.text(n))
snap = build_geometry_snapshot(*parsed) if isinstance(parsed, tuple) else build_geometry_snapshot(parsed)
angles = np.arange(0.0, 360.0, 1.5)                     # 240 monostatic angles
options = dict(factorization=backend, assembly_threads=THREADS, blas_threads=THREADS, rhs_compression="off",
               mesh_strategy="global", basis_order=1)
rss0 = status("VmRSS"); t = time.perf_counter()
with cpu_allocation_scope(THREADS):
    result = solver.solve_monostatic_rcs_2d(snap, [fixture.GHZ], angles.tolist(), geometry_units="meters",
                                            strict_quality_gate=True, execution_options=options)
wall = time.perf_counter() - t
meta = result["metadata"]
arrays = {}
for channel, rows in result["co_solved_samples"].items():
    rows = list(rows)
    for key in sorted(rows[0]):
        try: arrays[f"{channel}_{key}"] = np.array([float(r[key]) for r in rows])
        except (TypeError, ValueError): pass
np.savez_compressed(prefix + ".npz", **arrays)
seen = {}
for p in plans:
    seen.setdefault(p["polarization"], p)
report = dict(tree=label, backend=backend, threads=THREADS, angles=len(angles), panels_per_side=n,
    linear_backend=meta.get("linear_backend"), panels=meta.get("panel_count"), nodes=meta.get("linear_node_count"),
    unknowns=meta.get("dense_largest_system"), residual_norm_max=meta.get("residual_norm_max"),
    quality_passed=(meta.get("quality_gate") or {}).get("passed"), wall_s=round(wall, 3),
    rss_before_mib=round(rss0, 2), peak_rss_mib=round(status("VmHWM"), 2),
    largest_child_peak_rss_mib=round(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024, 2),
    operator_plan_calls=len(plans), plans=list(seen.values()),
    stage_seconds=(meta.get("runtime_profile") or {}).get("stage_seconds"))
json.dump(report, open(prefix + ".json", "w"), indent=1)
print(json.dumps({k: report[k] for k in ("tree", "backend", "linear_backend", "panels", "nodes", "unknowns", "wall_s", "peak_rss_mib",
                                         "largest_child_peak_rss_mib", "residual_norm_max", "quality_passed", "operator_plan_calls")}),
      [(p["polarization"], p["requests"], p["membership_slots"], p["distinct_membership_objects"], p["membership_entries"], p["entries_in_distinct_objects"]) for p in seen.values()])
