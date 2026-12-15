"""Offline evidence audit. Python 3.11+, no GHOST installation or third-party packages required."""

import argparse
import hashlib
import json
import math
from itertools import groupby
from pathlib import Path

from aggregate import (
    by_action,
    dense,
    grouped,
    order_effects,
    processes,
    read,
    recovery,
    refusals,
    timing,
)

BASE = Path(__file__).resolve().parents[1]


def close(a, b):
    assert math.isclose(float(a), float(b), abs_tol=2e-8, rel_tol=2e-9), (a, b)


def summary_check(results, name, computed):
    saved = read(results, name)
    for actual, wanted in zip(saved, computed, strict=True):
        assert set(actual) == set(wanted)
        for k, val in wanted.items():
            if isinstance(val, float):
                assert math.isclose(float(actual[k]), val, rel_tol=2e-9), (k, actual[k], val)
            else:
                assert actual[k] == ("" if val is None else str(val)), (k, actual[k], val)


def diagnostic(results):
    batches = read(results, "diagnostic_batches")
    cols = read(results, "columns")
    raw = [
        r for r in cols if r["run"] == "diag-control" and r["pol"] == "HH" and int(r["GHz"]) >= 8
    ]
    assert len(raw) == 3 * 256
    failures = [r for r in raw if r["failed"] == "1"]
    for r in cols:
        assert int(r["index"]) == int(float(r["angle"])) == int(r["start"]) + int(r["local"])
        assert (r["failed"] == "1") == (float(r["checked"]) > 1e-12)
        assert math.isclose(
            float(r["checked"]),
            max(float(r[k]) for k in ("dim", "physical", "sample", "bare")),
            rel_tol=1e-10,
        )
        assert math.isclose(
            float(r["dom_fraction"]),
            float(r["dom_term"]) / max(float(r["dim"]), 1e-300),
            rel_tol=1e-9,
            abs_tol=1e-20,
        )
    assert all(
        r["row_active"] == "0" and float(r["row_b"]) == 0 and float(r["dim"]) > 1e-12
        for r in failures
    )
    assert [sum(r["GHz"] == str(f) for r in failures) for f in (8, 9, 10)] == [5, 25, 17]
    second = [
        r
        for r in cols
        if r["run"] == "diag-refine"
        and r["pol"] == "HH"
        and r["GHz"] == "9"
        and r["start"] == "256"
    ]
    assert [int(r["index"]) for r in second if r["failed"] == "1"] == list(range(273, 339))
    peak = max(second, key=lambda r: float(r["checked"]))
    k = next(
        b
        for b in read(results, "basis")
        if b["run"] == peak["run"]
        and b["pol"] == "HH"
        and b["GHz"] == "9"
        and b["start"] == "256"
        and b["k"] == peak["dom"]
    )
    close(float(k["den"]) * float(peak["dom_c"]) / float(peak["dim_den"]), peak["dom_amp"])
    assert all(float(r["max_checked"]) <= 1e-12 for r in batches if r["mode"] == "compact")
    repairs = read(results, "corrections")
    assert all(float(r["before"]) > 1e-12 >= float(r["checked"]) for r in repairs)
    selected = [r for r in repairs if r["run"] == "diag-refine"]
    assert len(selected) == 122
    print(
        f"Verified {len(failures)} stock first-batch failures and {len(selected)} selective corrections."
    )
    print(
        f"Second-batch peak at {peak['angle']} degrees, basis {k['k']}, amplification {float(peak['dom_amp']):,.0f}."
    )


def history(results):
    trace = read(results, "historic-b2")
    blocks = [list(rows) for _, rows in groupby(trace, key=lambda r: r["cpu_s"])]

    def span(b):
        return float(b[-1]["offset_s"]) - float(b[0]["offset_s"])

    block = max(blocks, key=span)
    assert len(block) == 92 and abs(span(block) - 9.855) < 0.001
    assert len({(r["rss_bytes"], r["private_bytes"]) for r in block}) == 1
    assert float(block[0]["host_cpu_s"]) < float(block[-1]["host_cpu_s"])
    from datetime import datetime

    events = read(results, "historic-events")
    times = [datetime.fromisoformat(e["time"]) for e in events]
    assert [int(e["event"]) for e in events] == [8231, 25, 300, 303, 300, 303]
    assert (
        times[0]
        < datetime.fromisoformat(block[0]["utc_estimate"])
        < times[1]
        < datetime.fromisoformat(block[-1]["utc_estimate"])
        < times[2]
    )
    ctx = json.loads((results / "event-context.json").read_text())
    assert (
        ctx["snapshot_initiated"] and ctx["storage_timeout"] and ctx["timeout_matches_trace_volume"]
    )
    assert any(c["channel"] == "System" and 25 in c["event_ids"] for c in ctx["channels"])
    assert (
        datetime.fromisoformat(ctx["begin_utc"])
        < times[0]
        < times[-1]
        < datetime.fromisoformat(ctx["end_utc"])
    )
    print(f"Historical pause {span(block):.5f} s. Volsnap 25 falls inside its sampled CPU plateau.")


def check_pairs(results, design, runs, periods, pairs):
    by_process = [p for p in pairs if p["case"] == "process"]
    fingerprints = json.loads((results / "harness.json").read_text())
    assert all(
        hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()[:16] == key
        for key, files in fingerprints.items()
    )
    assert all(r["harness"] in fingerprints for r in runs.values())
    assert all(runs[p["control"]]["harness"] == runs[p["candidate"]]["harness"] for p in by_process)
    seen = [p[k] for p in by_process for k in ("control", "candidate")]
    assert len(seen) == len(set(seen)) == 2 * len(design["pairs"])
    assert set(seen) == {r for r in runs if runs[r]["profile"] == "timing"}
    ordered = sorted(runs.values(), key=lambda r: r["start"])
    assert all(x["end"] <= y["start"] for x, y in zip(ordered, ordered[1:]))
    labels = [r["run"] for r in ordered]
    freq = {(name, block["case"]): block for (name,), rows in periods.items() for block in rows}
    fields = grouped(read(results, "matched_fields"), "reference", "run", "case")
    factors = {(r["run"], r["case"], r["pol"]): r for r in read(results, "factors")}
    verified = 0
    all_factors = 0
    for p in pairs:
        a, b, key = p["control"], p["candidate"], p["case"]
        assert runs[a]["case"] == runs[b]["case"] and runs[a]["mode"] == "stock"
        assert runs[b]["mode"] == p["mode"]
        if key == "process":
            left, right = runs[a], runs[b]
            wall, peak = "wall_s", "peak_MiB"
            assert abs(labels.index(a) - labels.index(b)) == 1
        else:
            left, right = freq[a, key], freq[b, key]
            assert left["dofs"] == right["dofs"]
            wall, peak = "seconds", "sampled_MiB"
            assert sorted(x["pol"] for x in fields[a, b, key]) == ["HH", "VV"]
            primary = p["group"] in ("band", "sweep", "repeat", "repband")
            for pol in ("VV", "HH"):
                x, y = factors[a, key, pol], factors[b, key, pol]
                for k in (
                    "operator",
                    "queries",
                    "coefficients",
                    "rank",
                    "inverse_rank",
                    "operator_bytes",
                    "inverse_bytes",
                    "operator_forecast",
                    "inverse_forecast",
                ):
                    assert x[k] == y[k] and (x[k] or not primary), (a, b, key, pol, k)
                verified += int(primary)
                all_factors += 1
        close(p["stock_s"], left[wall])
        close(p["candidate_s"], right[wall])
        close(p["stock_MiB"], left[peak])
        close(p["candidate_MiB"], right[peak])
        for name in ("assembly", "factor", "angular"):
            close(p[name + "_delta_s"], float(right[name + "_s"]) - float(left[name + "_s"]))
        close(p["pct"], 100 * (float(p["candidate_s"]) / float(p["stock_s"]) - 1))
        close(p["delta_s"], float(p["candidate_s"]) - float(p["stock_s"]))
        close(p["delta_MiB"], float(p["candidate_MiB"]) - float(p["stock_MiB"]))
    assert verified == 208
    assert all_factors == 2 * (len(pairs) - len(by_process))
    print(
        f"Verified {all_factors} matched operators including {verified} primary and {len(seen)} unique timing processes."
    )


