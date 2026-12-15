"""Locate equivalent progress markers in fresh 8 GHz comparisons, without inferring a historical stack."""

import csv
import json
import sys
from collections import Counter
from itertools import groupby
from pathlib import Path

from common import OUT, load
from fields import MiB, table
from telemetry import inside, samples


def target(path):
    with path.open(encoding="utf-8") as f:
        groups = [list(g) for _, g in groupby(csv.DictReader(f), lambda r: r["cpu_s"])]
    group = max(groups, key=lambda g: float(g[-1]["offset_s"]) - float(g[0]["offset_s"]))
    assert len(group) == 92
    return float(group[0]["offset_s"]), float(group[0]["cpu_since_first_sample_s"])


def align(manifest, dest, history):
    wall, cpu = target(history)
    design = load(manifest)
    controls = {
        p["control"]
        for p in design["pairs"]
        if p["group"] in ("sweep", "band", "repeat", "repband")
    }
    results = []
    counts = Counter()
    for name, mode, case, profile in design["jobs"]:
        if name not in controls:
            continue
        assert mode == "stock" and profile == "timing"
        directory = OUT / name
        job = load(directory / "done.json")
        period = next(p for p in job["frequencies"] if p["ghz"] == 8)
        data = inside(samples(directory), period["start"], period["end"])
        with (directory / "stages.jsonl").open(encoding="utf-8") as f:
            frames = [
                r
                for r in map(json.loads, f)
                if r["position"] == 8 and period["start"] <= r["t"] <= period["end"]
            ]
        for method, field, t0, desired in [
            ("wall", "t", period["start"], wall),
            ("cpu", "cpu", data[0]["cpu_seconds"], cpu),
        ]:
            nearest = min(frames, key=lambda r: abs(r[field] - t0 - desired))
            mem = min(data, key=lambda r: abs(r["perf_counter"] - nearest["t"]))
            tops = Counter()
            routines = set()
            callers = set()
            blocked = False
            for t in nearest["stacks"]:
                if not t["frames"] or t["frames"][0][0] == "watch.py":
                    continue
                file, call, line = t["frames"][0]
                tops[f"{file}:{call}:{line}"] += 1
                for module, func, at in t["frames"]:
                    if module == "hmatrix.py" and func == "_assemble":
                        callers.add(at)
                    if (module, func, at) == ("hmatrix.py", "_run", 766):
                        blocked = True
                    if module in ("hmatrix.py", "operators.py", "regional_coefficients.py"):
                        routines.add(func)
            results.append(
                dict(
                    run=name,
                    match=method,
                    target_s=desired,
                    distance_s=abs(nearest[field] - t0 - desired),
                    at_s=nearest["t"] - period["start"],
                    cpu_since_first_sample_s=nearest["cpu"] - data[0]["cpu_seconds"],
                    stages=sorted(set(nearest["stages"])),
                    working_MiB=mem["wset_bytes"] / MiB,
                    private_MiB=mem["private_bytes"] / MiB,
                    available_MiB=mem["available_bytes"] / MiB,
                    top_frames=dict(tops),
                    assembly_calls=sorted(routines),
                    assembly_sites=sorted(callers),
                    waiting_on_future=blocked,
                    idle_workers=tops["thread.py:_worker:90"],
                )
            )
            counts[method, "hmatrix_assembly" in nearest["stages"]] += 1
    assert len(results) == len(controls) * 2
    table(dest / "alignment.csv", results)
    print("H-matrix assembly at matched markers", dict(counts))


if __name__ == "__main__":
    align(*map(Path, sys.argv[1:]))
