"""Observe in-process admissions and mark intervals; never retain solver objects."""
from functools import wraps
import hashlib
import inspect
import json
from pathlib import Path
import resource
import runpy
import sys
import time
import numpy as np
import psutil

driver, product, *args = sys.argv[1:]
out = Path(args[2])
sys.path.insert(0, str(Path(product) / "tools/GHOST"))
from ghost_backend.execution import dense_memory, memory_budget, options
from ghost_backend.twod import solver

proc = psutil.Process()
def emit(event, **details):
    data = dict(t=time.monotonic_ns(), event=event, rss=proc.memory_info().rss,
                hwm=1024 * resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, **details)
    with out.with_suffix(".events.jsonl").open("a") as file:
        file.write(json.dumps(data, default=str) + "\n")

active = None
original_channel = solver.solve_monostatic_rcs_2d_single_polarization
sig = inspect.signature(original_channel)
@wraps(original_channel)
def channel(*args, **kwargs):
    global active
    bound = sig.bind_partial(*args, **kwargs).arguments
    opt = options.current_options() or {}
    fields = dict(mode=opt.get("factorization"), degree=opt.get("basis_order"),
                  family=bound["geometry_snapshot"].get("_2d_hp_coarsening"),
                  pol=bound["polarization"], threads=options.effective_assembly_threads())
    active=fields
    emit("start", **fields)
    try:
        return original_channel(*args, **kwargs)
    except BaseException as exc:
        emit("failure", message=str(exc)[:600], **fields)
        raise
    finally:
        emit("end", **fields)
        active=None
solver.solve_monostatic_rcs_2d_single_polarization = channel

original_spool = dense_memory.admit_spool
def summary(plan):
    return {k:plan[k] for k in ("model","system_dofs","peak_bytes","phase_bytes","angle_batch_size",
        "selection_target_bytes","capacity_bytes","residual_storage","temporary_disk_bytes",
        "assembly_tile","residual_spool_workspace_bytes","angle_batch_size_before_live_reduction") if k in plan}
class OriginalCubicSpoolObserved(BaseException):
    """Conclude this phase experiment after reading the unmodified shipping gate."""

@wraps(original_spool)
def spool(matrix):
    plan = summary(dense_memory.current(len(matrix)) or {})
    target = (active is not None and active["family"] == 8 and active["degree"] == 3
              and active["mode"] == "dense" and len(matrix) == 14556)
    emit("spool_enter", plan=plan, target=target)
    try:
        value = original_spool(matrix)
    except BaseException as exc:
        emit("spool_refusal", message=str(exc), target=target)
        if target:
            emit("selected_gate", outcome="refused", error=type(exc).__name__, message=str(exc))
            raise OriginalCubicSpoolObserved("original cubic live gate returned refusal") from None
        raise
    finally:
        emit("spool_leave", plan=summary(dense_memory.current(len(matrix)) or {}), target=target)
    if target:
        emit("selected_gate", outcome="passed")
        raise OriginalCubicSpoolObserved("original cubic live gate passed")
    return value
dense_memory.admit_spool = spool

original_record = memory_budget.record_plan
@wraps(original_record)
def record(plan):
    if plan and plan.get("model") == dense_memory.MODEL:
        emit("plan", plan=summary(plan))
    return original_record(plan)
memory_budget.record_plan = record
original_qualify = solver._qualify_panel_lengths
@wraps(original_qualify)
def qualify(mesh, infos, notices):
    value = original_qualify(mesh, infos, notices)
    digest = hashlib.sha256()
    for node in mesh.nodes:
        digest.update(np.asarray(node.xy, dtype="<f8").tobytes())
    for elem in mesh.elements:
        digest.update(np.asarray(elem.node_ids, dtype="<i8").tobytes())
        digest.update(str(elem.primitive_key).encode() + b"\0")
    emit("mesh", panels=len(mesh.elements), nodes=len(mesh.nodes), sha256=digest.hexdigest())
    return value
solver._qualify_panel_lengths = qualify
from ghost_backend.execution import selection
price = getattr(selection, 'dense_retry_selection', None)
if price is not None:
    @wraps(price)
    def repriced(arguments, selected):
        emit('new_reprice', degree=selected.get('basis_order'))
        return price(arguments, selected)
    selection.dense_retry_selection = repriced
emit("runner_start")
sys.argv = [driver, product, *args]
try:
    runpy.run_path(driver, run_name="__main__")
finally:
    emit("runner_end")
