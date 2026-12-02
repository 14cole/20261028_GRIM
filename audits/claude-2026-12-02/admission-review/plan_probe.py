"""What the sweep planner would fund.  python plan_probe.py --root <tree> --geo <geo> --freqs a,b --budgets 4,6,8 [--factorization ..] [--basis n] [--storage ..] [--tmp dir] [--cores n]
For each budget (GiB, the solve limit) and pool width: the per-frequency reservation, the plan's residual storage, and whether the pool is funded
by the rule in frequency_sweep.compute_parallel (fresh 2-D sweep)."""
import argparse, json, sys
from pathlib import Path
ap = argparse.ArgumentParser()
ap.add_argument("--root", required=True); ap.add_argument("--geo", required=True); ap.add_argument("--freqs", required=True); ap.add_argument("--budgets", required=True)
ap.add_argument("--factorization", default="dense"); ap.add_argument("--basis", type=int, default=1); ap.add_argument("--storage", default="auto"); ap.add_argument("--tmp", default="")
ap.add_argument("--cores", type=int, default=0); ap.add_argument("--widths", default="2,3,4"); ap.add_argument("--out", default="")
a = ap.parse_args(); sys.path.insert(0, str(Path(a.root).resolve() / "tools" / "GHOST"))
import numpy as np
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution import options as opt, frequency_sweep as fs
from ghost_backend.execution.options import cpu_allocation_scope, execution_scope, fresh_cpu_budget, blas_core_budget
from ghost_backend.linalg.refined_lu import linear_precision
snap = build_geometry_snapshot(*parse_geometry(Path(a.geo).read_text())); freqs = [float(x) for x in a.freqs.split(",")]
options = opt.validate_options(dict(opt.EFFICIENT_DEFAULTS, factorization=a.factorization, mesh_strategy="global", basis_order=a.basis, mesh_grading=False,
                                    dense_residual_storage=a.storage, temporary_directory=a.tmp))
arguments = dict(geometry_snapshot=snap, frequencies_ghz=freqs, elevations_deg=[float(x) for x in np.arange(0.0, 360.0, 2.0)], geometry_units="meters")
try: slots = fresh_cpu_budget(interactive=True)
except TypeError: slots = fresh_cpu_budget()
rows = []
with cpu_allocation_scope(slots), execution_scope(options, limit_blas=True), linear_precision("double"):
    team = min(slots, blas_core_budget()) if not a.cores else a.cores
    for budget in [float(x) for x in a.budgets.split(",")]:
        for workers in [int(x) for x in a.widths.split(",")]:
            if workers > min(slots, len(freqs)): continue
            available = budget - workers * fs.WORKER_GIB; recs = []
            if available > 0:
                try: recs = fs._plan(arguments, options, False, freqs, workers, available, team)
                except MemoryError as exc: recs = []
            mem = sorted(r["memory_gib"] for r in recs)[:workers]; funded = len(mem) == workers and sum(mem) <= available
            plans = []
            for r in recs:
                sel = r.get("selection") or {}
                plans.append(dict(frequency=r["frequency"], memory_gib=round(r["memory_gib"], 3), cpus=r["cpus"], cost=round(r["cost"], 2)))
            rows.append(dict(budget=budget, workers=workers, available=round(available, 3), priced=len(recs), funded=bool(funded), smallest=[round(x, 3) for x in mem], plans=plans))
            print(f"budget {budget:6.2f} width {workers} available {available:6.2f} priced {len(recs)}/{len(freqs)} reservations {[round(x, 2) for x in sorted(r['memory_gib'] for r in recs)]} funded {funded}", flush=True)
if a.out: json.dump(dict(argv=sys.argv[1:], slots=slots, team=team, rows=rows), open(a.out, "w"), indent=1)