def repeatability(results, runs, design):
    """Cross-check the documented failed angles, repeated diagnostics and chronological order."""
    order = [j[0] for j in design["jobs"] if j[3] != "monitor"]
    assert sorted(runs, key=lambda key: runs[key]["start"]) == order
    assert set(runs).isdisjoint({r["run"] for r in read(results, "attempts")})
    failed = grouped(
        [r for r in read(results, "columns") if r["failed"] == "1"], "run", "GHz", "pol", "start"
    )

    def rejected(label, frequency, pol, start):
        return [int(float(r["angle"])) for r in failed[label, frequency, pol, start]]

    operator = grouped(read(results, "diagnostic_batches"), "run", "GHz", "pol", "start")
    for original, confirm in (
        ("diag-control", "confirm-stock"),
        ("diag-refine", "confirm-refine"),
        ("diag-compact", "confirm-compact"),
    ):
        keys = [key[1:] for key in operator if key[0] == original]
        assert keys and sorted(keys) == sorted(key[1:] for key in operator if key[0] == confirm)
        for key in keys:
            (x,), (y,) = operator[(original,) + key], operator[(confirm,) + key]
            assert all(x[k] == y[k] for k in ("columns", "rank", "retained", "failed", "corrected"))
            assert rejected(original, *key) == rejected(confirm, *key)
    primary = {
        p[k]
        for p in design["pairs"]
        if p["group"] in ("sweep", "repeat", "band", "repband")
        for k in ("control", "candidate")
    }
    total = 0
    for b in read(results, "batches"):
        if (
            b["run"] not in primary
            or b["pol"] != "HH"
            or b["case"] not in ("air8", "air9", "air10")
        ):
            continue
        total += 1
        mode = runs[b["run"]]["mode"]
        label = {
            "stock": "diag-control",
            "refine": "diag-refine",
            "compact": "diag-compact",
            "balance": "diag-balanced",
        }[mode]
        expected = rejected(label, b["case"][3:], "HH", b["start"])
        assert json.loads(b["failed_angles"]) == expected
        if mode == "stock":
            assert b["action"] == ("retry" if b["start"] == "0" else "suspended")
        else:
            assert b["action"] == ("refined" if expected else "accepted")
    assert total == 32 * 3 * 2
    captured = {
        (r["case"].removeprefix("geometry-"), r["mode"])
        for r in runs.values()
        if r["profile"] == "capture"
    }
    audited = {(r["case"], r["mode"]) for r in read(results, "dense_rows")}
    assert captured == audited
    print(
        f"Rechecked {total} primary HH batches and independent repeats. Dense audits cover all {len(audited)} captures."
    )


def check_angles(results, runs):
    """Validate per-angle evidence against the same independent LU and capture."""
    blocks = read(results, "dense_rows")
    earlier = grouped(blocks, "case", "mode", "pol")
    reruns = read(results, "dense_rerun")
    for (ref, *keys), group in grouped(reruns, "reference", "case", "mode", "pol").items():
        key = tuple(keys)
        assert sum(int(b["columns"]) for b in group) == 361
        assert group[0]["reference"] != earlier[key][0]["reference"]
        assert sum(int(b["failed"]) for b in group) == sum(int(b["failed"]) for b in earlier[key])
    checked = grouped(blocks + reruns, "reference", "case", "mode", "pol")
    fields = {
        (r["reference"], r["run"], r["pol"]): r
        for table in ("dense_fields", "rerun_fields")
        for r in read(results, table)
    }
    controls = [
        dict(r, pol=p) for p in ("VV", "HH") for r in read(results, p.lower() + "_controls")
    ]
    assert {r["case"] for r in controls} == {
        "coat",
        "bridge60",
        "tilted60",
        "slabs4",
        "bodies600",
        "bridge600",
        "bodies100mm",
    }
    assert len(controls) == 361 * 7 * 2
    for r in controls:
        assert r["action"] == "direct" and r["mode"] == "direct"
        assert math.isclose(float(r["dense"]), float(r["equilibrated"]), rel_tol=1e-10)
        norms = [float(r[k]) for k in ("dense", "retained", "discrepancy")]
        assert min(norms) >= 0 and 2 * max(norms) <= (1 + 2e-10) * sum(norms)
        for term in ("dense", "discrepancy"):
            if float(r[term]):
                assert 0 <= int(r[term + "_row"]) < int(r["n"])
                assert 0 < float(r[term + "_share"]) <= 1
                assert 1 <= int(r[term + "_n50"]) <= int(r[term + "_n90"]) <= int(r["n"])
    angles = [
        dict(r, pol="HH") for r in read(results, "hh_airfoil") + read(results, "hh_transfer")
    ] + controls
    group = grouped(angles, "reference", "case", "mode", "pol")
    expected_modes = {"stock", "refine", "compact", "balance", "probe", "orthogonal"}
    for case in ["air8", "air9", "air10", "coat", "tilted60", "bridge60"]:
        required = expected_modes if case.startswith("air") else expected_modes | {"direct"}
        assert {m for _, c, m, pol in group if c == case and pol == "HH"} == required
    for (ref, case, mode, pol), records in group.items():
        assert [int(r["angle"]) for r in records] == list(range(361))
        for r in records:
            assert r["action"] in {"retry-failed", "retry-other", "corrected", "passed", "direct"}
            assert math.isfinite(float(r["relative_x_L2"])) and float(r["relative_x_L2"]) >= 0.0
        label = "capture-" + case + "-" + mode
        assert label in runs and runs[ref]["profile"].startswith("audit-")
        f = fields[ref, label, pol]
        for row in records:
            change = math.hypot(float(row["delta_real"]), float(row["delta_imag"]))
            assert math.isclose(
                float(row["normalized"]), change / float(f["reference_peak"]), rel_tol=2e-10
            )
        assert math.isclose(
            max(float(r["normalized"]) for r in records), float(f["normalized"]), rel_tol=2e-10
        )
        assert [int(r["angle"]) for r in records if float(r["normalized"]) > 1e-10] == json.loads(
            f["over_angles"]
        )
        for b in checked[ref, case, mode, pol]:
            start = int(b["start"])
            chunk = records[start : start + int(b["columns"])]
            for k in ("physical", "equilibrated"):
                assert max(float(r[k]) for r in chunk) == float(b[k])
            assert [
                int(r["angle"])
                for r in chunk
                if max(float(r[k]) for k in ("physical", "equilibrated")) > 1e-12
            ] == json.loads(b["failed_angles"])
    print(f"Verified {len(angles)} individual residual and field checks.")


def storage_check(base, results, runs):
    """Independent consistency checks on file-backed reference-only solves."""
    built = json.loads((results / "build.json").read_text())
    assert (
        built["restored_handler"]
        and built["owned_allocations_released"] == 3
        and built["invalid_sizes_rejected"] == 5
    )
    source = (base / "scripts" / "owned_storage.c").read_text(encoding="utf8").encode()
    assert hashlib.sha256(source).hexdigest() == built["source_lf_sha256"]
    mapped = grouped(read(results, "mapped"), "run", "pol")
    plans = grouped(read(results, "plans"), "run", "pol")
    expected = {
        (name, pol)
        for name, r in runs.items()
        if r["profile"].startswith(("audit-mapped-", "audit-calibration-"))
        for pol in ("VV", "HH")
    }
    assert expected == set(mapped) and expected
    for key, recs in mapped.items():
        (r,) = recs
        (p,) = plans[key]
        assert p["model"] == "dense_phase_v1" and p["paired_assembly"] == "False"
        assert (
            p["residual_storage"]
            == p["residual_storage_requested"]
            == r["residual_storage"]
            == "disk"
        )
        assert (
            r["matrix_charged_in_full"] == r["released"] == "True"
            and r["handler"] == "ghost_reference_file"
        )
        size = 16 * int(r["n"]) ** 2
        assert int(p["system_dofs"]) == int(r["n"])
        assert (
            size
            == int(r["buffer_bytes"])
            == int(r["original_spool_bytes"])
            == int(p["matrix_bytes"])
            == int(p["temporary_disk_bytes"])
        )
        assert int(r["admission_bytes"]) >= int(r["assembly_forecast_bytes"]) >= size
        assert int(p["assembly_bytes"]) == int(r["assembly_forecast_bytes"])
        assert int(p["peak_bytes"]) == max(
            int(p[k]) for k in ("assembly_bytes", "factor_bytes", "solve_bytes")
        )
        assert int(p["peak_bytes"]) <= int(p["capacity_bytes"])
        assert 1 <= int(p["angle_batch_size"]) <= 256
    controls = read(results, "storage_control")
    assert {r["case"] for r in controls} == {"air1", "air6"} and len(controls) == 8
    ordinary = grouped(read(results, "dense_rows"), "case", "mode", "pol", "start")
    for r in controls:
        (p,) = ordinary[r["case"], r["mode"], r["pol"], r["start"]]
        assert (r["reference"], r["pol"]) in mapped and (p["reference"], p["pol"]) not in mapped
        assert all(p[k] == v for k, v in r.items() if k not in ("reference", "storage"))
    repeated = read(results, "dense_repeats")
    assert all(r["pass_1e_minus_10"] == "True" for r in repeated)
    for r in repeated:
        if r["run"] == "audit-calibration-owned-air6":
            assert (
                r["different"] == "0" and runs[r["reference"]]["sha256"] == runs[r["run"]]["sha256"]
            )
    print(f"Verified {len(mapped)} owned matrix allocations and {len(controls)} storage controls.")


