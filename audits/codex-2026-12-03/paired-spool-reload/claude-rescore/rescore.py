"""Read Claude's archived NPZ and JSON files. Writes the independent score to stdout."""

import argparse
import json
from pathlib import Path

import numpy as np


FREQUENCIES = (9.0, 9.5, 10.0)
CHANNELS = ("TE", "TM")
HEADER = "Frequencies deferred to the parent after worker memory errors"


def fields(root, name, frequency_count):
    with np.load(root / (name + ".npz"), allow_pickle=False) as file:
        assert set(file.files) == set(CHANNELS)
        out = {channel: file[channel] for channel in CHANNELS}
    for array in out.values():
        assert array.shape == (180 * frequency_count,) and array.dtype == np.complex128
        assert np.isfinite(array).all()
    return out


def errors(candidate, reference):
    # One denominator per frequency and per polarization, preserving phase.
    score = {}
    for channel in CHANNELS:
        truth = reference[channel].reshape(-1, 180)
        diff = np.abs(candidate[channel].reshape(-1, 180) - truth)
        peaks = np.max(np.abs(truth), axis=1)
        assert (peaks > 0).all()
        score[channel] = {
            "peak_relative_by_frequency": (np.max(diff, axis=1) / peaks).tolist(),
            "peak_relative_pooled": float(np.max(diff) / np.max(peaks)),
            "bit_identical": candidate[channel].tobytes() == reference[channel].tobytes(),
        }
    return score


def reload_runs(root):
    scores = {}
    for path in sorted(root.glob("d*.json")):
        key = path.stem
        case = key.split("_")[0]
        raw = json.loads(path.read_text())
        events = [e for e in raw["trace"] if e["event"] == "reload"]
        assert len(events) <= 1
        entry = {
            "outcome": raw["outcome"],
            "budget_gib": raw["options"]["ram_budget_gib"],
            "far_method": raw["options"]["compressed_far_method"],
            "wall_s": raw["wall_seconds"],
            "sampled_process_peak_gib": raw["peak_rss_gib"],
            "reload": None if not events else {
                k: events[0].get(k) for k in (
                    "outcome", "spool_bytes", "rss_before", "rss_after_gc",
                    "heap_free", "heap_in_use", "live_tile_operators", "trim_seconds",
                    "rss_after_trim",
                )
            },
        }
        if raw["outcome"] == "published":
            assert raw["quality_gate"]["passed"]
            entry["mesh_convergence_certified"] = raw["quality_gate"]["mesh_convergence_certified"]
            data = fields(root, key, 1)
            for suffix, ref in (("funded", case + "_c_b9"), ("dense", case + "_dense")):
                entry["vs_" + suffix] = errors(data, fields(root, ref, 1))
        else:
            assert raw["outcome"] == "raised" and not path.with_suffix(".npz").exists()
            entry["failure"] = raw["message"]
        scores[key] = entry
    assert len(scores) == 18
    return scores


def pr29_runs(root):
    scores = {}
    groups = (("chk_clean", []), ("chk_refuse95", [9.5]),
              ("chk_refuse_two", [9.0, 10.0]), ("chk_old_folder", []))
    for key, expected in groups:
        raw = json.loads((root / (key + ".json")).read_text())
        entry = {"expected_memory_deferrals_ghz": expected, "report_counts": {}}
        places = ["reopened", "grim", "reopened_after_export"]
        if key != "chk_old_folder":
            places.append("live")
            published = raw["published"]
            assert sorted(e[0] for e in published) == list(FREQUENCIES)
            assert sorted(e[0] for e in published if e[2] == "parent") == expected
            assert raw["computed_frequencies"] == len(FREQUENCIES)
            entry["publication_log"] = published
            entry["live_vs_clean"] = errors(fields(root, key + ".live", 3), fields(root, "chk_clean.live", 3))
            entry["reopened_vs_live"] = errors(fields(root, key + ".reopened", 3), fields(root, key + ".live", 3))
        reference = "old_main" if key == "chk_old_folder" else "chk_clean.live"
        entry["reopened_vs_reference"] = errors(fields(root, key + ".reopened", 3), fields(root, reference, 3))
        for place in places:
            text = (root / (key + "." + place + ".report.txt")).read_text()
            snap = raw[place]
            details = snap["memory_deferrals"] or []
            assert (snap["units_deferred_for_memory"] or 0) == len(expected)
            assert [e["frequency_ghz"] for e in details] == expected
            assert text.count(HEADER) == int(bool(expected))
            for record in details:
                assert record["error"] == "MemoryError" and text.count(record["message"]) == 1
            entry["report_counts"][place] = [text.count(HEADER), len(details)]
        assert raw["manifest_state"] == "completed" and raw["manifest_state_after_export"] == "exported"
        assert raw["grim_raw_message_occurrences"] == {d["message"]: 1 for d in (raw["grim"]["memory_deferrals"] or [])}
        scores[key] = entry
    for key in ("clean", "old_main", "refuse95", "refuse_two"):
        raw = json.loads((root / (key + ".json")).read_text())
        assert raw["outcome"] == "returned" and raw["quality_gate"]["passed"]
        scores[key] = {
            "preliminary_vs_clean": errors(fields(root, key, 3), fields(root, "clean", 3)),
            "publication_log": raw["completed"],
        }
    return scores


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    root = parser.parse_args().results
    print(json.dumps({"pr29": pr29_runs(root), "reload": reload_runs(root)}, indent=2, allow_nan=False, sort_keys=True))
