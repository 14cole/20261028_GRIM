"""Run Claude's cert.py unchanged. Record only hashes of solver-qualified meshes."""
from pathlib import Path
import hashlib
import json
import runpy
import sys
import time
import functools
import numpy as np

harness, product, *args = sys.argv[1:]
out = Path(args[2])
sys.path.insert(0, str(Path(product) / "tools/GHOST"))
from ghost_backend.twod import solver

qualify = solver._qualify_panel_lengths

def observed(mesh, infos, notices):
    result = qualify(mesh, infos, notices)
    # Coordinate, primitive order, and connectivity bytes; no retained mesh or numeric array.
    digest = hashlib.sha256()
    for node in mesh.nodes:
        digest.update(np.asarray(node.xy, dtype="<f8").tobytes())
    for elem in mesh.elements:
        digest.update(np.asarray(elem.node_ids, dtype="<i8").tobytes())
        digest.update(str(elem.primitive_key).encode("utf-8") + b"\0")
    with out.with_suffix(".mesh.jsonl").open("a") as stream:
        print(json.dumps(dict(nodes=len(mesh.nodes), panels=len(mesh.elements), sha256=digest.hexdigest())), file=stream)
    return result

solver._qualify_panel_lengths = observed
# External RSS samples use this same machine's wall clock. Never retain a
# solver result, a failure traceback, geometry or any factorization here.
from ghost_backend.execution.options import current_options
original_solve = solver.solve_monostatic_rcs_2d

def record(event, details):
    with out.with_suffix(".phases.jsonl").open("a") as stream:
        print(json.dumps({"event": event, "time_ns": time.time_ns(), **details}), file=stream)

@functools.wraps(original_solve)
def measured_solve(*args, **kwargs):
    options = current_options() or {}
    info = {"backend": options.get("factorization"), "degree": options.get("basis_order"),
            "coarsening": kwargs.get("geometry_snapshot", {}).get("_2d_hp_coarsening")}
    record("start", info)
    try:
        return original_solve(*args, **kwargs)
    finally:
        record("end", info)

solver.solve_monostatic_rcs_2d = measured_solve
# Claude's cert.py deliberately retains only a subset of public metadata.
# Capture the product's new per-mesh recovery diagnostics alongside it.
from ghost_backend.execution import fresh_sweep
original_run = fresh_sweep.run_fresh

@functools.wraps(original_run)
def measured_run(*args, **kwargs):
    result = original_run(*args, **kwargs)
    ad = result["metadata"].get("adaptive_mesh") or {}
    rows = [{k: row.get(k) for k in ("polynomial_degree", "coarsening","panels", "nodes", "backend", "status",
                                      "dense_retry", "angle_batch_size", "failed_backends")}
            for row in ad.get("steps", [])]
    out.with_suffix(".attempts.json").write_text(json.dumps(rows, indent=2, default=str))
    return result

fresh_sweep.run_fresh = measured_run
# Observe the new check itself; preserve all return and exception semantics.
from ghost_backend.execution.memory_budget import MemoryBudget
original_admission = MemoryBudget.require_additional

@functools.wraps(original_admission)
def counted_allocation(ledger, additional_bytes, context, *, exact_workers=False, include_priced_baseline=False):
    if context != "New regional Dense recovery matrix allocation":
        return original_admission(ledger, additional_bytes, context, exact_workers=exact_workers, include_priced_baseline=include_priced_baseline)
    result = "admitted"
    try:
        return original_admission(ledger, additional_bytes, context, exact_workers=exact_workers, include_priced_baseline=include_priced_baseline)
    except MemoryError as exc:
        result = str(exc)
        raise
    finally:
        payload = dict(time_ns=time.time_ns(), context=context, additional_bytes=additional_bytes,
                       result=result, rss_bytes=ledger.last_process_sample[0],
                       private_bytes=ledger.last_process_sample[1], baseline_rss=ledger.baseline_rss,
                       baseline_private=ledger.baseline_private, event=ledger.events[-1],
                       degree=(current_options() or {}).get("basis_order"))
        with out.with_suffix(".matrix-checks.jsonl").open("a") as stream:
            print(json.dumps(payload, default=str), file=stream)

MemoryBudget.require_additional = counted_allocation
from ghost_backend.execution import dense_memory
from ghost_backend.execution.selection import dense_retry_active
original_matrix = dense_memory.admit_regional_retry_matrices

@functools.wraps(original_matrix)
def matrix_request(dofs, count=1):
    if dense_retry_active():
        with out.with_suffix(".regional-inputs.jsonl").open("a") as stream:
            print(json.dumps(dict(dofs=dofs, count=count, time_ns=time.time_ns())), file=stream)
    return original_matrix(dofs,count)

dense_memory.admit_regional_retry_matrices = matrix_request
sys.argv = [harness, product, *args]
runpy.run_path(harness, run_name="__main__")
