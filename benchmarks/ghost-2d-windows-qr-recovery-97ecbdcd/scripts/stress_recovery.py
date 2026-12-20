"""Fault-inject after a successful public solve batch. Use the real Automatic selector and guards."""

# ruff: noqa: E402
import gc
import hashlib
from pathlib import Path
import sys
import time
import warnings
import weakref
from unittest.mock import patch

from checks import context
from config import dump, read, ROOT, POL, LIMIT, FIELD

out, job = context()

import numpy as np
from ghost_backend.compressed.hmatrix import CorrectionRejected
from ghost_backend.compressed.hmatrix_factor import HMatrixFactor
from ghost_backend.compressed.factor import CompressedFactor
from ghost_backend.execution.selection import select_backend
from ghost_backend.execution.options import (
    automatic_options,
    execution_scope,
    correction_tile_retry,
    integrity_tile_retry,
    sheet_tile_retry,
)
from ghost_backend.execution.errors import OperatorIntegrityError
from ghost_backend.linalg import sweep
from ghost_backend.linalg.hierarchical import HierarchicalRejected
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.twod.samples import compact_samples
from ghost_backend.linalg.refined_lu import linear_precision
from metrics import mesh_hash

variant = sys.argv[1]
threads = job["threads"]
large = variant in ("dense", "densefail")
case = "coatLarge" if large else "n5_100"
degree = 2 if large else 1
geometry = read(ROOT / "inputs.json")["cases"][case]
angles = [10.0, 15.0, 20.0, 25.0]
frequencies = [1.0, 1.01] if variant == "multi" else [1.0]
args = dict(
    geometry_snapshot=geometry["snapshot"],
    frequencies_ghz=frequencies,
    elevations_deg=angles,
    material_base_dir=str(Path.cwd().parent),
    geometry_units=geometry["units"],
    compute_condition_number=True,
    strict_quality_gate=True,
)
plans = []


def options(budget=None, mode="automatic"):
    return dict(
        automatic_options(budget),
        assembly_threads=threads,
        blas_threads=threads,
        mesh_strategy="global",
        basis_order=degree,
        angle_batch_size=2,
        rhs_compression="off",
        factorization=mode,
    )


def price(budget):
    with execution_scope(options(budget), limit_blas=True):
        try:
            plan = select_backend(args, options(budget))
        except MemoryError:
            plans.append(dict(budget=budget, refused=True))
            return None
    row = dict(
        budget=budget,
        selected=plan["selected"],
        retry=plan["retry_order"],
        peaks={k: v.get("peak_gb") for k, v in plan["candidates"].items()},
        admitted_gib=plan["admission_budget_gib"],
        margin=plan.get("dense_margin_fraction"),
        ranking=plan.get("ranking"),
    )
    plans.append(row)
    print("priced", row, flush=True)
    return row


choice = None
if large:
    choice = price(None)
    assert choice["selected"] == "compressed" and "dense" in choice["retry"]
elif variant == "explicit":
    choice = dict(selected="compressed", retry=[], budget=None)
else:
    for amount in (
        (0.55 if variant == "denied" else 0.78),
        0.78,
        0.8,
        0.81,
        0.82,
        0.77,
        0.76,
        0.75,
        0.79,
        0.74,
        0.73,
        0.72,
        0.71,
        0.7,
        0.69,
        0.68,
        0.65,
        0.6,
        0.55,
        0.5,
        0.45,
        0.4,
        0.85,
        0.88,
        0.9,
        0.92,
        0.95,
        1.0,
    ):
        trial = price(amount)
        if (
            trial
            and trial["selected"] == "compressed"
            and "dense" not in trial["retry"]
            and (variant != "denied" or trial["peaks"]["dense"] > trial["admitted_gib"])
        ):
            choice = trial
            break
dump(out / "prices.json", plans)
assert choice is not None, "No compressed-only public price available on this host"
settings = options(
    choice["budget"], "compressed" if variant == "explicit" else "automatic"
)
transcript = []
captured = []

owner = []
tripped = False
target_batch = 6 if variant == "multi" else 2
tile_reason = "integrity" if variant == "integrity" else "correction"
start = time.perf_counter()
orig = sweep.solve
actual = HMatrixFactor._checked_refine
direct = CompressedFactor._checked_refine
marker = "deliberate failure after first accepted batch"
expected_error = None
verification = []