def check_integrity(results, runs, design):
    settings = json.loads((results / "settings.json").read_text())
    for label, s in settings.items():
        width = {"air9w128": 128, "air9w192": 192}.get(label.split("-")[0], 256)
        assert (s["blas_threads"], s["assembly_threads"], s["angle_batch_size"]) == (4, 4, width)
        assert s["temporary_directory"] == "" and s["ram_budget_gib"] is None
        assert s["rhs_compression"] == ("off" if s["factorization"] == "dense" else "auto")
    sheet_rows = [r for r in read(results, "factors") if r["sheet_checked"]]
    assert sheet_rows
    for r in sheet_rows:
        before, checked = float(r["sheet_before"]), float(r["sheet_checked"])
        columns, count = int(r["sheet_corrected_columns"]), int(r["sheet_corrected_batches"])
        assert math.isfinite(before) and before >= 0 and 0 <= checked <= 1e-12
        assert (before > 1e-12) == (count > 0) == (columns > 0)
        assert columns >= count >= 0
        if r["case"] == "sheet40" and r["pol"] == "VV":
            assert (columns, count) == ((31, 1) if runs[r["run"]]["mode"] == "balance" else (40, 2))
    geometry = json.loads((results / "geometry.json").read_text())
    assert all(len(g["snapshot_sha256"]) == 64 for g in geometry.values())
    controls = {
        p["control"]
        for p in design["pairs"]
        if p["group"] in ("band", "sweep", "repeat", "repband")
    }
    primary = controls | {p["candidate"] for p in design["pairs"] if p["control"] in controls}
    observed = read(results, "peak")
    assert len({r["run"] for r in observed} & primary) == 32
    for r in observed:
        close(r["peak_MiB"], runs[r["run"]]["peak_MiB"])
        if r["run"] in primary:
            assert (r["GHz"], r["pol"], r["start"], r["previous"], r["event"]) == (
                "10",
                "VV",
                "0",
                "checked",
                "end",
            )
    for (name,), ev in grouped(read(results, "peak_detail"), "run").items():
        vals = [float(item["high_MiB"]) for item in ev]
        assert vals == sorted(vals)
        close(max(vals), runs[name]["peak_MiB"])
    source = read(results, "norm-source")
    assert len(source) == 2 and {r["run"] for r in source} == {
        "memory-norm-stock",
        "memory-norm-compact",
    }
    for key in ("norm_lf_sha256", "relative_lf_sha256"):
        assert len({r[key] for r in source}) == 1 and len(source[0][key]) == 64
    for r in source:
        assert r["has_conjugate_product"] == "True"
        events = {
            v["event"]: v
            for v in read(results, "peak_detail")
            if v["run"] == r["run"] and v["pol"] == "VV" and v["start"] == "0"
        }
        before, after = events["norm_complex_begin"], events["norm_complex_end"]
        size = 28402 * 256
        for kind, width in (("complex", 16), ("real", 8)):
            for side in ("begin", "end"):
                event = events[f"norm_{kind}_{side}"]
                assert int(event["rows"]) * int(event["columns"]) == size
                assert int(event["array_bytes"]) == size * width
        top = float(after["high_MiB"])
        assert top > float(before["high_MiB"])
        close(top, runs[r["run"]]["peak_MiB"])
        assert runs[r["run"]]["sha256"] == runs["capture-air10-" + runs[r["run"]]["mode"]]["sha256"]
    target = read(results, "alignment")
    assert len(target) == 32 and {r["run"] for r in target} == controls
    for r in target:
        k = "at_s" if r["match"] == "wall" else "cpu_since_first_sample_s"
        close(abs(float(r[k]) - float(r["target_s"])), r["distance_s"])
    test = json.loads((results / "incidents.json").read_text())
    assert any(r["run"] == "wait-monitor" and r["returncode"] == 0 and r["stacks"] for r in test)
    windows = json.loads((results / "plateaux.json").read_text())
    assert any(
        s["run"] == "wait-monitor"
        and s["kind"] == "flat"
        and any(t["captured_inside"] for t in s["snapshots"])
        for s in windows
    )
    for s in windows:
        assert s["elapsed_s"] >= 0.65 and s["samples"] >= 2
        assert 0 <= s["delta"]["cpu_seconds"] <= (0 if s["kind"] == "flat" else 0.03125)
        for t in s["within"]:
            assert 0 <= t["relative_s"] <= s["elapsed_s"]
        for w in s["snapshots"]:
            if w["captured_inside"]:
                assert 0 <= w["record_s"] <= s["elapsed_s"]
    for r in read(results, "prediction"):
        tp, fp, fn, tn = [int(r[k]) for k in ("TP", "FP", "FN", "TN")]
        assert min(tp, fp, fn, tn) >= 0 and tp + fp + fn + tn == int(r["columns"])
        assert tp + fn == int(r["failed"]) and tp + fp == int(r["flagged"])
    audits = {r["case"] for r in read(results, "dense_rows")}
    coverage = read(results, "dense_coverage")
    for r in coverage:
        assert r["reference"] in runs and int(r["runs"]) > 0
        assert runs[r["example"]]["mode"] == r["mode"]
        if r["matches_capture"]:
            assert runs[r["matches_capture"]]["sha256"] == r["field_sha256"]
        assert (r["fields_pass"] == "True") == (max(float(r["VV"]), float(r["HH"])) <= 1e-10)
    seen = {
        (r["case"], r["mode"], r["profile"], r["field_sha256"]): int(r["runs"]) for r in coverage
    }
    from collections import Counter

    expected = Counter(
        (r["case"], r["mode"], r["profile"], r["hash"])
        for r in read(results, "frequencies")
        if r["profile"]
        in ("timing", "diagnose", "projection", "memory", "memory-norm", "admission")
        and ("air9" if r["case"] in ("air9w128", "air9w192") else r["case"]) in audits
    )
    assert seen == expected
    for r in read(results, "dense_rows"):
        angles = json.loads(r["failed_angles"])
        assert len(set(angles)) == len(angles) == int(r["failed"])
        assert all(int(r["start"]) <= p < int(r["start"]) + int(r["columns"]) for p in angles)
        assert bool(angles) == (max(float(r["physical"]), float(r["equilibrated"])) > 1e-12)
    for (case, mode, pol), rows in grouped(
        read(results, "dense_rows"), "case", "mode", "pol"
    ).items():
        covered = [
            i for r in rows for i in range(int(r["start"]), int(r["start"]) + int(r["columns"]))
        ]
        assert covered == list(range(361)) and case in geometry
        assert "capture-" + case + "-" + mode in runs and pol in ("VV", "HH")


