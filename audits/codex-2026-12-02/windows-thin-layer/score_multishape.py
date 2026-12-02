"""Rescore the four measured pairs from a gh run view --log export."""
import argparse
import json
from pathlib import Path
import re


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("log", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    runs = {}
    for line in args.log.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        source = re.match(r"numerical \(([^)]+)\).*?Z (HOST|MEASUREMENT|SOLVER|FIELD_ERRORS) (.+)$", line)
        if not source:
            continue
        case, kind, raw = source.groups()
        record = runs.setdefault(case, {"methods": {}})
        if kind == "HOST":
            record["host"] = json.loads(raw)
        elif kind == "MEASUREMENT":
            result = json.loads(raw)
            record["methods"].setdefault(result["label"], {})["process"] = result
        else:
            label, payload = raw.split(" ", 1)
            if kind == "SOLVER":
                record["methods"].setdefault(label, {})["solver"] = json.loads(payload)
            else:
                record["errors"] = json.loads(payload)
    expected = {f"{os}, {shape}" for os in ("windows-2025", "ubuntu-24.04") for shape in ("ring", "separated")}
    assert set(runs) == expected
    for name, data in sorted(runs.items()):
        assert set(data["methods"]) == {"dense", "automatic"}
        dense, automatic = (data["methods"][m] for m in ("dense", "automatic"))
        errors = data["errors"]
        assert set(errors) == {"TE", "TM"} and 0 <= max(errors.values()) <= 1e-8
        assert automatic["solver"]["backend"] == "cpu_compressed"
        assert dense["solver"]["backend"] == "cpu"
        for method in (dense, automatic):
            record, process = method["solver"], method["process"]
            assert record["fixed_mesh_gate_passed"] and not process["timed_out"]
            assert record["observed_residual_spool_bytes"] == []
            choice = record["automatic"]
            assert set(choice["ranking"]["admitted"]) == {"dense", "compressed"}
            assert choice["selected"] == "compressed"
            assert choice["candidates"]["dense"]["peak_gb"] <= (1-choice["ranking"]["margin_fraction"])*choice["ranking"]["budget_gib"]
            rows = record["selection_mesh_rows"]
            assert {row["polarization"] for row in rows} == {"TE", "TM"}
            for row in rows:
                assert row["formulation"] == "thin_dielectric_layer" and row["dofs"] == 2*row["nodes"] and row["dofs"] > 10000
                assert row["dense_residual"] == "memory" and row["dense_scratch"] == 0 and not row["hmatrix"]
        d, c = dense["process"]["fresh_wall_s"], automatic["process"]["fresh_wall_s"]
        data["time_saved_by_dense_fraction"] = 1-d/c
        data["clears_20_percent"] = d <= .8*c
        print(f"{name}: Dense {d:.2f} s, tile {c:.2f} s, Dense saving {1-d/c:.1%}, errors {errors}")
    report = {
        "product": "043e9c8ad97cc63ad45bbcf2dc9612b05ff69bd0",
        "workflow": "https://github.com/14cole/20261028_GRIM/actions/runs/46974858925",
        "cases": runs,
        "all_four_clear_predeclared_time_and_field_criteria": all(r["clears_20_percent"] for r in runs.values()),
    }
    args.output.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