def origin_is_preserved(text):
    # failure.invoke may append the optional dense override advisory.
    return text == marker or text.startswith(
        marker + " Dense override for this mesh at angle batch size "
    )


def stamp():
    return time.perf_counter() - start


def trace(name, **kwargs):
    transcript.append(dict(at=stamp(), event=name, **kwargs))


def reject(obj, *a, **kw):
    global tripped
    if len(captured) == target_batch - 1 and not tripped:
        tripped = True
        owner.append(weakref.ref(obj))
        trace("inject", reason=variant, after=len(captured))
        if variant == "cancel":
            raise InterruptedError(marker)
        if variant == "integrity":
            raise OperatorIntegrityError(marker)
        raise CorrectionRejected(marker)
    return actual(obj, *a, **kw)


def check_tile(obj, *a, **kw):
    scope = correction_tile_retry.get() or integrity_tile_retry.get()
    trace("tile", scope=scope)
    assert marker in (scope or "")
    if variant == "fail":
        raise HierarchicalRejected("deliberate replay rejection")
    return direct(obj, *a, **kw)


def record(f, b, *a, **kw):
    frame = sys._getframe(1)
    mh = mesh_hash(frame.f_locals["mesh"])
    del frame
    kind = type(f).__name__
    trace(
        "before",
        factor=kind,
        width=b.shape[1],
        mesh=mh,
        previous_released=owner[0]() is None if owner else None,
    )
    if variant == "densefail" and kind == "DenseFactor":
        raise MemoryError("simulated late LU failure")
    x = orig(f, b, *a, **kw)
    trace("accepted", factor=kind, count=b.shape[1], peak=float(abs(x).max()))
    captured.append((kind, mh, b.copy(), x.copy()))
    return x


def verify(f, b, *a, **kw):
    assert type(f).__name__ == "DenseFactor"
    frame = sys._getframe(1)
    mh = mesh_hash(frame.f_locals["mesh"])
    del frame
    y = orig(f, b, *a, **kw)
    kind, old_mesh, bx, x = captured[target_batch - 1 + len(verification)]
    assert old_mesh == mh and np.array_equal(bx, b)
    p, e = f.backward_errors_by_column(x, b, f.a @ x - b)
    py, ey = f.backward_errors_by_column(y, b, f.a @ y - b)
    assert max(py) <= LIMIT and max(ey) <= LIMIT
    verification.append(
        dict(
            mesh=mh,
            width=b.shape[1],
            backend=kind,
            dense_physical=py.tolist(),
            dense_equilibrated=ey.tolist(),
            physical=p.tolist(),
            equilibrated=e.tolist(),
            residual_misses=int(np.sum((p > LIMIT) | (e > LIMIT))),
            relative_l2=(
                np.linalg.norm(x - y, axis=0) / np.linalg.norm(y, axis=0)
            ).tolist(),
        )
    )
    return y


def extract(r):
    grid = r["samples"]
    assert len(grid) == len(frequencies) * len(angles) * len(POL)
    keys = [(v["frequency_ghz"], v["theta_inc_deg"], v["polarization"]) for v in grid]
    assert sorted(keys) == sorted(
        [(f, a, p) for f in frequencies for a in angles for p in POL]
    )
    a = np.array([complex(v["rcs_amp_real"], v["rcs_amp_imag"]) for v in grid])
    assert np.isfinite(a).all()
    return keys, a


def run():
    global expected_error
    expected = {
        "cancel": InterruptedError,
        "explicit": CorrectionRejected,
        "fail": HierarchicalRejected,
    }
    with (
        execution_scope(settings, limit_blas=True),
        patch.object(sweep, "solve", record),
        patch.object(HMatrixFactor, "_checked_refine", reject),
        patch.object(CompressedFactor, "_checked_refine", check_tile),
    ):
        try:
            r = solve_monostatic_rcs_2d(**args)
        except (InterruptedError, CorrectionRejected, HierarchicalRejected) as ex:
            if variant not in expected or not isinstance(ex, expected[variant]):
                raise
            cause = ex.__cause__
            if variant == "fail":
                assert isinstance(cause, CorrectionRejected) and origin_is_preserved(
                    str(cause)
                )
            else:
                assert origin_is_preserved(str(ex))
            expected_error = dict(
                kind=type(ex).__name__,
                message=str(ex),
                cause=type(cause).__name__ if cause else None,
                origin=str(cause) if cause else None,
            )
            return None
        else:
            assert variant not in expected
            return r


