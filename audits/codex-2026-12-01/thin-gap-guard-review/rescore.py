"""Rescore the all-frame native singles from Claude's archived NumPy arrays.

Usage: python rescore.py PATH_TO_guard-review/results
"""
import argparse
from collections import Counter
from pathlib import Path

import numpy as np


def summarize(fixtures, reference, runs, group):
    counts = Counter()
    worst = np.zeros(2)
    moments = 0
    loose_pass_moment_misses = 0
    for index in group:
        status = int(runs["status"][index])
        if status != 1:
            counts[{0: "unrun", 2: "refused", 3: "memory", 4: "timeout", 5: "error"}[status]] += 1
            continue
        spread = reference["spread"][index]
        if not np.all(np.isfinite(spread) & (spread <= 1e-11)):
            counts["no_reference"] += 1
            continue

        size = int(fixtures["degree"][index]) + 1
        ref = reference["ref"][index, :, :size, :size]
        error = np.abs(runs["res"][index, :, :size, :size] - ref)
        norms = np.linalg.norm(ref.reshape(2, -1), axis=1)
        errors = np.linalg.norm(error.reshape(2, -1), axis=1)
        lengths = [
            np.linalg.norm(fixtures[p + "1"][index] - fixtures[p + "0"][index])
            for p in ("o", "s")
        ]
        floor = np.finfo(float).eps * max(1., lengths[0] * lengths[1])
        s_pass, k_pass = errors <= 1e-8 * norms
        k_on_s_scale = errors[1] <= 1e-8 * norms[0] / max(lengths)
        planned_pass = s_pass and (k_pass or (norms[1] < floor and k_on_s_scale))
        reported_pass = s_pass and (k_pass or k_on_s_scale)
        counts["planned_pass" if planned_pass else "planned_fail"] += 1
        if reported_pass:
            counts["reported_pass"] += 1
            max_per_channel = np.zeros(2)
            for channel in range(2):
                mag = np.abs(ref[channel])
                include = mag > 1e-6 * norms[channel]
                if include.any():
                    max_per_channel[channel] = np.max(error[channel][include] / mag[include])
                    moments += int(include.sum())
            worst = np.maximum(worst, max_per_channel)
            loose_pass_moment_misses += int(np.any(max_per_channel > 1e-8))
    return dict(counts), moments, worst, loose_pass_moment_misses


def arrays(path):
    with np.load(path, allow_pickle=False) as archive:
        return {name: archive[name] for name in archive.files}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    directory = parser.parse_args().results
    fixtures = arrays(directory / "fixtures.npz")
    reference = arrays(directory / "ref.npz")
    runs = arrays(directory / "allpair_native_single.npz")
    for name, mask in [
        ("short group", (fixtures["kL"] < 10) & (fixtures["family"] != "refuse")),
        ("long group", fixtures["kL"] > 10),
        ("refusal controls", fixtures["family"] == "refuse"),
    ]:
        counts, moments, worst, misses = summarize(fixtures, reference, runs, np.flatnonzero(mask))
        print(name, counts)
        print("Included moments on reported passes", moments, "worst S/K", worst,
              "pairs with a moment over 1e-8", misses)
