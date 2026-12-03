"""Cross-score the four fresh unmodified-worker traces and any published fields."""
import io
import json
from pathlib import Path
import subprocess

import numpy as np

HERE = Path(__file__).resolve().parent
ARCHIVE = "b179bce88e5c62dcc87416a71153e74e3cdb9ccb:audits/claude-2026-12-03/issue27-retained-tile/results/"


def archived(name):
    return subprocess.check_output(["git", "show", ARCHIVE + name], cwd=HERE)


def read_trace(record):
    steps = record["trace"]
    return {
        "outcome": record["outcome"],
        "message": record.get("message"),
        "cpu_grants": [r["cpus"] for r in record["worker_plans"]],
        "pool_funded": record["pool_funded"],
        "scheduler_funds_after_worker_overheads_gib": record["available_gib"],
        "uncapped_policy_ram_reading_gib": record["solve_limit_gib"],
        "booking_bytes": round(record["grant_gib"] * 2**30),
        "peak_tree_rss_gib": record["peak_tree_rss_gib"],
        "worker_s": record.get("worker_seconds"),
        "whole_s": record["wall_seconds"],
        "all_vv_solved_s": record.get("VV_all_solved"),
        "all_hh_solved_s": record.get("HH_all_solved"),
        "gate": record.get("quality_gate", {}).get("passed"),
        "operator_caps_bytes": [r["bytes"] for r in steps if r["event"] == "storage_budget"],
        "stored_bytes": [r["bytes"] for r in steps if r["event"] == "operator_finalized"],
        "refused_tiles": [r for r in steps if r["event"] == "store_refused"],
        "hh_probe": next((r for r in steps if r["event"] == "admission_probe" and r["pol"] == "TM"), None),
    }


def score_fields(name, fieldfile, frequency):
    records = {}
    with np.load(fieldfile) as fresh:
        references = ["ring_serial", "ring_dense"]
        if name == "ring_w306_trim":
            references.append(name)
        for ref in references:
            single = ref == name
            metadata = json.loads(archived(ref + ".json"))
            if not single:
                # The reference survey writes frequency-major, ascending-angle arrays.
                frequencies = [event[0] for event in metadata["completed"]]
                assert frequencies == [3.0, 3.06]
                k = frequencies.index(frequency)
                portion = slice(180*k, 180*(k+1))
            else:
                portion = slice(None)
            with np.load(io.BytesIO(archived(ref + ".npz"))) as other:
                assert set(fresh.files) == set(other.files) == {"TE", "TM"}
                errors = {}
                for key in ("TE", "TM"):
                    field, ref_field = fresh[key], other[key][portion]
                    assert field.shape == ref_field.shape == (180,)
                    assert np.isfinite(field).all() and np.isfinite(ref_field).all()
                    errors[key] = float(np.max(abs(field-ref_field)) / np.max(abs(ref_field)))
                records[ref] = errors
    return records


def main():
    result = {}
    for name, freq in [("ring_w30", 3.0), ("ring_w306", 3.06), ("ring_w30_probe", 3.0), ("ring_w306_trim", 3.06)]:
        path = HERE / "results" / name / name
        current = json.loads(path.with_suffix(".json").read_text())
        previous = json.loads(archived(name + ".json"))
        assert not current["measure_mode"], "the diagnostic bypasses its storage cap"
        cur, old = read_trace(current), read_trace(previous)
        result[name] = {"rerun": cur, "archive": old}
        if current["outcome"] == "published":
            result[name]["field_errors"] = score_fields(name, path.with_suffix(".npz"), freq)
        else:
            assert not path.with_suffix(".npz").exists()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
