"""Rescore each archived Windows sweep against its same-host baseline."""

import io
import json
import zipfile
from hashlib import sha256
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent
DENSE_PLAN_KEYS = (
    "system_dofs", "paired_assembly", "phase_bytes", "peak_bytes",
    "residual_storage", "angle_batch_size", "angle_batch_size_before_live_reduction",
)
RUN_NAMES = ("short-abba", "full-ab", "full-ba", "final-full")


def fallback_reasons(value):
    if isinstance(value, dict):
        if value.get("method") == "tile_fallback_admission":
            yield value.get("reason", "no reason recorded")
        for child in value.values():
            yield from fallback_reasons(child)
    elif isinstance(value, list):
        for child in value:
            yield from fallback_reasons(child)


def read_run(archive, label):
    prefix = f"measured/{label}/"

    def read_text(filename):
        return archive.read(prefix + filename).decode("utf-8-sig")

    with np.load(io.BytesIO(archive.read(prefix + "result.grim")), allow_pickle=False) as saved:
        fields = saved["rcs_complex"]
        axes = [saved[key] for key in ("azimuths", "elevations", "frequencies", "polarizations")]
        metadata = json.loads(str(saved["solver_metadata_json"]))["metadata"]

    assert np.isfinite(fields).all() and fields.shape == tuple(map(len, axes))
    assert len(axes[0]) == 181 and len(axes[-1]) == 2
    events = [json.loads(line) for line in read_text("events.jsonl").splitlines()]
    summary = json.loads(read_text("summary.json"))
    frequency_details = {}
    for frequency in metadata["frequency_metadata"]:
        info = frequency["metadata"]
        assert info["mesh_convergence_certified"] and info["quality_gate"]["passed"]
        plans = info.get("experimental_cpu", {}).get("memory_estimates", [])
        mesh_steps = info.get("adaptive_mesh", {}).get("steps", [])
        frequency_details[str(frequency["frequency_ghz"])] = {
            "backend": info["linear_backend"],
            "panels": info["panel_count"],
            "order": info["polynomial_degree"],
            "actual_batches": info["dense_rhs_batch_count"],
            "fallback_reasons": sorted(set(fallback_reasons(info))),
            "adaptive_failed_backends": [
                step["failed_backends"] for step in mesh_steps if step.get("failed_backends")
            ],
            "solve_wall_s": info["runtime_profile"]["wall_seconds"],
            "observed_dense_plans": [
                {key: plan.get(key) for key in DENSE_PLAN_KEYS}
                for plan in plans if "angle_batch_size" in plan and "phase_bytes" in plan
            ],
        }
    start = min(event["monotonic"] for event in events if event["event"] == "run_start")
    published = [
        (event["frequency"], round(event["monotonic"] - start, 3))
        for event in events if event["event"] == "frequency_published"
    ]
    assert sorted(freq for freq, elapsed in published) == list(axes[2])
    detail = {
        "sha": json.loads(read_text("inputs.json"))["source_revision"],
        "wall_s": summary["elapsed_s"],
        "peak_rss_gib": summary["peak_tree_rss"] / 1024**3,
        "peak_reserved_gib": summary["execution"]["peak_reserved_gib"],
        "published": published,
        "selected_frequency_workers": summary["execution"]["workers"],
        "hmatrix_fallback_events": [ev for ev in events if ev["event"] == "hierarchical_to_tile"],
        "worker_retry_events": [ev for ev in events if ev["event"] == "worker_error"],
        "frequencies": frequency_details,
    }
    return fields, axes, detail


def compare(reference, candidate):
    fields_ref, axes_ref, details_ref = reference
    fields_new, axes_new, details_new = candidate
    assert all(np.array_equal(left, right) for left, right in zip(axes_ref, axes_new))
    error = np.max(np.abs(fields_ref - fields_new), axis=(0, 1))
    normalized = error / np.max(np.abs(fields_ref), axis=(0, 1))
    for frequency, old in details_ref["frequencies"].items():
        new = details_new["frequencies"][frequency]
        assert all(old[key] == new[key] for key in ("backend", "panels", "order"))
    assert fields_new.size in (1086, 3620) and float(normalized.max()) < 1e-8
    return {
        "bit_identical": np.array_equal(fields_ref, fields_new),
        "max_normalized_change": float(normalized.max()),
        "values": int(fields_new.size),
        "by_frequency_and_channel": normalized.tolist(),
    }


def main():
    cases = {}
    metrics = {}
    comparisons = {}
    for name in RUN_NAMES:
        path = ROOT / f"windows-{name}.zip"
        with zipfile.ZipFile(path) as archive:
            assert archive.testzip() is None
            labels = sorted({
                item.split("/")[1] for item in archive.namelist() if item.endswith("/result.grim")
            })
            assert len(labels) == {"short-abba": 4, "final-full": 1}.get(name, 2)
            runs = {label: read_run(archive, label) for label in labels}
        cases[name] = runs
        metrics[name] = {
            "archive_sha256": sha256(path.read_bytes()).hexdigest(),
            "runs": {label: record[2] for label, record in runs.items()},
        }
        if "A1" in runs:
            comparisons[name] = {label: compare(runs["A1"], run) for label, run in runs.items()}

    final = cases["final-full"]["B1"]
    assert final[2]["sha"] == (ROOT / "FINAL_SHA").read_text().strip()
    comparisons["final-full"] = {
        name: compare(cases[name]["A1"], final) for name in ("full-ab", "full-ba")
    }
    report = {"cases": metrics, "field_comparisons": comparisons}
    (ROOT / "windows-cross.json").write_text(json.dumps(report, indent=2) + "\n")
    for case, data in cases.items():
        print(case, [(name, round(record[2]["wall_s"], 2)) for name, record in data.items()])


if __name__ == "__main__":
    main()
