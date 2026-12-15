"""Time-align the prestarted observer with Python stacks and independent counters."""

import bisect
import json
import statistics
from collections import Counter

from common import load
from telemetry import delta, low_activity


def join(folder, trace, windows):
    base = load(folder / "done.json")["start_timer"]
    states = []
    with (folder / "native-states.txt").open(encoding="utf-8-sig") as stream:
        for line in stream:
            if not line.strip():
                continue
            begin, end, freq, *entries = line.split()
            a, z = int(begin) / int(freq), int(end) / int(freq)
            threads = {}
            for s in entries:
                ident, act, why = s.split(",")
                threads[int(ident)] = act + ("/" + why if why != "-" else "")
            if threads:
                states.append((a, z, threads))
    assert states and base < states[0][0] and all(a <= z for a, z, _ in states)
    stamps = [(a + z) / 2 for a, z, _ in states]
    gaps = [b - a for a, b in zip(stamps, stamps[1:])]
    assert gaps and min(gaps) > 0
    candidates = [
        (q["kind"], q["process_offset_s"] + base, q["process_offset_s"] + base + q["elapsed_s"])
        for q in windows
    ]
    quiet = low_activity(trace)
    if 0.30 <= delta(quiet) < 0.65:
        candidates.append(("short", quiet[0]["perf_counter"], quiet[-1]["perf_counter"]))
    found = []
    ids = {}
    if candidates:
        with (folder / "stages.jsonl").open(encoding="utf8") as stream:
            frames = [json.loads(line) for line in stream]
        times = [p["t"] for p in frames]
        # Identify the long-lived worker entry frame for the entire process.
        # A scheduler observation does not require a nearby Python stack.
        main = {
            stack["tid"]
            for sample in frames
            for stack in sample["stacks"]
            if any(entry[:2] == ["worker.py", "<module>"] for entry in stack["frames"])
        }
        assert len(main) <= 1
        main_tid = next(iter(main), None)
        for kind, left, right in candidates:
            data = []
            for a, z, threads in states:
                if not (left <= a <= z <= right):
                    continue
                stamp = (a + z) / 2
                i = bisect.bisect_left(times, stamp)
                nearest = min(frames[max(i - 1, 0) : i + 1], key=lambda p: abs(p["t"] - stamp))
                lag = nearest["t"] - stamp
                python = []
                if abs(lag) <= 0.35:
                    for r in nearest["stacks"]:
                        tid = r["tid"]
                        if not r["frames"] or r["frames"][0][0] == "watch.py" or tid not in threads:
                            continue
                        python.append(
                            dict(
                                thread=ids.setdefault(tid, len(ids) + 1),
                                state=threads[tid],
                                main=tid == main_tid,
                                frames=[
                                    f"{file}:{name}:{line}" for file, name, line in r["frames"][:5]
                                ],
                            )
                        )
                data.append(
                    dict(
                        begin_s=a - left,
                        end_s=z - left,
                        states=dict(Counter(threads.values())),
                        main_state=threads.get(main_tid),
                        nearest_frame_s=lag,
                        stages=nearest["stages"] if abs(lag) <= 0.35 else None,
                        python=python,
                    )
                )
            found.append(
                dict(
                    run=folder.name,
                    kind=kind,
                    offset_s=left - base,
                    duration_s=right - left,
                    records=data,
                )
            )
    return dict(
        run=folder.name,
        samples=len(states),
        first_s=stamps[0] - base,
        last_s=stamps[-1] - base,
        median_gap_s=statistics.median(gaps),
        max_gap_s=max(gaps),
        max_query_s=max(z - a for a, z, _ in states),
        intervals=len(found),
        covered=sum(bool(q["records"]) for q in found),
    ), found
