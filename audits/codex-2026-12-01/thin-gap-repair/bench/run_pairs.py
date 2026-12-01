"""Measure the uninstrumented solve in fresh alternating processes and score fields.

python run_pairs.py --baseline /path/base --candidate /path/candidate --output results
"""
import argparse
import json
import os
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

import psutil


def run_case(root, out, instrument=False):
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    cmd = [sys.executable, str(Path(__file__).with_name("bench.py")),
           "--root", str(root), "--out", str(out)]
    if instrument:
        cmd.append("--instrument")
    start = time.perf_counter()
    with out.with_suffix(".log").open("w") as log:
        child = subprocess.Popen(cmd, env=env, stdout=log, stderr=log)
        monitored = psutil.Process(child.pid)
        peak = 0
        while child.poll() is None:
            try:
                rss = monitored.memory_info().rss
                for proc in monitored.children(recursive=True):
                    try:
                        rss += proc.memory_info().rss
                    except psutil.NoSuchProcess:
                        continue
                peak = max(peak, rss)
            except psutil.NoSuchProcess:
                pass
            time.sleep(.01)
        status = child.wait()
    elapsed = time.perf_counter() - start
    tree = dict(exit_code=status, wall_seconds=elapsed, process_tree_peak_rss_bytes=peak,
                sample_interval_seconds=.01, platform=platform.platform(),
                python=sys.version.split()[0], psutil=psutil.__version__)
    out.with_suffix(".tree.json").write_text(json.dumps(tree, indent=2) + "\n")
    print(out.name, status, round(elapsed, 3), round(peak / 2**20, 1), flush=True)
    if status:
        raise RuntimeError(f"Solve failed. See {out.with_suffix('.log')}")


def summary(directory):
    import numpy as np
    records, fields = {}, {}
    baseline_fields = {}
    for tag in ("base", "candidate"):
        runs = sorted(directory.glob(tag + "_[0-9]*.tree.json"))
        records[tag] = []
        for path in runs:
            stem = path.name.split(".")[0]
            record = json.loads(path.read_text())
            solve = json.loads((directory / (stem + ".json")).read_text())
            with np.load(directory / (stem + ".npz")) as archive:
                for key in ("angles", "TE", "TM"):
                    if key not in baseline_fields:
                        baseline_fields[key] = archive[key].copy()
                if not np.array_equal(archive["angles"], baseline_fields["angles"]):
                    raise ValueError("Angle grids differ")
                errors = {key: float(np.max(np.abs(archive[key] - baseline_fields[key]))
                                     / np.max(np.abs(baseline_fields[key]))) for key in ("TE", "TM")}
                fields[stem] = errors
            records[tag].append(dict(stem=stem, wall_s=record["wall_seconds"],
                                     peak_mib=record["process_tree_peak_rss_bytes"] / 2**20,
                                     residual=solve["residual"]))
    medians = {}
    for tag, rows in records.items():
        medians[tag] = {metric: [min(v), statistics.median(v), max(v)] for metric in ("wall_s", "peak_mib")
                        for v in [[row[metric] for row in rows]]}
    report = dict(records=records, range_median_max=medians, relative_field_error=fields,
                  max_relative_error={k: max(v[k] for v in fields.values()) for k in ("TE", "TM")})
    (directory / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: report[k] for k in ("range_median_max", "max_relative_error")}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("results"))
    parser.add_argument("--pairs", type=int, default=4)
    parser.add_argument("--counts", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    methods = [("base", args.baseline), ("candidate", args.candidate)]
    if args.counts:
        for tag, root in methods:
            run_case(root, args.output / (tag + "_count"), instrument=True)
    for repeat in range(args.pairs):
        for tag, root in (methods if repeat % 2 == 0 else reversed(methods)):
            run_case(root, args.output / f"{tag}_{repeat}")
    summary(args.output)
