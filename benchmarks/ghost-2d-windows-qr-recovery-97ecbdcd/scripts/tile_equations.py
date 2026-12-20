"""Cross-check retained rows and all delivered solutions in a new dense assembly."""

# ruff: noqa: E402
import sys
from unittest.mock import patch
from checks import context
from config import dump, read, RAW, POL, LIMIT, FIELD

out, job = context()

import numpy as np
from ghost_backend.execution.options import execution_scope
from ghost_backend.linalg import sweep
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.twod.samples import compact_samples
from ghost_backend.linalg.refined_lu import linear_precision
from cases import definition
from metrics import fetch, fingerprint, mesh_hash

result = []


def test(name):
    folder = RAW / name
    w = read(folder / "worker.json")
    q = w["job"]
    assert (
        q["arm"] == "R" and q["profile"] == "capture" and q["threads"] == job["threads"]
    )
    assert w["backend"] == "cpu_compressed" and w["gate"]
    spec = dict(q, profile="lu", seed=None, tiles=False, rhs="off")
    s, base, opts, desc = definition(spec)
    reference = read(folder / "input.json")
    assert desc == reference
    orig = sweep.solve
    summary = []
    scale = {}

    def solve(f, b, *a, **kw):
        k = len(summary)
        event = w["batches"][k]
        pos = event["start"]
        p = event["pol"]
        assert type(f).__name__ == "DenseFactor"
        assert event["mesh"] == mesh_hash(sys._getframe(1).f_locals["mesh"])
        assert np.array_equal(b, fetch(folder, event, "b"))
        y = orig(f, b, *a, **kw)
        x = fetch(folder, event, "x")
        rp, re = f.backward_errors_by_column(x, b, f.a @ x - b)
        report = dict(
            batch=k,
            pol=p,
            first=pos,
            width=b.shape[1],
            physical_max=rp.max(),
            equilibrated_max=re.max(),
            backward_miss=int(((rp > LIMIT) | (re > LIMIT)).sum()),
        )
        path = folder / f"validation-{p}.npz"
        if path.is_file():
            with np.load(path, allow_pickle=False) as saved:
                ids, values, tail, rows, error = [
                    saved[n] for n in ("ids", "values", "tail", "rows", "error")
                ]
            n = len(x)
            score = error / np.maximum(rows, 1e-300)
            count = min(
                256,
                (n + 7) // 8,
                (32 * 2**20) // (16 * n + 16),
                max(min(64, (n + 31) // 32), int(np.sum(score > 1e-12))),
            )
            expected = np.array(
                sorted(sorted(range(n), key=lambda i: -score[i])[:count])
            )
            assert np.array_equal(ids, expected) and values.shape == (count, n)
            if pos == 0:
                assert (
                    fingerprint(values) == event["tile_sample"]
                    and list(ids) == event["tile_rows"]
                )
                assert count * (16 * n + 16) == event["sample_bytes"]
                scales = np.where(rows > 0, rows, 1.0)
                # The saved tile sample includes the original rows. Derive an
                # independent column scaling from the new dense operator.
                columns = np.zeros(n)
                for i in range(0, n, 128):
                    f.checkpoint()
                    r = slice(i, min(n, i + 128))
                    columns = np.maximum(
                        columns, np.max(abs(f.a[r, :]) / scales[r, None], axis=0)
                    )
                columns[columns == 0] = 1.0
                scale[p] = scales, columns
            scales, columns = scale[p]
            dense_rows = f.a[ids, :]
            diff = abs(values - dense_rows)
            norm = float(
                np.max(np.sum(abs(dense_rows) / scales[ids, None], axis=0) / columns)
            )
            residual = abs(dense_rows @ x - b[ids, :]) + tail[:, None] * np.max(
                abs(x), axis=0
            )
            numerator = np.sum(residual / scales[ids, None], axis=0)
            denominator = norm * np.sum(abs(x) * columns[:, None], axis=0) + np.sum(
                abs(b[ids, :]) / scales[ids, None], axis=0
            )
            assert np.all(np.isfinite(denominator)) and np.min(denominator) > 0
            check = numerator / denominator
            native = [
                ev for ev in w["tile_checks"] if ev["index"] == k and not ev["direct"]
            ]
            report.update(
                n=n,
                rows=count,
                ids=ids.tolist(),
                hash=fingerprint(values),
                dense_hash=fingerprint(dense_rows),
                abs_row_error=float(diff.max()),
                scaled_row_error=float((diff / scales[ids, None]).max()),
                row_delta_inf=float(np.max(np.sum(diff, axis=1))),
                max_tail=tail.max(),
                nonzero_tail=int(np.sum(tail != 0)),
                recomputed_sample_peak=check.max(),
                recomputed_miss=int(np.sum(check > LIMIT)),
            )
            if len(native) == 1 and not event["fallback_batches"]:
                orig_check = np.array(native[0]["errors"])
                delta = abs(check - orig_check)
                report.update(
                    check_delta=float(delta.max()),
                    check_mask_changes=int(
                        np.sum((check > LIMIT) != (orig_check > LIMIT))
                    ),
                    original_sample_peak=orig_check.max(),
                    original_miss=int(np.sum(orig_check > LIMIT)),
                )
        summary.append(report)
        return y

    with (
        patch.object(sweep, "solve", solve),
        execution_scope(opts, limit_blas=True),
        compact_samples(),
        linear_precision("double"),
    ):
        value = solve_monostatic_rcs_2d(
            geometry_snapshot=s,
            frequencies_ghz=[q["freq"]],
            elevations_deg=desc["angles"],
            geometry_units=desc["units"],
            material_base_dir=base,
            compute_condition_number=True,
            strict_quality_gate=True,
        )
    lookup = {
        (sample["theta_inc_deg"], sample["polarization"]): complex(
            sample["rcs_amp_real"], sample["rcs_amp_imag"]
        )
        for sample in value["samples"]
    }
    y = np.array([[lookup[k, p] for p in POL] for k in desc["angles"]])
    x = np.load(folder / "fields.npy", allow_pickle=False)
    diff = abs(x - y) / np.max(abs(y), axis=0)
    assert y.shape == x.shape and len(summary) == len(w["batches"])
    report = dict(
        run=name,
        field_peak=diff.max(),
        field_miss=int((diff > FIELD).sum()),
        batches=summary,
        dense_gate=value["metadata"]["quality_gate"]["passed"],
    )
    print(
        name,
        "batches",
        len(summary),
        "sampled",
        sum(a.get("rows", 0) for a in summary if a["first"] == 0),
        "max row difference",
        max(a.get("abs_row_error", 0) for a in summary),
        "max error difference",
        max(a.get("check_delta", 0) for a in summary),
        flush=True,
    )
    result.append(report)
    dump(out / "intermediate.json", result)


for name in sys.argv[1:]:
    test(name)
dump(out / "result.json", result)
