"""Extract all original HH failures and the second batches unlocked by repair."""

import sys
from pathlib import Path

import numpy as np
from common import OUT, load
from fields import table


def main(manifest, dest):
    dest.mkdir(parents=True, exist_ok=True)
    columns = []
    basis = []
    summary = []
    corrections = []
    steps = []
    prediction = []
    for name, mode, case, profile in load(manifest)["jobs"]:
        if profile != "diagnose" or not (OUT / name / "done.json").exists():
            continue
        root = OUT / name
        batches = load(root / "batches.json")
        for p in sorted(root.glob("diagnosis-*.json")):
            d = load(p)
            b = batches[d["batch"]]
            pol = "VV" if b["number"] % 4 < 2 else "HH"
            key = dict(run=name, mode=mode, GHz=d["position"], pol=pol, start=d["start"])
            info = {
                k: v
                for k, v in d.items()
                if k not in ("basis", "columns", "finished", "kind", "batch", "position", "start")
            }
            data = d["columns"]
            n = len(data)
            failed = [r for r in data if r["failed"]]
            assert len(d["basis"]) == d["rank"] + d["retained"] and b["count"] == n
            assert [r["local"] for r in failed] == next(
                e["bad"]
                for e in b["events"]
                if e["name"] == "checked" and e.get("caller", "solve") == "solve"
            )
            assert [r["angle"] for r in data] == b["angles"] == [r["index"] for r in data]
            worst = max(data, key=lambda r: r["checked"])
            assert all(r["failed"] == int(r["checked"] > 1e-12) for r in data)
            # Retrospective trial diagnostics, never used to accept a solution.
            for criterion in ("early_bound", "exc_dim", "basis_dim", "weighted_bound"):
                flags = {r["index"] for r in data if r[criterion] > 1e-12}
                truth = {r["index"] for r in failed}
                prediction.append(
                    dict(
                        key,
                        criterion=criterion,
                        columns=n,
                        failed=len(truth),
                        flagged=len(flags),
                        TP=len(flags & truth),
                        FP=len(flags - truth),
                        FN=len(truth - flags),
                        TN=n - len(flags | truth),
                        peak=max(r[criterion] for r in data),
                    )
                )
            metrics = (
                "checked physical bare dim sample basis_dim exc_dim round_dim live_leak zero_leak "
                "retained_dim new_dim dom_amp max_amp x_growth row_cancel x_row_cancel rhs_growth early_bound"
            ).split()
            peaks = {"max_" + k: max(r[k] for r in data) for k in metrics}
            events = b["events"]
            peak = next((e for e in events if e["name"] == "repaired"), {})
            summary.append(
                dict(
                    key,
                    columns=n,
                    failed=len(failed),
                    worst_angle=worst["angle"],
                    inactive_failures=sum(not r["row_active"] for r in failed),
                    scaled_failures=sum(r["dim"] > 1e-12 for r in data),
                    physical_failures=sum(r["physical"] > 1e-12 for r in data),
                    sampled_failures=sum(r["sample"] > 1e-12 for r in data),
                    early_flags=sum(r["early_bound"] > 1e-12 for r in data),
                    corrected=peak.get("columns", 0),
                    corrected_peak=peak.get("corrected"),
                    after_peak=peak.get("maximum"),
                    **info,
                    **peaks,
                )
            )
            # Old successful diagnostics recorded final step 1 only. Newer
            # diagnostics also preserve refusals and intermediate outcomes.
            kind = (
                "correction-pass"
                if any(e["name"] == "correction-pass" for e in events)
                else "corrected-columns"
            )
            previous = {}
            for event in events:
                if event["name"] == kind:
                    stage = event.get("step", 1)
                    for j, index in enumerate(event["indices"]):
                        orig = data[index]
                        assert orig["failed"] and (stage == 2) == (index in previous)
                        before = previous.get(index, orig["checked"])
                        values = {
                            k: event[k][j]
                            for k in ("checked", "physical", "dimensionless", "sampled")
                        }
                        assert before > 1e-12 and np.isfinite(list(values.values())).all()
                        previous[index] = values["checked"]
                        steps.append(
                            dict(
                                key,
                                index=orig["index"],
                                angle=orig["angle"],
                                step=stage,
                                before=before,
                                **values,
                                passed=int(max(values["checked"], values["sampled"]) <= 1e-12),
                                disposition="repaired" if peak else "whole retry",
                            )
                        )
                if event["name"] == "corrected-columns" and peak:
                    for j, index in enumerate(event["indices"]):
                        orig = data[index]
                        assert orig["failed"] and event["checked"][j] <= 1e-12
                        corrections.append(
                            dict(
                                key,
                                index=orig["index"],
                                angle=orig["angle"],
                                before=orig["checked"],
                                **{
                                    k: event[k][j]
                                    for k in ("checked", "physical", "dimensionless", "sampled")
                                },
                            )
                        )
            # All high-band stock HH columns and the exposed second HH batches.
            # For other batches keep every failure plus the worst pass or failure.
            complete = pol == "HH" and (
                (name == "diag-control")
                or (name == "diag-curved9-refine" and d["start"] == 256)
                or (name == "diag-refine" and d["start"] == 256 and d["position"] >= 8)
            )
            if complete or failed:
                for r in d["basis"]:
                    basis.append(dict(key, **r))
            for r in data:
                if complete or r["failed"] or r is worst:
                    assert np.isfinite(list(r.values())).all()
                    columns.append(dict(key, **r))
    table(dest / "diagnostic_batches.csv", summary)
    table(dest / "prediction.csv", prediction)
    table(dest / "columns.csv", columns)
    table(dest / "basis.csv", basis)
    table(dest / "corrections.csv", corrections)
    table(dest / "correction_steps.csv", steps)
    print(
        len(summary),
        "checked batches",
        len(columns),
        "column records",
        len(basis),
        "basis records",
        len(corrections),
        "repairs",
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