def summarize():
    with (
        warnings.catch_warnings(record=True) as w,
        linear_precision("double"),
        compact_samples(),
    ):
        warnings.simplefilter("always")
        response = run()
        elapsed = stamp()
        assert tripped
        assert not any(
            v.get()
            for v in (correction_tile_retry, integrity_tile_retry, sheet_tile_retry)
        )
        gc.collect()
        assert len(owner) == 1
        note = dict(
            variant=variant,
            case=case,
            degree=degree,
            threads=threads,
            angles=angles,
            frequencies=frequencies,
            actual_price=choice,
            pricing=plans,
            elapsed_s=elapsed,
            history=transcript,
            scope_cleared=True,
            discarded_factor_released=owner[0]() is None,
            error=expected_error,
            notices=[v.category.__name__ for v in w],
        )
        if response is None:
            assert len(captured) == target_batch - 1
            assert sum(v["event"] == "tile" for v in transcript) == (
                1 if variant == "fail" else 0
            )
            return note
        m = response["metadata"]
        sel = m.get("request_backend_selection") or m["backend_selection"]
        assert m["quality_gate"]["passed"] and sel["initial_selection"] == "compressed"
        assert origin_is_preserved(sel["failed_attempts"][0]["message"])
        assert len(sel["failed_attempts"]) == (2 if variant == "densefail" else 1)
        expected = "DenseFactor" if variant == "dense" else "CompressedFactor"
        assert len(captured) == target_batch - 1 + 4 * len(frequencies)
        assert all(it[0] == expected for it in captured[target_batch - 1 :])
        if variant == "dense":
            assert sel["selected"] == "dense" and "correction_tile_retry" not in sel
        else:
            assert (
                sel["selected"] == "compressed" and tile_reason + "_tile_retry" in sel
            )
        note.update(
            selection={
                k: v
                for k, v in sel.items()
                if k
                in (
                    "selected",
                    "initial_selection",
                    "retry_order",
                    "correction_tile_retry",
                    "integrity_tile_retry",
                    "failed_attempts",
                )
            },
            budget_checks=m.get("memory_accounting", {}).get("total_checks"),
            backend=m.get("linear_backend"),
        )
        with (
            execution_scope(options(None, "dense"), limit_blas=True),
            patch.object(sweep, "solve", verify),
        ):
            reference = solve_monostatic_rcs_2d(**args)
        assert reference["metadata"]["quality_gate"]["passed"]
        keys, v = extract(response)
        labels, y = extract(reference)
        assert keys == labels and len(verification) == 4 * len(frequencies)
        peaks = {
            (f, p): max(abs(a) for a, k in zip(y, keys) if (k[0], k[2]) == (f, p))
            for p in POL
            for f in frequencies
        }
        error = np.array(
            [abs(a - b) / peaks[k[0], k[2]] for a, b, k in zip(v, y, keys, strict=True)]
        )
        note.update(
            field_hash=hashlib.sha256(v.tobytes()).hexdigest(),
            dense_hash=hashlib.sha256(y.tobytes()).hexdigest(),
            solution_checks=verification,
            field_rows=[
                dict(
                    f=f,
                    angle=t,
                    pol=p,
                    real=a.real,
                    imag=a.imag,
                    dense_real=b.real,
                    dense_imag=b.imag,
                    dense_peak=peaks[f, p],
                    difference=e,
                )
                for ((f, t, p), a, b, e) in zip(keys, v, y, error, strict=True)
            ],
            field_max=error.max(),
            field_miss=int((error > FIELD).sum()),
            backward_miss=sum(a["residual_misses"] for a in verification),
        )
        return note


try:
    result = summarize()
    dump(out / "result.json", result)
    print(
        variant,
        result["error"],
        result.get("backend"),
        result.get("field_max"),
        result.get("backward_miss"),
    )
finally:
    dump(out / "trace.json", transcript)
