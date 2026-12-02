"""Audit the resource ledger and every complex sample in completed desktop sweeps."""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np


def exported(run):
    with np.load(run / "result.grim", allow_pickle=False) as archive:
        meta = json.loads(str(archive["solver_metadata_json"]))["metadata"]
        assert str(archive["storage_domain"]) == "raw_field"
        assert bool(archive["raw_complex_amplitude_preserved"])
        fields = archive["rcs_complex"]
        axes = [archive[k] for k in ("azimuths", "elevations", "frequencies", "polarizations")]
        assert fields.shape == tuple(len(a) for a in axes)
        assert np.issubdtype(fields.dtype, np.complexfloating)
        assert np.isfinite(fields).all()
        diagnostics = {}
        for row in meta["frequency_metadata"]:
            info = row["metadata"]
            assert info["mesh_convergence_certified"] and info["quality_gate"]["passed"]
            diagnostics[row["frequency_ghz"]] = [
                info["linear_backend"], info["polynomial_degree"], info["panel_count"], info["published_mesh"]
            ]
        assert set(diagnostics) == set(axes[2])
        return fields, axes, diagnostics


def verify(run, reference):
    fields, axes, diagnostics = exported(run)
    baseline, original, baseline_mesh = reference
    with (run / "events.jsonl").open() as stream:
        events = sorted((json.loads(s) for s in stream), key=lambda e: e["monotonic"])
    summary = json.loads((run / "summary.json").read_text())
    settings = json.loads((run / "inputs.json").read_text())
    requested = [float(f) for f in settings["freq"].split(",")]
    assert np.array_equal(axes[2], requested)
    assert set(requested) == set(diagnostics)
    for i in (0, 1, 3):
        assert np.array_equal(axes[i], original[i])
    subset = [original[2].tolist().index(f) for f in requested]
    baseline_fields = baseline[:, :, subset, :]
    error = np.max(np.abs(fields - baseline_fields), axis=(0, 1)) / np.max(np.abs(baseline_fields), axis=(0, 1))
    matched = {f: diagnostics[f] == baseline_mesh[f] for f in requested}
    policy = summary["execution"]
    parallel = policy["mode"] == "parallel"
    active = {}
    retry_errors = []
    cpu_peak = 0
    memory_peak = 0.0
    peak_pids = 0
    published = Counter()
    completed = Counter()
    for event in events:
        kind = event["event"]
        if kind == "worker_start":
            assert event["pid"] not in active
            active[event["pid"]] = event
        elif kind == "worker_end":
            assert active.pop(event["pid"])["frequency"] == event["frequency"]
            completed[event["frequency"]] += 1
        elif kind == "worker_error":
            assert active.pop(event["pid"])["frequency"] == event["frequency"]
            assert event["error"].startswith("MemoryError"), event
            retry_errors.append(event["frequency"])
        elif kind == "frequency_published":
            published[event["frequency"]] += 1
        cpus = sum(e["cpus"] for e in active.values())
        gib = sum(e["ram_gib"] for e in active.values())
        if parallel:
            gib += policy["interpreter_reservation_gib"]
            assert cpus <= policy["cpu_budget"]
            assert gib <= policy["memory_budget_gib"] + 1e-10
        else:
            assert not active
        cpu_peak = max(cpus, cpu_peak)
        memory_peak = max(gib, memory_peak)
        peak_pids = max(peak_pids, len(active))
    assert not active and published == Counter(requested)
    assert all(count == 1 and f in published for f, count in completed.items())
    assert policy.get("units_lost_to_worker_failure", 0) == 0
    assert policy["computed_frequencies"] == len(requested) and policy["reused_frequencies"] == 0
    return {
        "run": run.name, "wall_s": summary["elapsed_s"], "sampled_tree_peak_gib": summary["peak_tree_rss"] / 1024**3,
        "count": int(fields.size), "ordered_frequencies_ghz": requested,
        "per_frequency_mesh_and_backend_matches": matched, "certification_and_quality_all_pass": True,
        "field_bit_identical": bool(np.array_equal(fields, baseline_fields)), "max_normalized_field_change": float(error.max()),
        "normalized_field_change_by_frequency_and_polarization": error.tolist(),
        "peak_active_distinct_worker_pids": peak_pids, "peak_concurrent_cpu_grants": cpu_peak,
        "parent_solved_frequencies": sorted(set(requested) - set(completed)), "worker_memory_retries": retry_errors,
        "peak_concurrent_reserved_gib_including_pool": memory_peak if parallel else None,
        "recorded_budget_gib": policy.get("memory_budget_gib")
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("runs", type=Path, nargs="+")
    args = parser.parse_args()
    reference = exported(args.baseline)
    report = [verify(d, reference) for d in args.runs]
    print(json.dumps(report, indent=2))