def check_repair(results, runs):
    """Check failed chunks and step-by-step diagnostics before any direct retry."""
    logged = read(results, "rechecks")
    batches = {(r["run"], r["case"], r["pol"], r["start"]): r for r in read(results, "batches")}

    def key(r):
        return (r["run"], r["case"], r["pol"], r["start"])

    assert len({key(r) for r in logged}) == len(logged)
    diagnostic_rows = [r for r in logged if runs[r["run"]]["profile"] == "diagnose"]
    steps = grouped(read(results, "correction_steps"), "run", "GHz", "pol", "start")
    columns = {(r["run"], r["GHz"], r["pol"], r["index"]): r for r in read(results, "columns")}
    corrections = {
        (r["run"], r["GHz"], r["pol"], r["index"]): r for r in read(results, "corrections")
    }

    def same(a, b):
        assert math.isclose(float(a), float(b), rel_tol=2e-10), (a, b)

    for r in logged:
        n, t, u, a = [
            int(r[k]) for k in ("initial", "first_columns", "unattempted", "extra_columns")
        ]
        mode = runs[r["run"]]["mode"]
        failed = json.loads(r["first_failed_angles"])
        untouched = json.loads(r["unattempted_angles"])
        extra = json.loads(r["extra_angles"])
        assert 0 < t <= n and t + u == n and len(untouched) == u
        assert len(failed) == len(set(failed)) == int(r["first_failed"]) <= t
        assert a == len(extra) and set(extra) <= set(failed) and not set(failed) & set(untouched)
        assert not a or (
            mode == "twice-refine" and 0 < float(r["extra_s"]) <= float(r["elapsed_s"])
        )
        assert bool(failed) == (max(float(r["first_max"]), float(r["first_sample"])) > 1e-12)
        ok = r["disposition"] == "repaired"
        if ok:
            assert not r["refusal"] and not u and failed == extra and not int(r["extra_failed"])
            if extra:
                assert max(float(r["extra_max"]), float(r["extra_sample"])) <= 1e-12
        else:
            assert r["disposition"] == "unrecovered" and r["refusal"]
        if runs[r["run"]]["profile"] == "timing":
            b = batches[key(r)]
            assert int(b["attempted_bad"]) == n and ((b["action"] == "refined") == ok)
            original = json.loads(b["failed_angles"])
            assert original[t:] == untouched and set(failed) <= set(original[:t])
            if not ok:
                assert b["action"] == "retry" and b["full_retry"] == b["columns"]
            same(r["elapsed_s"], b["repair_s"])
    assert len(steps) == len(diagnostic_rows)
    for r in diagnostic_rows:
        name, case, pol, start = key(r)
        ghz = (
            case.removeprefix("air")
            if case.startswith("air")
            else "9"
            if case == "curved9"
            else None
        )
        rows = steps[name, ghz, pol, start]
        prev = {}
        for stage, prefix in [(1, "first"), (2, "extra")]:
            block = [e for e in rows if int(e["step"]) == stage]
            assert len(block) == int(r[prefix + "_columns"])
            if block:
                same(max(float(e["checked"]) for e in block), r[prefix + "_max"])
                same(max(float(e["sampled"]) for e in block), r[prefix + "_sample"])
            bad = []
            for e in block:
                k = (name, ghz, pol, e["index"])
                assert int(e["index"]) == float(e["angle"]) and columns[k]["failed"] == "1"
                assert (k in prev) == (stage == 2)
                before = prev.get(k, columns[k])
                same(e["before"], before["checked"])
                assert float(e["before"]) > 1e-12
                measured = max(
                    float(e[s]) for s in ("checked", "physical", "dimensionless", "sampled")
                )
                same(measured, e["checked"])
                assert (e["passed"] == "1") == (measured <= 1e-12)
                if measured > 1e-12:
                    bad.append(int(e["index"]))
                assert e["disposition"] == (
                    "repaired" if r["disposition"] == "repaired" else "whole retry"
                )
                prev[k] = e
            assert len(bad) == int(r[prefix + "_failed"])
            if stage == 1:
                assert bad == json.loads(r["first_failed_angles"])
        for k, e in prev.items():
            if r["disposition"] == "repaired":
                assert e["passed"] == "1"
                for field in ("checked", "dimensionless", "physical", "sampled"):
                    same(e[field], corrections[k][field])
            else:
                assert k not in corrections
    print(
        f"Verified {len(logged)} correction attempts with {sum(map(len, steps.values()))} diagnostic column steps."
    )


def check_trials(results, runs):
    """All rejected columns have their own full-row test on the original dense A."""
    observed = read(results, "trial_errors")
    groups = grouped(observed, "case", "pol", "start")
    logs = {
        (r["case"], r["pol"], r["start"]): r
        for r in read(results, "rechecks")
        if r["run"] == "capture-" + r["case"] + "-twice-refine"
    }
    assert set(groups) == set(logs)
    for key, records in groups.items():
        case, pol, start = key
        r = logs[key]
        cols = grouped(records, "angle")
        assert len(cols) == int(r["initial"])
        for stage, prefix in [(1, "first"), (2, "extra")]:
            chunk = [e for e in records if int(e["step"]) == stage]
            assert len(chunk) == int(r[prefix + "_columns"])
            if chunk:
                assert math.isclose(
                    max(float(e["checked"]) for e in chunk),
                    float(r[prefix + "_max"]),
                    rel_tol=1e-10,
                )
        assert sorted(
            int(e["angle"]) for e in records if e["step"] == "1" and float(e["checked"]) > 1e-12
        ) == json.loads(r["first_failed_angles"])
        assert sorted(int(e["angle"]) for e in records if e["step"] == "2") == json.loads(
            r["extra_angles"]
        )
        for (angle,), items in cols.items():
            assert int(start) <= int(angle) <= 360 and 1 <= len(items) <= 3
            x = sorted(items, key=lambda e: int(e["step"]))
            assert [int(e["step"]) for e in x] == list(range(len(x)))
            assert float(x[0]["checked"]) > 1e-12
            if r["disposition"] == "repaired":
                assert x[-1]["accepted"] == "True" and float(x[-1]["checked"]) <= 1e-12
                assert float(x[-1]["relative_movement"]) == 0 and len(x) >= 2
            else:
                assert x[-1]["accepted"] == "False"
            assert all(e["accepted"] == "False" for e in x[:-1])
            for item in x:
                ref = runs[item["reference"]]
                assert ref["profile"].startswith("audit-") and ref["case"] == "geometry-" + case
                assert bool(item["dense_failed"] == "True") == (
                    max(float(item[k]) for k in ("dense_physical", "dense_equilibrated")) > 1e-12
                )
                assert float(item["checked"]) >= max(
                    float(item[k]) for k in ("physical", "dimensionless", "sampled")
                )
                for suffix in ("physical", "equilibrated"):
                    total, kept, delta = [
                        float(item[prefix + "_" + suffix])
                        for prefix in ("dense", "retained", "discrepancy")
                    ]
                    # Same denominator and norm, reported to 12 significant figures.
                    assert min(total, kept, delta) >= 0 and 2 * max(total, kept, delta) <= (
                        total + kept + delta
                    ) * (1 + 2e-10)
    print(f"Verified {len(observed)} full-row trial diagnostics on {len(groups)} batches.")


def check_pause_counters(results):
    """Reconstruct every aggregate from individual measurements, including overlapping spans."""
    windows = json.loads((results / "plateaux.json").read_text())
    counts = grouped(read(results, "pause_samples"), "run", "window")
    assert len(counts) == len(windows)
    for (run,), spans in grouped(windows, "run").items():
        for i, span in enumerate(spans):
            q = counts[run, str(i)]
            assert len(q) == span["samples"]
            for j, r in enumerate(q):
                assert int(r["sample"]) == j and r["kind"] == span["kind"]
                close(r["offset_s"], span["process_offset_s"])
                assert 0 < int(r["wset_bytes"]) <= int(r["peak_wset_bytes"])
                assert int(r["threads"]) > 0 and int(r["available_bytes"]) > 0
            elapsed = [float(r["relative_s"]) for r in q]
            close(elapsed[0], 0)
            close(elapsed[-1], span["elapsed_s"])
            gaps = [y - x for x, y in zip(elapsed, elapsed[1:])]
            assert min(gaps) > 0
            close(max(gaps), span["max_gap_s"])
            assert int(q[0]["wset_bytes"]) == span["rss_bytes"]
            assert int(q[0]["private_bytes"]) == span["private_bytes"]
            for key, v in span["delta"].items():
                close(float(q[-1][key]) - float(q[0][key]), v)
            if span["kind"] == "flat":
                assert len({r["cpu_seconds"] for r in q}) == 1
    print(f"Rebuilt {len(windows)} potentially overlapping low-CPU intervals from raw counters.")


