"""Recompute sweep fields, publication source, timings and RSS from a study's results directory."""
import argparse
import json
from pathlib import Path

import numpy as np


SERIAL_COMPRESSED = {"ring": "ring_serial", "spiral": "spiral_serial", "control": "control_main"}


def field_rows(archive, channel, count):
    values = archive[channel]
    if values.shape != (count * 180,) or not np.iscomplexobj(values) or not np.isfinite(values).all():
        raise ValueError(f"{channel} must contain 180 finite complex amplitudes per frequency")
    return values.reshape(count, 180)


def score(results, path, job):
    group = path.stem.split("_", 1)[0]
    argv = job["argv"]
    frequencies = [float(f) for f in argv[argv.index("--freqs") + 1].split(",")]
    count = len(frequencies)
    saved = job["completed"]
    if (sorted(f for f, _, _ in saved) != sorted(frequencies)
            or job["recovery_state"] != "completed" or len(job["recovery_completed_files"]) != count
            or job["outcome"] != "returned" or not job["quality_gate"]["passed"]):
        raise ValueError(f"{path.name}: expected a completed, quality-gated field at every frequency")

    dense_errors, same_serial, same_control = {}, {}, {}
    with (np.load(path.with_suffix(".npz"), allow_pickle=False) as current,
          np.load(results / f"{group}_dense.npz", allow_pickle=False) as dense,
          np.load(results / f"{SERIAL_COMPRESSED[group]}.npz", allow_pickle=False) as serial):
        for channel in ("TE", "TM"):
            rows = field_rows(current, channel, count)
            reference = field_rows(dense, channel, count)
            peaks = np.max(abs(reference), axis=1)
            if np.any(peaks == 0):
                raise ValueError(f"{path.name}: zero reference peak in {channel}")
            dense_errors[channel] = (np.max(abs(rows - reference), axis=1) / peaks).tolist()
            same_serial[channel] = np.array_equal(rows, field_rows(serial, channel, count))
            if group == "control":
                with np.load(results / "control_main_w2.npz", allow_pickle=False) as pool:
                    same_control[channel] = np.array_equal(rows, field_rows(pool, channel, count))

    # In this recovery-mode harness only the worker saves remotely and sends
    # None to the parent's completion callback. A parent solve passes its field.
    return dict(frequencies=frequencies,
                published={f: "worker" if no_field else "parent" for f, _, no_field in saved},
                first_result_seconds=min(t for _, t, _ in saved),
                wall_seconds=job["wall_seconds"], peak_tree_gib=job["peak_tree_rss_mib"] / 1024,
                max_relative_errors_per_frequency=dense_errors, equal_serial_compressed=same_serial,
                equal_unpatched_control_pool=same_control,
                certified=bool(job["quality_gate"]["mesh_convergence_certified"]),
                mode=job["frequency_execution"]["mode"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path, help="Directory of sweep JSON and matching NPZ fields.")
    results = parser.parse_args().results
    records = {}
    for path in sorted(results.glob("*.json")):
        job = json.loads(path.read_text())
        argv = job.get("argv", [])
        if "--freqs" in argv and "--replay" not in argv:
            records[path.stem] = score(results, path, job)
    if not records:
        parser.error(f"no sweep records found under {results}")
    print(json.dumps(records, indent=2))


if __name__ == "__main__":
    main()
