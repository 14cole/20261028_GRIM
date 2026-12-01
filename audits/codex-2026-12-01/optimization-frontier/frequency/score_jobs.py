"""Score all sampled and predicted complex fields against direct solves."""
import argparse
import json
from pathlib import Path
from statistics import median
import numpy as np


def measure(candidate_path, reference_path):
    with np.load(candidate_path) as candidate, np.load(reference_path) as reference:
        for key in ("frequency", "angles"):
            np.testing.assert_array_equal(candidate[key], reference[key])
        delta = np.abs(candidate["fields"] - reference["fields"])
        peaks = np.max(np.abs(reference["fields"]), axis=-1)
        error = np.max(delta, axis=-1) / np.maximum(peaks, 1e-300)
        sampled = candidate["indices"]
        worst = np.argmax(error, axis=0)
        return dict(solved=len(sampled), max_error=error.max(axis=0).tolist(),
                    worst_GHz=reference["frequency"][worst].tolist(),
                    max_error_at_exact_tones=error[sampled].max(axis=0).tolist())


def summarize(root):
    results = {}
    for case in ["narrow", "slot", "wide", "table"]:
        results[case] = {}
        for method in ["candidate", "tight"]:
            results[case][method] = measure(root / f"{case}_{method}.npz", root / f"{case}_all.npz")
    runs = {}
    for method in ["all", "candidate"]:
        with_times = [json.loads(p.read_text()) for p in sorted((root / "repeats").glob(f"narrow_{method}_*.json"))]
        runs[method] = {}
        for metric in ["wall_s", "cpu_s", "peak_mib"]:
            values = [run[metric] for run in with_times]
            runs[method][metric] = dict(median=median(values), values=values)
    results["timings_narrow"] = runs
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results",type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(args.results),indent=2))