def check_scheduling(results, runs):
    check_pause_counters(results)
    passes = [
        r
        for r in read(results, "telemetry")
        if r["case"] == "air8" and runs[r["run"]]["profile"] == "timing"
    ]
    assert len(passes) == len({r["run"] for r in passes}) == 96
    assert sum(runs[r["run"]]["mode"] == "stock" for r in passes) == 48
    assert all(
        float(r["no_cpu_s"]) == float(r["low_cpu_s"]) == 0 and int(r["unchanged"]) == 1
        for r in passes
    )
    assert sum(int(r["samples"]) for r in passes) == 50580
    assert max(float(r["max_gap_s"]) for r in passes) < 0.113
    trace = read(results, "admission_stacks")
    assert {r["run"] for r in trace} == {
        k for k, v in runs.items() if not v["profile"].startswith("audit-")
    }
    for r in trace:
        order = [
            int(r[k])
            for k in (
                "samples",
                "assembly",
                "open_under_lock",
                "three_peers",
                "repeat_owner",
                "repeat_owner_same_cpu",
            )
        ]
        assert order == sorted(order, reverse=True) and order[-1] >= 0
    evidence = json.loads((results / "event-matches.json").read_text())
    counts = json.loads((results / "event-context.json").read_text())["phase2"]
    supplied = read(results, "phase2-events")
    assert sum(e["event"] == "8231" for e in supplied) == counts["snapshot_starts"]
    assert sum(e["event"] == "25" for e in supplied) == counts["volsnap_25"]
    assert sum(e["event"] in ("300", "303") for e in supplied) == counts["shadow_dismount_records"]
    for a, b in zip(supplied, evidence, strict=True):
        assert all(b[key] == val for key, val in a.items())
        if b["run"] is not None:
            assert b["run"] in runs
    name = "stress-air9w192-compact-2-A"
    match = next(e for e in evidence if e["run"] == name and e["event"] == "8231")
    flat = match["low_counters"]
    lo, hi = match["low_from_s"], match["low_to_s"]
    partial = [v for v in flat if lo <= v["at_s"] <= hi]
    assert 0 < lo < hi < 2 and len(partial) == 7
    close(hi - lo, match["low_s"])
    close(partial[-1]["cpu_seconds"] - partial[0]["cpu_seconds"], match["low_progress_s"])
    assert len({(p["wset_bytes"], p["private_bytes"]) for p in partial}) == 1
    groups = [list(v) for _, v in groupby(partial, key=lambda r: r["cpu_seconds"])]
    close(max(g[-1]["at_s"] - g[0]["at_s"] for g in groups), match["flat_s"])
    owners = []
    for s in match["low_stacks"]:
        if not lo <= s["at_s"] <= hi:
            continue
        assert "hmatrix_assembly" in s["stages"]
        assert sum(t["lock_site"] for t in s["threads"]) == 3
        (owner,) = [t for t in s["threads"] if t["open_under_lock"]]
        assert "memory_budget.py:construction_allocation:508" in owner["frames"]
        assert owner["frames"][0] == "solver.py:_read_cgroup_int:1487"
        owners.append(owner["thread"])
    assert len(owners) == 3 and owners[0] == owners[1] != owners[2]
    assert any(r["run"] == name and int(r["repeat_owner_same_cpu"]) for r in trace)
    print(
        f"Verified {len(supplied)} subsequent events and {len(owners)} near-snapshot lock samples."
    )
    for r in runs.values():
        close(
            r["wall_s"],
            sum(float(r[k]) for k in ("before_first_s", "seconds", "between_s", "after_last_s")),
        )
        assert float(r["flat_s"]) <= float(r["low_s"])
        assert 0 <= float(r["low_progress_s"]) <= 0.03125
        assert (
            0
            <= float(r["first_sample_s"])
            <= float(r["last_sample_s"])
            <= float(r["wall_s"]) + 0.001
        )


def check_native(results, runs, design):
    scheduled = {
        j[0]
        for j in design["jobs"]
        if j[0] == "wait-ready"
        or j[3] == "admission"
        or j[3].startswith("audit-mapped-twice-refine")
        or j[0].startswith("audit-mapped-coverage-")
    }
    info = read(results, "native_observer")
    entries = json.loads((results / "native-waits.json").read_text())
    windows = grouped(entries, "run")
    assert {r["run"] for r in info} == scheduled and len(info) == len(scheduled)
    assert all(k == "wait-ready" or runs[k]["profile"] != "timing" for k in scheduled)
    for r in info:
        spans = windows[r["run"],]
        assert int(r["intervals"]) == len(spans)
        assert int(r["covered"]) == sum(bool(w["records"]) for w in spans)
        assert int(r["samples"]) > 1 and float(r["last_s"]) > float(r["first_s"]) > 0
        for s in spans:
            assert s["kind"] in ("flat", "low", "short")
            assert s["duration_s"] >= 0.30
            for e in s["records"]:
                assert 0 <= e["begin_s"] <= e["end_s"] <= s["duration_s"] + 1e-6
                assert sum(e["states"].values()) >= len(e["python"])
                assert e["main_state"] is None or e["main_state"] in e["states"]
                main = [t for t in e["python"] if t["main"]]
                assert len(main) <= 1 and all(t["state"] == e["main_state"] for t in main)
                if e["python"]:
                    assert abs(e["nearest_frame_s"]) <= 0.35
                assert all(t["state"] in e["states"] and t["frames"] for t in e["python"])
    assert any(
        t["state"].startswith("Wait/") and t["frames"][0].startswith("worker.py:main:")
        for w in windows["wait-ready",]
        for e in w["records"]
        for t in e["python"]
    )
    if "audit-mapped-repeat-air8" in scheduled:
        flat = max(
            (s for s in windows["audit-mapped-repeat-air8",] if s["kind"] == "flat"),
            key=lambda s: s["duration_s"],
        )
        close(flat["duration_s"], 4.6877998)
        assert len(flat["records"]) == 30 and all(
            t["main_state"] == "Wait/Executive" for t in flat["records"]
        )
        joined = [t for x in flat["records"] for t in x["python"] if t["main"]]
        assert len(joined) == 8 and all(
            "residual_spool.py:__init__:61" in t["frames"] for t in joined
        )
    print(f"Verified the prestarted observer in {len(info)} untimed processes.")


def check_hh_metric(results, runs):
    samples = grouped(read(results, "hh_metric"), "case")
    cases = {"air8", "air9", "air10", "air9w128", "air9w192", "curved9"}
    assert {c for (c,) in samples} == cases
    accepted = {
        (r["case"], r["angle"]): r["step"]
        for r in read(results, "trial_errors")
        if r["pol"] == "HH" and r["accepted"] == "True"
    }
    blocks = grouped(
        [
            r
            for r in read(results, "dense_rows")
            if r["mode"] == "twice-refine" and r["pol"] == "HH"
        ],
        "case",
    )
    factors = {(r["case"], r["run"]): r for r in read(results, "factors") if r["pol"] == "HH"}
    for (case,), cols in samples.items():
        assert [int(r["angle"]) for r in cols] == list(range(361))
        keys = [k for k in cols[0] if k.startswith("draw_")]
        assert len(keys) == 7
        for k in keys:
            factor = factors[case, "capture-" + case + "-" + k[5:]]
            assert factor["seed"] and factor["sample_rows"] == cols[0]["rows"]
        for r in cols:
            top = float(r["all_row_max"])
            assert top == max(float(r["sample_physical"]), float(r["sample_dimensionless"]))
            assert 0 <= int(r["worst_row"]) < int(r["n"])
            assert (top > 1e-12) == (int(r["rows_above"]) > 0)
            assert all(0 <= float(r[k]) <= top for k in keys)
            assert math.isfinite(float(r["live_sample"])) and float(r["live_sample"]) >= 0
            step = accepted.get((case, r["angle"]))
            if step:
                assert r["action"] == {"1": "first", "2": "second"}[step]
            else:
                assert r["action"] in ("untouched", "full retry")
        for b in blocks[case,]:
            i = int(b["start"])
            chunk = cols[i : i + int(b["columns"])]
            assert all(e["reference"] == b["reference"] for e in chunk)
            for key in ("physical", "equilibrated"):
                assert max(float(r["dense_" + key]) for r in chunk) == float(b[key])
    print("Verified all-row sample-metric observations for 2,166 accepted HH columns.")


