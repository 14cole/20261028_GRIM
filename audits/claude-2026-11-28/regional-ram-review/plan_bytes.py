"""Bytes held by the membership sets of one operator plan (deterministic; no timing).

  [UNIQUE_MEDIA=1] [FARM=8,8] GRIM_ROOT=<tree> python plan_bytes.py <label> <panels_per_side> <out.json>
"""
import json, os, sys, tracemalloc
from pathlib import Path
ROOT = Path(os.environ["GRIM_ROOT"]); sys.path.insert(0, str(ROOT / "tools" / "GHOST"))
import fixture
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope
import ghost_backend.twod.solver as solver
import ghost_backend.twod.formulations.regions as regions

layouts = {}
real = regions.operator_plan
def capture(layout):
    layouts.setdefault(layout["polarization"], layout); return real(layout)
regions.operator_plan = capture
parsed = parse_geometry(fixture.text(int(sys.argv[2])))
snap = build_geometry_snapshot(*parsed) if isinstance(parsed, tuple) else build_geometry_snapshot(parsed)
with cpu_allocation_scope(2):
    solver.solve_monostatic_rcs_2d(snap, [fixture.GHZ], [0.0, 90.0], geometry_units="meters", strict_quality_gate=True,
        execution_options=dict(factorization="dense", assembly_threads=2, blas_threads=2, mesh_strategy="global", basis_order=1))
regions.operator_plan = real
out = dict(tree=sys.argv[1])
for pol, layout in sorted(layouts.items()):
    tracemalloc.start()
    base = tracemalloc.get_traced_memory()[0]
    plan = real(layout)
    retained, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    sets = {id(r[n]): r[n] for _, g in plan for r in g for n in ("rows", "s_rows", "k_rows")}
    out[pol] = dict(regions=len(layout["region_ifaces"]), requests=sum(len(g) for _, g in plan),
                    set_bytes_mib=sum(sys.getsizeof(s) for s in sets.values()) / 2**20,
                    traced_retained_mib=(retained - base) / 2**20, traced_peak_mib=(peak - base) / 2**20)
    print(sys.argv[1], pol, out[pol])
json.dump(out, open(sys.argv[3], "w"), indent=1)
