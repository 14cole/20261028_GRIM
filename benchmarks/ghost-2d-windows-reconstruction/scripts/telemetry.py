"""Respond to pauses using independent OS counters and matching Python observations."""

import csv
import json
from collections import Counter
from itertools import groupby

from common import load
from fields import MiB


def samples(out):
    with (out / "samples.csv").open() as f:
        return [{k: float(v) for k, v in r.items()} for r in csv.DictReader(f)]


def inside(samples, t0, t1):
    return [r for r in samples if t0 <= r["perf_counter"] <= t1]


def delta(block, key="perf_counter"):
    return block[-1][key] - block[0][key]


def low_activity(block):
    # Largest contiguous interval with <=2 scheduler CPU ticks in total.
    i = 0
    a = b = 0
    for j, r in enumerate(block):
        while r["cpu_seconds"] - block[i]["cpu_seconds"] > 0.03125:
            i += 1
        if (
            r["perf_counter"] - block[i]["perf_counter"]
            > block[b]["perf_counter"] - block[a]["perf_counter"]
        ):
            a, b = i, j
    return block[a : b + 1]


def period(job, case, phase, block):
    assert len(block) > 1
    quiet = max((list(g) for _, g in groupby(block, key=lambda r: r["cpu_seconds"])), key=delta)
    longest = low_activity(block)
    cpu = delta(block, "cpu_seconds")
    return dict(
        run=job,
        case=case,
        samples=len(block),
        elapsed=delta(block),
        cpu_s=cpu,
        mean_cores=cpu / delta(block),
        no_cpu_s=delta(quiet),
        unchanged=len(quiet),
        offset_s=quiet[0]["perf_counter"] - phase["start"],
        host_during_s=delta(quiet, "host_busy_seconds"),
        low_cpu_s=delta(longest),
        low_cpu_used_s=delta(longest, "cpu_seconds"),
        max_gap_s=max(b["perf_counter"] - a["perf_counter"] for a, b in zip(block, block[1:])),
        min_free_MiB=min(r["available_bytes"] for r in block) / MiB,
        private_MiB=max(r["private_bytes"] for r in block) / MiB,
        total_faults=int(delta(block, "faults")),
        read_bytes=int(delta(block, "read_bytes")),
        write_bytes=int(delta(block, "write_bytes")),
        switches=int(delta(block, "ctx_switches")),
        threads_max=int(max(r["threads"] for r in block)),
    )


def incidents(out, block):
    """Intervals triggering the out-of-process sampler. Paths and thread IDs are stripped."""
    files = sorted(out.glob("wait-*.json"))
    if not files:
        return []
    with (out / "stages.jsonl").open(encoding="utf-8") as fp:
        stages = [json.loads(line) for line in fp]
    results = []
    for file in files:
        state = load(file)
        request = state["request"]
        when = state["tick"] / state["freq"] if "tick" in state else request
        relevant = inside(block, request - 0.8, when + 0.25)
        if len(relevant) < 2:
            continue
        item = min(stages, key=lambda s: abs(when - s["t"]))
        t0 = load(out / "done.json")["start_timer"]
        details = dict(
            run=out.name,
            request_s=request - t0,
            sampled_s=when - t0,
            returncode=state["returncode"],
            position=item["position"],
            stages=item["stages"],
            nearest_stack_delta_s=item["t"] - when,
            span=delta(relevant),
            cpu_s=delta(relevant, "cpu_seconds"),
            host_s=delta(relevant, "host_busy_seconds"),
            rss_delta=delta(relevant, "wset_bytes"),
            private_delta=delta(relevant, "private_bytes"),
            faults=delta(relevant, "faults"),
            read_bytes=delta(relevant, "read_bytes"),
            write_bytes=delta(relevant, "write_bytes"),
            switches=delta(relevant, "ctx_switches"),
        )
        sched = {r["tid"]: r for r in state.get("threads", [])}
        details["states"] = dict(Counter(r["state"] + "/" + r["wait"] for r in sched.values()))
        details["stacks"] = []
        for s in item.get("stacks", []):
            if not s["frames"] or s["frames"][0][0] == "watch.py":
                continue
            thread = sched.get(s["tid"], {})
            details["stacks"].append(
                dict(
                    state=thread.get("state"),
                    wait=thread.get("wait"),
                    frames=[f"{f}:{name}:{line}" for f, name, line in s["frames"][:14]],
                )
            )
        results.append(details)
    return results