def check_metrics(results, runs):
    schedule = json.loads((results.parent / "metric-checks.json").read_text())
    metrics = grouped(read(results, "metric_columns"), "case", "pol")
    replays = grouped(read(results, "metric_draws"), "case", "pol", "draw_from")
    factors = {(r["run"], r["pol"]): r for r in read(results, "factors")}
    modes = {
        "stock",
        "refine",
        "twice-refine",
        "compact",
        "balance",
        "orthogonal",
        "probe",
        "direct",
        "metric",
    }
    assert len(schedule) == 7 and len(metrics) == 14 and len(replays) == 14 * len(modes)
    for job, r in zip(schedule, read(results, "metric_controls"), strict=True):
        name, mode, case, profile = job
        c = r["case"]
        assert mode == "direct" and profile == "metric" and name == r["run"] and name not in runs
        assert case == "geometry-" + c and float(r["wall_s"]) > 0 and float(r["peak_MiB"]) > 0
        assert r["field_sha256"] == runs["capture-" + c + "-direct"]["sha256"]
        for pol in ("VV", "HH"):
            cols = metrics[c, pol]
            assert [int(x["angle"]) for x in cols] == list(range(361))
            for x in cols:
                m = float(x["maximum"])
                assert m == max(float(x["physical"]), float(x["dimensionless"]))
                assert 0 <= int(x["worst_row"]) < int(x["n"])
                assert (m > 1e-12) == (int(x["rows_above"]) > 0)
                assert 0 <= float(x["sampled_in_dense"]) <= m
                assert 0 <= float(x["direct_draw_in_dense"]) <= m
                assert math.isfinite(float(x["exact_sampled"])) and float(x["exact_sampled"]) >= 0
            for source in modes:
                blocks = replays[c, pol, source]
                assert len({b["seed"] for b in blocks}) == 1
                first = 0
                for b in blocks:
                    assert int(b["start"]) == first
                    last = first + int(b["columns"])
                    assert first <= int(b["worst"]) < last <= 361
                    assert (
                        0
                        <= float(b["maximum"])
                        <= max(float(x["maximum"]) for x in cols[first:last])
                    )
                    assert (int(b["fails"]) > 0) == (float(b["maximum"]) > 1e-12)
                    if source != "metric":
                        f = factors["capture-" + c + "-" + source, pol]
                        assert b["seed"] == f["seed"] and b["rows"] == f["sample_rows"]
                    if source in ("metric", "direct"):
                        column = (
                            "sampled_in_dense" if source == "metric" else "direct_draw_in_dense"
                        )
                        local = [float(x[column]) for x in cols[first:last]]
                        assert max(local) == float(b["maximum"])
                        assert int(b["fails"]) == sum(v > 1e-12 for v in local)
                    first = last
                assert first == 361
    print("Verified 5,054 fixed direct columns and the recorded validation draws.")


def check_controls(results, runs):
    controls = json.loads((results.parent / "lock-controls.json").read_text())
    assert [p[3] for p in controls] == [
        "lock-inside",
        "lock-outside",
        "lock-outside",
        "lock-inside",
    ]
    records = json.loads((results / "lock-stacks.json").read_text())
    for job, capture, row in zip(controls, records, read(results, "lock_controls"), strict=True):
        name, mode, ghz, profile = job
        assert name not in runs and name == capture["run"] == row["run"]
        assert (mode, ghz) == ("stock", "8")
        assert (profile == "lock-inside") == (row["held"] == "True")
        assert float(row["cpu_at_open_s"]) >= 57.015625 and float(row["duration_s"]) >= 4.49
        assert row["field_sha256"] == runs["capture-air8-stock"]["sha256"]
        frames = capture["stages"]
        assert int(row["frame_samples"]) == len(frames)
        assert int(row["delayed"]) == sum(r["worker_delayed"] for r in frames) > 0
        assert int(row["three_peers"]) == sum(
            r["peers_at_entry"] + r["peers_at_release"] == 3 for r in frames
        )
        assert all(0 <= r["offset_s"] <= float(row["duration_s"]) + 1e-6 for r in frames)
        peers = [r["peers_at_entry"] + r["peers_at_release"] for r in frames]
        assert (min(peers), max(peers)) == (int(row["min_at_lock"]), int(row["max_at_lock"]))
        assert sum(r["awaiting_future"] for r in frames) == int(row["awaiting_future"])
        assert sum(r["idle_workers"] == 3 for r in frames) == int(row["idle_three"])
        counters = capture["counters"]
        tail = [v for v in counters if v["offset_s"] >= 1.0]
        close(row["tail_cpu_s"], tail[-1]["cpu_seconds"] - tail[0]["cpu_seconds"])
        close(row["tail_elapsed_s"], tail[-1]["offset_s"] - tail[0]["offset_s"])
        assert len(counters) == int(row["samples"]) > 1
        assert all(0 <= r["offset_s"] <= float(row["duration_s"]) + 1e-6 for r in counters)
        assert all(a["offset_s"] < b["offset_s"] for a, b in zip(counters, counters[1:]))
        for name, key in [
            ("elapsed", "offset_s"),
            ("cpu_s", "cpu_seconds"),
            ("host_busy_s", "host_busy_seconds"),
            ("delta_rss", "wset_bytes"),
            ("delta_private", "private_bytes"),
            ("total_faults", "faults"),
            ("read_bytes", "read_bytes"),
            ("write_bytes", "write_bytes"),
        ]:
            close(row[name], counters[-1][key] - counters[0][key])
        longest = max(
            q[-1]["offset_s"] - q[0]["offset_s"]
            for _, gg in groupby(counters, key=lambda r: r["cpu_seconds"])
            if (q := list(gg))
        )
        close(row["no_cpu_s"], longest)
        native = capture["native"]
        assert (
            native["kind"] == profile and len(native["records"]) == int(row["native_samples"]) > 0
        )
        for query in native["records"]:
            assert 0 <= query["begin_s"] <= query["end_s"] <= float(row["duration_s"]) + 1e-6
            assert all(t["state"] in query["states"] and t["frames"] for t in query["python"])
    print("Recomputed CPU and lock-site measurements in four separate delay controls.")


def check_opens(results, runs):
    data = grouped(read(results, "admission"), "run")
    assert {run for (run,) in data} == {
        run for run, r in runs.items() if r["profile"] == "admission"
    }
    for (name,), rows in data.items():
        assert runs[name]["mode"] == "stock"
        checks = sum(
            int(q["calls"])
            for q in rows
            if q["operation"] == "require_construction" and q["result"] == "live"
        )
        assert checks > 0
        for key in ("cgroup_v2_limit", "cgroup_v1_limit"):
            opened = [
                r for r in rows if r["operation"] == key and r["inside_construction"] == "True"
            ]
            assert opened and all(
                r["lock_owned"] == "True" and r["result"] == "missing" for r in opened
            )
            assert sum(int(q["calls"]) for q in opened) == checks
        for r in rows:
            assert (
                int(r["calls"])
                >= int(r["over_1ms"])
                >= int(r["over_20ms"])
                >= int(r["over_250ms"])
                >= 0
            )
            assert (
                0
                <= float(r["median_us"])
                <= float(r["p95_us"])
                <= float(r["p99_us"])
                <= 1000 * float(r["max_ms"]) + 1e-6
            )
            assert float(r["sum_s"]) * 1000 + 1e-6 >= float(r["max_ms"])
    print(f"Verified {len(data)} separate memory-check diagnostics.")


