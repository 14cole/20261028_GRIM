"""Run a real fixed mesh through the public frequency runner. Durations are inclusive."""
import argparse
from collections import Counter
from functools import wraps
import json
from pathlib import Path
import resource
import sys
import time

p = argparse.ArgumentParser()
p.add_argument("root", type=Path)
p.add_argument("geo", type=Path)
p.add_argument("frequency", type=float)
p.add_argument("out", type=Path)
p.add_argument("--cores", type=int, default=1)
p.add_argument("--units", default="meters")
p.add_argument("--instrument", action="store_true")
a = p.parse_args()
sys.path.insert(0, str(a.root / "tools/GHOST"))

import numpy as np
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution import options as opt
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod import solver as S
from ghost_backend.compressed import regional_coefficients as rc
from ghost_backend.twod.formulations import combined_regions as cr
from ghost_backend.twod.assembly.compact import CompactOperator

counts, times, dimensions = Counter(), Counter(), set()
def measure(obj, name, label):
    fun = getattr(obj, name)
    @wraps(fun)
    def measurement(*args, **kwargs):
        started = time.perf_counter()
        try:
            if name == "get_with_error":
                dimensions.add(args[0].n)
            return fun(*args, **kwargs)
        finally:
            counts[label] += 1
            times[label] += time.perf_counter() - started
    setattr(obj, name, measurement)

if a.instrument:
    measure(rc.PreparedOracle, "get_with_error", "query_including_assembly_if_inline")
    measure(cr, "fused_outputs", "fused_outputs")
    measure(rc, "_selected_route", "selected_route")
    measure(rc, "assemble_groups", "assemble_groups")
    # Do not instrument every tiny NumPy call: doing so can dominate the workload.

options = opt.validate_options(dict(opt.EFFICIENT_DEFAULTS, factorization="compressed",
    ram_budget_gib=5, mesh_strategy="global", basis_order=1, mesh_grading=False))
kwargs = dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(a.geo.read_text())),
              frequencies_ghz=[a.frequency], elevations_deg=list(range(0, 360, 2)), geometry_units=a.units)
wall, cpu = time.perf_counter(), time.process_time()
try:
    with opt.cpu_allocation_scope(a.cores), opt.execution_scope(options, limit_blas=True), linear_precision("double"), compact_samples():
        result = run_fresh(S.solve_monostatic_rcs_2d_survey, kwargs, options, "double", False, frequency_workers=1)
    solved = result["co_solved_samples"]
    np.savez(a.out.with_suffix(".npz"), **{key: np.array([complex(x["rcs_amp_real"], x["rcs_amp_imag"]) for x in solved[channel]]) for key, channel in (("TE","VV"), ("TM","HH"))})
    outcome = "published"
except Exception:
    import traceback
    outcome = traceback.format_exc()
record = dict(outcome=outcome, wall=time.perf_counter()-wall, cpu=time.process_time()-cpu, peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, calls=counts, inclusive_seconds=times, regional_unknowns=sorted(dimensions))
a.out.with_suffix(".json").write_text(json.dumps(record, indent=2)+"\n")
print(json.dumps(record))
if outcome != "published":
    raise RuntimeError(outcome)
