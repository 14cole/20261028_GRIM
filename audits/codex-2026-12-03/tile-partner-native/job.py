"""Fresh end-to-end fixed-mesh solve, with read-only tracing of every real reload gate."""
import argparse
import json
import os
from pathlib import Path

import sys
import threading
import time

started = time.perf_counter()
p = argparse.ArgumentParser()
p.add_argument("repo", type=Path)
p.add_argument("geometry", type=Path)
p.add_argument("out", type=Path)
p.add_argument("mode", choices=["compressed", "dense"])
p.add_argument("budget", type=float)
p.add_argument("far", choices=["default","verified_cur"])
a = p.parse_args()
sys.path.insert(0, str(a.repo.resolve()/"tools/GHOST"))
import numpy as np
import psutil
from ghost_backend.compressed import polarization_cache, runtime
from ghost_backend.execution import options, memory, memory_budget
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey
from ghost_backend.twod.assembly.native import near, far, table

proc = psutil.Process()
rss = lambda: proc.memory_info().rss
peak = [rss()]
stop = threading.Event()
def sample():
    while not stop.wait(.1):
        peak[0] = max(peak[0], rss())
sampler = threading.Thread(target=sample, daemon=True)
sampler.start()

load = polarization_cache.SpooledOperator.load
admission = memory_budget.admit_reload
storage = runtime.storage_budget
release = memory.release_free_heap
observed = []
active = []
def trace_load(op):
    if op.loaded:
        return load(op)
    rec = dict(spool_bytes=int(op.spool_bytes), retained_bytes=int(op.bytes), tile_count=len(op.records),
               original_cap=int(op.reload_storage_budget), ledger_calls=0, release_ms=[], allowance=None,
               before_rss=rss(), last_requested=None, nonincreasing=True)
    observed.append(rec)
    active.append(rec)
    try:
        result = load(op)
        rec["loaded"] = bool(op.loaded)
        return result
    except MemoryError as exc:
        rec.update(loaded=False, refused=str(exc))
        raise
    finally:
        active.pop()
        rec["after_rss"] = rss()
def trace_admission(payload, *args, **kwargs):
    if active:
        r = active[-1]
        r["ledger_calls"] += 1
        if r["ledger_calls"] == 1:
            r["first_requested"] = int(payload)
        if r["last_requested"] is not None:
            r["nonincreasing"] &= payload <= r["last_requested"]
        r["last_requested"] = int(payload)
    return admission(payload, *args, **kwargs)
def trace_release():
    if not active:
        return release()
    r = active[-1]
    r["rss_at_release"] = rss()
    t = time.perf_counter()
    result = release()
    r["release_ms"].append(1000*(time.perf_counter()-t))
    r["rss_after_release"] = rss()
    return result
def trace_storage():
    amount = storage()
    if active:
        active[-1]["allowance"] = int(min(active[-1]["original_cap"], amount))
    return amount
polarization_cache.SpooledOperator.load = trace_load
memory_budget.admit_reload = trace_admission
memory.release_free_heap = trace_release
runtime.storage_budget = trace_storage

settings = dict(options.EFFICIENT_DEFAULTS, factorization=a.mode, mesh_strategy="global",
                mesh_grading=False, basis_order=1, ram_budget_gib=a.budget)
if a.far != "default":
    settings["compressed_far_method"] = a.far
settings = options.validate_options(settings)
angles = list(range(0,360,2))
args = dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(a.geometry.read_text())),
            geometry_units="meters", frequencies_ghz=[3.0], elevations_deg=angles)
info = dict(pid=os.getpid(), far=settings["compressed_far_method"], mode=a.mode, budget_gib=a.budget, reloads=observed,
            native=bool(near.available() and far.tile_library() and table.library()))
assert info["native"]
t = time.perf_counter()
try:
    with options.cpu_allocation_scope(2), options.execution_scope(settings, limit_blas=True), linear_precision("double"), compact_samples():
        result = run_fresh(solve_monostatic_rcs_2d_survey, args, settings, "double", False, frequency_workers=1)
    meta = result["metadata"]
    info.update(outcome="published", gate=meta["quality_gate"]["passed"], residual=meta["residual_norm_max"],
                backend=meta["linear_backend"], panels=meta["panel_count"])
    assert info["gate"]
    fields = {}
    for channel, label in (("TE","VV"),("TM","HH")):
        rows = result["co_solved_samples"][label]
        assert [r["theta_inc_deg"] for r in rows] == angles
        fields[channel] = np.asarray([complex(r["rcs_amp_real"],r["rcs_amp_imag"]) for r in rows])
        assert np.isfinite(fields[channel]).all() and np.max(abs(fields[channel]))>0
    np.savez(a.out.with_suffix(".npz"), **fields)
except MemoryError as exc:
    info.update(outcome="refused", reason=str(exc))
finally:
    stop.set()
    sampler.join()
    info.update(solve_s=time.perf_counter()-t, job_s=time.perf_counter()-started, peak_rss_bytes=peak[0],
                platform_heap_release_supported=memory._malloc_trim() is not None)
    if sys.platform == "win32":
        mi = proc.memory_info()
        info["peak_working_set_bytes"] = mi.peak_wset
        info["peak_pagefile_bytes"] = mi.peak_pagefile
    a.out.with_suffix(".json").write_text(json.dumps(info, indent=2))
    print(info, flush=True)