def check_coverage_links(results, runs):
    """Audit primary/repeat assignment and map all reported fields to coefficient checks."""
    coverage = read(results, "dense_coverage")
    keys = {(r["case"], r["mode"]): r for r in read(results, "dense_summary")}
    # Re-create coverage from the frequency rows, including every repeat and both process orders.
    frequencies = [
        r
        for r in read(results, "frequencies")
        if r["profile"] != "capture" and not r["profile"].startswith("audit-")
    ]
    observations = grouped(frequencies, "case", "mode", "profile", "hash")
    assert len(observations) == len(coverage)
    fields = {(r["run"], r["pol"]): r for r in read(results, "dense_fields")}
    ref_changes = {
        (runs[r["reference"]]["sha256"], runs[r["run"]]["sha256"], r["pol"]): r
        for table in ("dense_repeats", "width_fields")
        for r in read(results, table)
        if r.get("mode", "dense") == "dense"
    }
    columns = 0
    for r in coverage:
        group = observations.pop((r["case"], r["mode"], r["profile"], r["field_sha256"]))
        assert len(group) == int(r["runs"]) and group[0]["run"] == r["example"]
        capture = r["matches_capture"]
        assert capture == f"capture-{r['case']}-{r['mode']}", (r["example"], capture)
        assert (
            runs[capture]["profile"] == "capture" and runs[capture]["sha256"] == r["field_sha256"]
        )
        assert (r["case"], r["mode"]) in keys
        assert (r["fields_pass"] == "True") == (max(float(r["VV"]), float(r["HH"])) <= 1e-10)
        for pol in ("VV", "HH"):
            detail = fields[capture, pol]
            assert int(r[pol + "_over"]) == int(detail["over_limit"])
            first = runs[r["reference"]]["sha256"]
            second = runs[detail["reference"]]["sha256"]
            if first == second:
                assert r[pol] == detail["normalized"] and r[pol + "_worst"] == detail["worst"]
            else:
                # Two reference computations can differ in the last digits. Check the reverse
                # triangle inequality on *absolute* complex field maxima with table rounding.
                change = ref_changes[first, second, pol]
                absolute = float(r[pol]) * float(change["reference_peak"])
                other = float(detail["absolute"])
                bound = float(change["absolute"])
                assert abs(absolute - other) <= bound + 2e-10 * max(absolute, other, bound)
        if r["profile"] == "timing":
            columns += int(r["runs"])
    assert not observations
    assert columns == len(read(results, "matched_fields")) == 912
    assert sum(int(r["runs"]) for r in coverage if r["profile"] == "projection") == 29
    primary = read(results, "dense_rows")
    repeats = read(results, "dense_rerun")
    # In the standalone audit-+direct profile the repeat marker appears on the first method.
    standalone = {r["run"] for r in runs.values() if r["profile"] == "audit-+direct"}
    assert len(standalone) == 7
    assert not any(r["reference"] in standalone for r in primary)
    blocks = grouped(repeats, "reference")
    assert all(
        {r["mode"] for r in blocks[n,]} == {"direct"}
        and sum(int(r["columns"]) for r in blocks[n,]) == 722
        for n in standalone
    )
    assert all(int(r["columns"]) == 722 and float(r["rhs_max_abs"]) == 0 for r in keys.values())
    print(
        f"Matched {len(frequencies)} results including all {columns} timings to same-method captures. "
        f"Checked {len(keys) * 722:,} unique capture columns."
    )


def check_fixed_vectors(results):
    """Independently count differences between the compressed sample metric and dense criteria."""
    metric = {(r["case"], r["pol"], r["angle"]): r for r in read(results, "metric_columns")}
    refs = {
        (r["case"], pol, r["angle"]): r
        for pol in ("VV", "HH")
        for r in read(results, pol.lower() + "_controls")
    }
    assert len(metric) == len(refs) == 5054 and metric.keys() == refs.keys()
    above = [set(), set(), set()]
    for k, r in metric.items():
        v = refs[k]
        assert int(r["n"]) == int(v["n"])
        assert float(v["physical"]) <= 1e-12
        for j, (value, limit) in enumerate(
            ((r["maximum"], 1e-12), (v["equilibrated"], 1e-12), (v["normalized"], 1e-10))
        ):
            if float(value) > limit:
                above[j].add(k)
    assert list(map(len, above)) == [0, 1796, 82] and above[1].isdisjoint(above[2])
    draws = read(results, "metric_draws")
    assert sum(int(r["columns"]) for r in draws) == 9 * len(metric)
    assert all(int(r["fails"]) == 0 for r in draws)
    for group in grouped(draws, "case", "pol").values():
        assert len({r["seed"] for r in group}) == 9
    details = read(results, "hh_metric")
    assert all(float(r["all_row_max"]) <= 1e-12 for r in details)
    assert all(
        max(items, key=lambda r: float(r["all_row_max"]))["action"] == "untouched"
        for items in grouped(details, "case").values()
    )
    print(
        "All-row sample formula missed 1,796 equilibrated and 82 field exceptions on fixed direct vectors."
    )


def verify_tests(results):
    fixtures = json.loads((results / "recorder-tests.json").read_text())
    assert fixtures["executions"] == len(set(fixtures["success"])) == 10
    for family, count in (("test_metrics", 5), ("test_trials", 5)):
        assert sum(t.startswith(family + ".") for t in fixtures["success"]) == count
    print("Verified ten separate recorder fixture results.")
    groups = {}
    for suffix in ("-initial", ""):
        tests = json.loads((results / ("tests" + suffix + ".json")).read_text())
        modes = {"injection", "stock", "compact", "balance", "refine", "orthogonal", "probe"}
        if not suffix:
            modes.add("twice-refine")
        assert {(r["mode"], r["projection"]) for r in tests} == {
            (m, p) for m in modes for p in (0, 1)
        }
        assert len(tests) == 2 * len(modes) and all(
            r["exit"] == 0 and r["status"] == "OK" for r in tests
        )
        test_index = json.loads((results / ("test-index" + suffix + ".json")).read_text())
        groups[suffix] = test_index["ordered"]
        for config, observed in zip(tests, test_index["comparisons"], strict=True):
            assert (config["mode"], config["projection"]) == (
                observed["mode"],
                observed["projection"],
            )
            family = "injection" if config["mode"] == "injection" else "solver"
            ids = test_index["ordered"][family]
            assert family == observed["family"] and len(ids) == len(set(ids)) == config["count"]
            assert len(ids) == ((28 if suffix else 46) if family == "injection" else 146)
            assert (
                hashlib.sha256("\n".join(ids).encode()).hexdigest()
                == observed["ordered_test_ids_sha256"]
            )
        print(
            f"{'Initial' if suffix else 'Final'} tests passed {sum(t['count'] for t in tests)} executions in {len(tests)} configurations."
        )
    assert groups["-initial"]["solver"] == groups[""]["solver"]
    assert set(groups["-initial"]["injection"]) < set(groups[""]["injection"])


def show_findings(results, records, orders):
    """Print the cross-block comparisons and dense exceptions used by the report."""
    for r in orders:
        if r["mode"] in ("compact", "refine", "twice-refine") and r["workload"] in (
            "1,2,3,4,5,6,7,8,9,10",
            "8,9,10",
        ):
            print(
                f"{r['workload'].split(',')[0]}-10 GHz {r['mode']:12} "
                f"{r['wins']}/{r['pairs']} faster, {r['stock_s']:.2f} to {r['candidate_s']:.2f} s "
                f"({r['pct']:+.2f}%), angular {r['delta_angular_s']:+.2f} s, peak {r['delta_peak_MiB']:+.2f} MiB"
            )
    named = {"stock", "compact", "refine", "twice-refine", "balance", "orthogonal", "probe"}
    foil = [
        r for r in records if r["case"] in {f"air{i}" for i in range(1, 11)} and r["mode"] in named
    ]
    assert len(foil) == 70 and all(r["pass_all"] for r in foil)
    print(
        f"Full-band methods passed {sum(r['columns'] for r in foil):,} columns against same-mesh dense LU."
    )
    extra = {"unit", "mask", "discard", "direct", "precheck", "screen"}
    upper = [r for r in records if r["case"] in {"air8", "air9", "air10"}]
    assert {(r["case"], r["mode"]) for r in upper} == {
        (case, mode) for case in ("air8", "air9", "air10") for mode in named | extra
    }
    assert len(upper) == 39 and all(r["pass_all"] for r in upper)
    repeats = [
        r for r in read(results, "dense_repeats") if r["run"].startswith("audit-mapped-coverage-")
    ]
    assert {(r["case"], r["pol"]) for r in repeats} == {
        (case, pol) for case in ("air8", "air9", "air10") for pol in ("VV", "HH")
    }
    assert all(int(r["different"]) == 0 for r in repeats)
    unique = foil + [r for r in upper if r["mode"] in extra]
    print(
        f"With six more high-band controls, {sum(r['columns'] for r in unique):,} stock airfoil "
        "columns passed. The three additional LUs reproduced both original reference fields."
    )
    fields = grouped(read(results, "dense_fields"), "case")
    for (case,), group in grouped([r for r in records if not r["pass_all"]], "case").items():
        rows = fields[case,]
        print(
            f"{case:12} {len(group)} captures with misses, {sum(r['failed'] for r in group):,} residual and "
            f"{sum(int(r['over_limit']) for r in rows):,} field misses, "
            f"worst equilibrated {max(r['equilibrated'] for r in group):.4g}, "
            f"VV {max(r['VV'] for r in group):.4g}, HH {max(r['HH'] for r in group):.4g}"
        )


