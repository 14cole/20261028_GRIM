"""Relate sanitized Windows log events to completed native solver processes.

A process has UTC stamps outside a monotonic stopwatch interval. These are
alignment estimates. They cannot establish a causal link to a particular wait.
"""

import json
import sys
from datetime import datetime, timedelta
from itertools import groupby
from pathlib import Path

from aggregate import read
from blocking import detail
from common import OUT, load, write
from telemetry import delta, inside, low_activity, samples


def match(events, results):
    output = []
    jobs = [
        (datetime.fromisoformat(r["start"]), datetime.fromisoformat(r["end"]), r)
        for r in read(results, "runs")
    ]
    for e in read(events, "phase2-events"):
        stamp = datetime.fromisoformat(e["time"])
        group = [item for item in jobs if item[0] <= stamp <= item[1]]
        assert len(group) <= 1
        if not group:
            output.append(dict(e, run=None))
            continue
        a, z, r = group[0]
        folder = OUT / r["run"]
        job = load(folder / "done.json")
        slack = (z - a).total_seconds() - job["seconds"]
        # Midpoint between the pre-launch wall stamp and end minus duration.
        utc = a + timedelta(seconds=slack / 2)
        t0 = job["start_timer"]
        target = t0 + (stamp - utc).total_seconds()
        window = inside(samples(folder), target - 2, target + 12)
        if not window:
            output.append(dict(e, run=r["run"], sample_count=0))
            continue
        with (folder / "stages.jsonl").open(encoding="utf8") as f:
            stage = [json.loads(line) for line in f]
        nearby = [s for s in stage if target - 2 <= s["t"] <= target + 12]
        moments = []
        for t in (0, 1, 3, 6, 9, 12):
            if not nearby:
                break
            s = min(nearby, key=lambda rec: abs(rec["t"] - target - t))
            if abs(s["t"] - target - t) > 0.42:
                continue
            moments.append(
                dict(
                    at_s=s["t"] - target,
                    position=s["position"],
                    stages=s["stages"],
                    stacks=[
                        [f"{u}:{v}:{w}" for u, v, w in st["frames"][:8]]
                        for st in s["stacks"]
                        if st["frames"] and st["frames"][0][0] != "watch.py"
                    ],
                )
            )
        b = low_activity(window)
        ids = {}
        lo, hi = b[0]["perf_counter"], b[-1]["perf_counter"]
        nearby_stacks = [detail(s, ids, target) for s in nearby if lo - 0.30 <= s["t"] <= hi + 0.30]
        counters = [
            dict(
                at_s=pt["perf_counter"] - target,
                **{
                    key: pt[key]
                    for key in (
                        "cpu_seconds",
                        "host_busy_seconds",
                        "private_bytes",
                        "wset_bytes",
                        "faults",
                        "read_bytes",
                        "write_bytes",
                        "ctx_switches",
                    )
                },
            )
            for pt in window
            if lo - 0.30 <= pt["perf_counter"] <= hi + 0.30
        ]
        output.append(
            dict(
                e,
                run=r["run"],
                offset_s=target - t0,
                bracket_s=slack,
                sample_count=len(window),
                from_s=window[0]["perf_counter"] - target,
                to_s=window[-1]["perf_counter"] - target,
                delta={
                    k: delta(window, k)
                    for k in (
                        "cpu_seconds",
                        "host_busy_seconds",
                        "wset_bytes",
                        "private_bytes",
                        "faults",
                        "read_bytes",
                        "write_bytes",
                        "ctx_switches",
                    )
                },
                flat_s=max(
                    delta(list(block))
                    for _, block in groupby(window, key=lambda s: s["cpu_seconds"])
                ),
                low_from_s=lo - target,
                low_to_s=hi - target,
                low_s=delta(b),
                low_stacks=nearby_stacks,
                low_counters=counters,
                low_progress_s=delta(b, "cpu_seconds"),
                max_gap_s=max(
                    x["perf_counter"] - y["perf_counter"] for x, y in zip(window[1:], window)
                ),
                moments=moments,
            )
        )
    write(results / "event-matches.json", output)
    print(
        len(output),
        "filtered events.",
        sum(item["run"] is not None for item in output),
        "coincided with a completed solver process.",
    )


if __name__ == "__main__":
    match(Path(sys.argv[1]), Path(sys.argv[2]))
