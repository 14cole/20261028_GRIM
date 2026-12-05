"""Trace two unmodified public certified solves against independent serial controls."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextvars import ContextVar
from pathlib import Path
import json
import os
import platform
import sys
import threading
import time

p = argparse.ArgumentParser()
p.add_argument("tree", type=Path)
p.add_argument("mode", choices=["serial","concurrent"])
p.add_argument("out", type=Path)
p.add_argument("--ballast-mib", type=int, default=0)
a = p.parse_args()
sys.path.insert(0, str(a.tree.resolve() / "tools/GHOST"))
import numpy as np
import psutil
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.execution import dense_memory, memory_budget, options, selection
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod import solver
from ghost_backend.twod.samples import compact_samples

a.out.mkdir(exist_ok=True)
request = ContextVar("witness_name", default="?")
local = threading.local()
started = time.monotonic()
lock = threading.RLock()
active = {}
events = []
process = psutil.Process()
def log(event, **record):
    with lock:
        events.append(dict(t=time.monotonic()-started, name=request.get(), event=event,
                           rss=process.memory_info().rss, **record))

original_enrol = memory_budget.MemoryBudget.enrol
def enrol(self):
    original_enrol(self)
    with lock:
        if request.get() not in active or active[request.get()] != id(self):
            active[request.get()] = id(self)
            log("enrolled",ledger=id(self),shared=self.shared_process)
memory_budget.MemoryBudget.enrol = enrol

original_headroom = getattr(dense_memory,"_spool_headroom",None)
def headroom(floor):
    if getattr(local,"inside",False):
        log("raw_preallocation_check", matrix_floor=floor)
    return original_headroom(floor)
if original_headroom is not None:
    dense_memory._spool_headroom = headroom

original_spool = dense_memory.admit_spool
def spool(matrix):
    state = memory_budget.current()
    common = dict(n=len(matrix), matrix_bytes=matrix.nbytes, shared=state.shared_process,ledger=id(state))
    try:
        answer=original_spool(matrix)
    except Exception as exc:
        log("factor_spool_refused", reason=str(exc), **common)
        raise
    log("factor_spool_passed", **common)
    return answer
dense_memory.admit_spool=spool

matrix_name = "admit_regional_matrices" if hasattr(dense_memory,"admit_regional_matrices") else "admit_regional_retry_matrices"
original_matrices = getattr(dense_memory,matrix_name)
def matrices(n, count=1):
    state = memory_budget.current()
    plan = dense_memory.current(n)
    with lock:
        live = {name: ident for name, ident in active.items()
                if any(id(item)==ident for item in list(memory_budget._REQUESTS))}
    start = len(state.events)
    local.inside = True
    try:
        return original_matrices(n, count)
    finally:
        local.inside = False
        log("matrix", n=n,count=count, shared=state.shared_process,booked=state.ceiling,
            ledger=id(state),live=live,storage=(plan or {}).get("residual_storage"),
            repriced=selection.dense_retry_active(),checks=[dict(s) for s in state.events[start:]])
setattr(dense_memory,matrix_name,matrices)

# Both requests start from the same user-supplied boundary. Frequencies/grants
# deliberately differ so the owner of each admission is identifiable.
cases = [("A",48.,1.25), ("B",60.,1.625)]
barrier = threading.Barrier(2) if a.mode == "concurrent" else None
def solve(case):
    name, frequency, grant = case
    request.set(name)
    opts = dict(options.EFFICIENT_DEFAULTS, dense_residual_storage="disk",
                ram_budget_gib=grant, assembly_threads=1)
    args = dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(Path("pentagon.geo").read_text())),
                frequencies_ghz=[frequency], elevations_deg=list(range(0,360,2)), geometry_units="meters")
    rec = dict(frequency=frequency,grant=grant)
    ballast = None
    def progress(done,total,message):
        nonlocal ballast
        state = memory_budget.current()
        if name == "B" and a.ballast_mib and ballast is None and state is not None and state.shared_process:
            ballast = np.ones(a.ballast_mib*2**20,dtype=np.uint8)
            log("peer_ballast_allocated",bytes=ballast.nbytes,ledger=id(state))
    args['progress_callback']=progress
    with options.cpu_allocation_scope(1), options.execution_scope(opts), linear_precision("double"), compact_samples():
        if barrier: barrier.wait(timeout=15)
        log("begin")
        try:
            r = run_fresh(solver.solve_monostatic_rcs_2d_certified,args,opts,"double",True,frequency_workers=1)
            m = r["metadata"]
            rec.update(outcome="published",certified=m.get("mesh_convergence_certified"),quality=m["quality_gate"].get("passed"),
                       panels=m["panel_count"],linear=m["linear_backend"],rejections=m.get("dense_mesh_rejections",[]),
                       steps=[dict(degree=s["polynomial_degree"],backend=s["backend"],panels=s["panels"])
                              for s in m["adaptive_mesh"]["steps"]])
            np.savez(a.out / (name+".npz"), **{label:np.array([complex(x["rcs_amp_real"], x["rcs_amp_imag"])
                     for x in r["co_solved_samples"][pol]]) for label,pol in [("TE","VV"),("TM","HH")]})
        except Exception as exc:
            rec.update(outcome=type(exc).__name__, reason=str(exc), diagnostic=getattr(exc,"solver_diagnostics",None))
        finally:
            log("end",ballast_bytes=ballast.nbytes if ballast is not None else 0)
    return name, rec
if a.mode == "serial":
    results = dict(map(solve, cases))
else:
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = dict(pool.map(solve,cases))
out=dict(mode=a.mode,results=results,events=events,python=sys.version,numpy=np.__version__,
         platform=platform.platform(),wall=time.monotonic()-started,
         host_cpu_quota=Path("/sys/fs/cgroup/cpu.max").read_text().strip(),
         host_ram_limit=Path("/sys/fs/cgroup/memory.max").read_text().strip(),
         native=sorted({f.path for f in process.memory_maps() if 'libghost_' in f.path or 'openblas' in f.path}))
(a.out / "run.json").write_text(json.dumps(out,indent=2,default=str))
print(json.dumps(results))
