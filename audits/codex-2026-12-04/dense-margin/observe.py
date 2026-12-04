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

original_channel = solver.solve_monostatic_rcs_2d_single_polarization
sig = inspect.signature(original_channel)
@wraps(original_channel)
def channel(*args, **kwargs):
    bound = sig.bind_partial(*args, **kwargs).arguments
    opt = options.current_options() or {}
    fields = dict(mode=opt.get("factorization"), degree=opt.get("basis_order"),
                  family=bound["geometry_snapshot"].get("_2d_hp_coarsening"),
                  pol=bound["polarization"], threads=options.effective_assembly_threads())
    emit("start", **fields)
    try:
        return original_channel(*args, **kwargs)
    except BaseException as exc:
        emit("failure", message=str(exc)[:600], **fields)
        raise
    finally:
        emit("end", **fields)
solver.solve_monostatic_rcs_2d_single_polarization = channel

original_spool = dense_memory.admit_spool
def summary(plan):
    return {k:plan[k] for k in ("model","system_dofs","peak_bytes","phase_bytes","angle_batch_size",
        "selection_target_bytes","capacity_bytes","residual_storage","temporary_disk_bytes",
        "assembly_tile","residual_spool_workspace_bytes","angle_batch_size_before_live_reduction") if k in plan}
@wraps(original_spool)
def spool(matrix):
    emit("spool_enter", plan=summary(dense_memory.current(len(matrix)) or {}))
    try:
        return original_spool(matrix)
    except BaseException as exc:
        emit("spool_refusal", message=str(exc))
        raise
    finally:
        emit("spool_leave", plan=summary(dense_memory.current(len(matrix)) or {}))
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
# Record each actual pre-allocation decision in the experimental product, including
# a failed first check and the second decision after the optional heap release.
base_reload = memory_budget.MemoryBudget.require_reload
@wraps(base_reload)
def trace_reload(ledger, amount, context="Compressed spool reload", *args, **kwargs):
    if context != "New Dense recovery matrix allocation":
        return base_reload(ledger, amount, context, *args, **kwargs)
    def ledger_receipt():
        # Read the actual completed check; do not query live admission again.
        decision = ledger.events[-1] if ledger.events and ledger.events[-1].get("context")==context else {}
        return dict(baseline_rss=ledger.baseline_rss, baseline_private=ledger.baseline_private,
                    priced_baseline=(ledger.plan or {}).get("process_baseline_bytes",0),
                    process_sample=list(ledger.last_process_sample),
                    shared_process=ledger.shared_process,worker_physical_commit_gib=list(ledger.worker_ownership),
                    numeric_gib=ledger.last.get("owned_numeric_gib"),
                    owned_plus_new_gib=decision.get("reserved_usage_after_reload_gib"),
                    ceiling_gib=ledger.last.get("stable_reservation_gib"),
                    additional_allowed_gib=decision.get("limit_gib"),context=decision.get("context"))
    emit("matrix_guard_check", bytes=int(amount), include_priced_baseline=kwargs.get("include_priced_baseline",False),
         baseline_rss=ledger.baseline_rss,priced_baseline=(ledger.plan or {}).get("process_baseline_bytes",0))
    try:
        result=base_reload(ledger, amount, context, *args, **kwargs)
    except MemoryError as exc:
        emit("matrix_guard_refused", bytes=int(amount), reason=str(exc), ledger=ledger_receipt())
        raise
    emit("matrix_guard_admitted", bytes=int(amount),ledger=ledger_receipt())
    return result
memory_budget.MemoryBudget.require_reload = trace_reload
emit("runner_start")
sys.argv = [driver, product, *args]
try:
    runpy.run_path(driver, run_name="__main__")
finally:
    emit("runner_end")
