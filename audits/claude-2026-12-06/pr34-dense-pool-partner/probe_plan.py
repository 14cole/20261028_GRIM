"""Print the sweep planner's bookings for the fixture.  python probe_plan.py <root> <geo> <workers> <budget_gib> <mode> f1,f2,...
Read-only: calls frequency_sweep._plan (lean booking, and on the PR tree the optional paired booking)."""
import sys, json
from pathlib import Path
root, geo, workers, budget, mode, freqs = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), sys.argv[5], [float(x) for x in sys.argv[6].split(",")]
sys.path.insert(0, str(Path(root) / "tools/GHOST"))
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution import options as opt, frequency_sweep as fs
arguments = dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(Path(geo).read_text())), frequencies_ghz=freqs,
                 elevations_deg=[float(x) for x in range(0, 360, 2)], geometry_units="meters")
options = opt.validate_options(dict(opt.EFFICIENT_DEFAULTS, factorization=mode))
certified = len(sys.argv) > 7
available = budget - workers * fs.WORKER_GIB
with opt.cpu_allocation_scope(4):
    records = fs._plan(arguments, options, certified, freqs, workers, available, min(opt.fresh_cpu_budget(), opt.blas_core_budget()))
for r in sorted(records, key=lambda r: r["frequency"]):
    sel = r.get("selection") or {}
    print(json.dumps(dict(f=r["frequency"], cpus=r["cpus"], lean_gib=round(r["memory_gib"], 3), paired_gib=round(r.get("paired_memory_gib", 0), 3),
          cost=round(r["cost"], 1), spool=r["temporary_disk_bytes"], batch=r["angle_batch_size"], selected=sel.get("selected"),
          dofs=[m.get("system_dofs") or m.get("dofs") for m in sel.get("meshes", [])][:4])))
print("available_gib", available, "planned", len(records), "of", len(freqs))