def plateaux(out, block, snapshots):
    """Inspect all long runs of equal CPU readings, separately from snapshot latency."""
    if not block:
        return []
    spans = [
        (g[0], g[-1], "flat")
        for _, sub in groupby(block, key=lambda r: r["cpu_seconds"])
        if delta(g := list(sub)) >= 0.65
    ]
    longest = low_activity(block)
    if delta(longest) >= 0.65 and not any(
        left is longest[0] and right is longest[-1] for left, right, _ in spans
    ):
        spans.append((longest[0], longest[-1], "low"))
    if not spans:
        return []
    job = load(out / "done.json")
    t0 = job["start_timer"]
    with (out / "stages.jsonl").open(encoding="utf8") as fp:
        stages = [json.loads(s) for s in fp]
    results = []
    for left, right, kind in spans:
        a, b = left["perf_counter"], right["perf_counter"]
        data = inside(block, a, b)
        inside_frames = [s for s in stages if a <= s["t"] <= b]
        before = [s for s in stages if s["t"] < a]
        after = [s for s in stages if s["t"] > b]

        def frames(s):
            stacks = [
                [f"{f}:{name}:{line}" for f, name, line in st["frames"][:10]]
                for st in s.get("stacks", [])
                if st["frames"] and st["frames"][0][0] != "watch.py"
            ]
            return dict(
                relative_s=s["t"] - a, stage=s["stages"], position=s["position"], stacks=stacks
            )

        windows = [
            dict(
                request_s=x["request_s"] + t0 - a,
                record_s=x["sampled_s"] + t0 - a,
                captured_inside=a <= x["sampled_s"] + t0 <= b and x["returncode"] == 0,
            )
            for x in snapshots
            if a - 0.05 <= t0 + x["request_s"] <= b + 0.15
        ]
        results.append(
            dict(
                run=out.name,
                kind=kind,
                profile=job["profile"],
                process_offset_s=a - t0,
                elapsed_s=b - a,
                samples=len(data),
                delta={
                    k: delta(data, k)
                    for k in (
                        "cpu_seconds",
                        "host_busy_seconds",
                        "private_bytes",
                        "wset_bytes",
                        "read_bytes",
                        "write_bytes",
                        "faults",
                        "ctx_switches",
                    )
                },
                rss_bytes=left["wset_bytes"],
                private_bytes=left["private_bytes"],
                max_gap_s=max(
                    y["perf_counter"] - x["perf_counter"] for x, y in zip(data, data[1:])
                ),
                before=frames(before[-1]) if before else None,
                after=frames(after[0]) if after else None,
                within=[frames(s) for s in inside_frames],
                snapshots=windows,
            )
        )
    return results


def pause_counters(name, start, trace, windows):
    """Per-window samples. Preserve I/O, scheduling and residency, omit absolute timer values."""
    for i, window in enumerate(windows):
        a = start + window["process_offset_s"]
        b = a + window["elapsed_s"]
        data = inside(trace, a - 1e-7, b + 1e-7)
        assert len(data) == window["samples"]
        first = data[0]
        for j, sample in enumerate(data):
            yield dict(
                run=name,
                window=i,
                kind=window["kind"],
                sample=j,
                offset_s=window["process_offset_s"],
                relative_s=sample["perf_counter"] - a,
                cpu_seconds=sample["cpu_seconds"],
                host_busy_seconds=sample["host_busy_seconds"] - first["host_busy_seconds"],
                **{
                    k: int(sample[k])
                    for k in (
                        "wset_bytes",
                        "peak_wset_bytes",
                        "private_bytes",
                        "read_bytes",
                        "write_bytes",
                        "reads",
                        "writes",
                        "faults",
                        "threads",
                        "ctx_switches",
                        "available_bytes",
                    )
                },
            )