def inventory(base):
    manifest = base / "SHA256SUMS.txt"
    if not manifest.is_file():
        raise SystemExit(
            "Missing SHA256SUMS.txt. Use a complete checkout of the evidence directory."
        )
    named = set()
    for line in manifest.read_text(encoding="utf-8").splitlines():
        expected, name = line.split("  ", 1)
        assert (base / name).resolve().is_relative_to(base.resolve()) and name not in named
        named.add(name)
        data = (base / name).read_bytes().replace(b"\r\n", b"\n")
        assert hashlib.sha256(data).hexdigest() == expected, name
    assert {"scripts/review.py", "scripts/aggregate.py", "manifest.json", "README.md"} <= named
    for path in (base / "results").iterdir():
        if path.suffix in {".csv", ".json", ".svg"}:
            assert "results/" + path.name in named
    print(f"Verified {len(named)} SHA-256 digests with normalized line endings.")


def review(base, require_dense_pass=False, show_blocks=False):
    assert not __import__("sys").flags.optimize
    inventory(base)
    results = base / "results"
    design = json.loads((base / "manifest.json").read_text())
    env = json.loads((results / "environment.json").read_text())
    assert env["main"].startswith("1e208f4") and env["candidate"].startswith("cbc136f")
    assert env["extended_cluster_limit"] == 1024 and not env["projection"]
    runs = {r["run"]: r for r in read(results, "runs")}
    assert len({job[0] for job in design["jobs"]}) == len(design["jobs"])
    assert set(runs) == {j[0] for j in design["jobs"] if j[3] != "monitor"}
    periods = grouped(read(results, "frequencies"), "run")
    for name, mode, case, profile in design["jobs"]:
        if profile == "monitor":
            continue
        r = runs[name]
        assert [r["mode"], r["case"], r["profile"]] == [mode, case, profile]
        freq = periods[name,]
        assert int(r["fields"]) == 722 * len(freq)
        assert all(
            b["quality"] == "True" and float(b["sampled_MiB"]) <= float(r["peak_MiB"]) + 0.001
            for b in freq
        )
        for key in [
            "seconds",
            "assembly_s",
            "factor_s",
            "angular_s",
            "linear_s",
            "repairs_s",
            "retry_s",
            "failed",
            "repaired",
            "retried",
        ]:
            if all(not b[key] for b in freq):
                assert not r[key]
                continue
            close(sum(float(b[key] or 0) for b in freq), r[key])
        if mode == "stock" and case == "1,2,3,4,5,6,7,8,9,10":
            assert r["sha256"] == "002938056f96baa3d82c7572aeedfc28e4f341dbab34b347002fbaf6ced0cb6d"
    pairs = read(results, "pairs")
    assert {(r["control"], r["candidate"]) for r in pairs if r["case"] == "process"} == {
        (p["control"], p["candidate"]) for p in design["pairs"]
    }
    check_pairs(results, design, runs, periods, pairs)
    repeatability(results, runs, design)
    check_integrity(results, runs, design)
    storage_check(base, results, runs)
    check_angles(results, runs)
    for r in read(results, "batches"):
        failed = json.loads(r["failed_angles"])
        assert len(failed) == len(set(failed)) == int(r["attempted_bad"])
        assert all(int(r["start"]) <= v < int(r["start"]) + int(r["columns"]) for v in failed)
        if r["action"] in ("refined", "retry"):
            assert (
                float(r["verified_peak_MiB"])
                <= float(r["recovery_peak_MiB"])
                <= float(r["peak_MiB"])
            )
            assert (
                float(r["verified_high_water_gain_MiB"]) >= 0
                and float(r["verified_private_MiB"]) > 0
            )
        if r["action"] in ("refined", "accepted"):
            assert float(r["after_max"]) <= 1e-12 and r["version_changed"] == "False"
        if r["action"] == "retry":
            assert r["full_retry"] == r["columns"]
    for r in read(results, "factors"):
        if r["operator"] == "hmatrix":
            assert float(r["sampled"]) <= 1e-12 and float(r["sample_operator"]) <= 1e-11
    for table in (
        "stock_fields",
        "width_fields",
        "dense_fields",
        "matched_fields",
        "dense_repeats",
        "rerun_fields",
    ):
        for r in read(results, table):
            assert int(r["values"]) == 361
            angles = json.loads(r["over_angles"])
            assert len(set(angles)) == len(angles) == int(r["over_limit"])
            assert bool(angles) == (r["pass_1e_minus_10"] == "False")
            assert math.isclose(
                math.hypot(float(r["worst_delta_real"]), float(r["worst_delta_imag"])),
                float(r["absolute"]),
                rel_tol=2e-10,
            )
            assert math.isclose(
                float(r["normalized"]),
                float(r["absolute"]) / float(r["reference_peak"]),
                rel_tol=1e-9,
            )
            assert (r["pass_1e_minus_10"] == "True") == (float(r["normalized"]) <= 1e-10)
    widths = read(results, "width_fields")
    assert len(widths) == 2 * 2 * 8
    for r in widths:
        assert r["case"] in ("air9w128", "air9w192")
        assert runs[r["reference"]]["case"] == "geometry-air9"
        assert runs[r["run"]]["case"] == "geometry-" + r["case"]
        assert runs[r["reference"]]["mode"] == runs[r["run"]]["mode"]
        assert r["mode"] == (
            "dense" if runs[r["run"]]["profile"].startswith("audit-") else runs[r["run"]]["mode"]
        )
    checks = dense(results)
    summary_check(results, "dense_summary", checks)
    summary_check(results, "by_action", by_action(results))
    summary_check(results, "paired_summary", timing(results))
    summary_check(results, "pooled", timing(results, pooled=True))
    summary_check(results, "recovery", recovery(results))
    summary_check(results, "refusals", refusals(results))
    summary_check(results, "process_summary", processes(results))
    orders = order_effects(results)
    summary_check(results, "order_effects", orders)
    assert sum(r["pairs"] for r in orders) == len(design["pairs"])
    for r in orders:
        assert r["AB"] == r["BA"] and r["AB"] > 0
        close(
            sum(
                r["delta_" + k] for k in ("before_first_s", "seconds", "between_s", "after_last_s")
            ),
            r["candidate_s"] - r["stock_s"],
        )
    diagnostic(results)
    history(results)
    check_repair(results, runs)
    check_scheduling(results, runs)
    check_opens(results, runs)
    check_controls(results, runs)
    check_metrics(results, runs)
    check_hh_metric(results, runs)
    check_fixed_vectors(results)
    check_coverage_links(results, runs)
    check_native(results, runs, design)
    check_trials(results, runs)
    verify_tests(results)
    print(f"{len(runs)} solver jobs and {len(design['pairs'])} pairs.")
    problems = sorted({s["case"] for s in checks if not s["pass_all"]})
    print("Dense audit exceptions retained in the evidence", problems)
    show_findings(results, checks, orders)
    for r in timing(results) if show_blocks else ():
        if r["case"] == "process":
            print(
                f"{r['group']:12} {r['mode']:12} n={r['n']}  {r['stock_s']:.2f} to {r['candidate_s']:.2f} s  {r['pct']:+.2f}%   {r['delta_MiB']:+.2f} MiB"
            )
    if require_dense_pass and (
        problems
        or any(int(r["failed"]) for r in read(results, "dense_rerun"))
        or any(r["pass_1e_minus_10"] == "False" for r in read(results, "rerun_fields"))
        or any(r["fields_pass"] != "True" for r in read(results, "dense_coverage"))
    ):
        raise SystemExit("One or more numerical comparisons failed the unchanged dense thresholds.")


if __name__ == "__main__":
    import sys

    if sys.flags.optimize:
        raise SystemExit("The evidence audit requires Python assertions.")
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=BASE)
    parser.add_argument(
        "--require-dense-pass",
        action="store_true",
        help="Also return failure if a numerical reference comparison missed its target",
    )
    parser.add_argument(
        "--show-blocks",
        action="store_true",
        help="Also print the individual timing block summaries",
    )
    args = parser.parse_args()
    review(args.root, args.require_dense_pass, args.show_blocks)
