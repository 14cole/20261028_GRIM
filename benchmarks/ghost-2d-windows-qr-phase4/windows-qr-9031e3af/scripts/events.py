"""Look for stalled process counters, controller sampling gaps and associated I/O.

These records do not establish a wait reason. They use existing passive samples only.
"""

import argparse
import csv
from collections import Counter

from config import RAW, ROOT, read
from resources import MIB
from tables import OUT, write


def intervals(a):
    t = [float(r["offset_s"]) for r in a]
    cpu = [float(r["cpu_s"]) for r in a]
    i = 0
    for j in range(1, len(a)):
        if t[j] - t[j - 1] >= 0.5:
            yield ("sample_gap", j - 1, j)
        if cpu[j] != cpu[i]:
            if t[j - 1] - t[i] >= 0.5:
                yield ("flat", i, j - 1)
            i = j
    if t[-1] - t[i] >= 0.5:
        yield ("flat", i, len(a) - 1)
    lo = 0
    best = 0.0
    pos = None
    for hi, now in enumerate(t):
        while cpu[hi] - cpu[lo] > 0.03125:
            lo += 1
        if now - t[lo] > best:
            best = now - t[lo]
            pos = (lo, hi)
    if best >= 1 and cpu[pos[1]] > cpu[pos[0]]:
        yield ("longest_low", *pos)


def solve_times(j, d):
    intervals = []
    for step in j.get("steps", [j]):
        s = read(RAW / step["label"] / "worker.json")
        a = s["begin"] - d["start_timer"]
        b = s["end"] - d["start_timer"]
        assert 0 <= a < b <= d["wall_s"]
        intervals.append((a, b, step["label"]))
    return intervals


def analyze(j, category, name):
    folder = RAW / j["label"]
    with (folder / "samples.csv").open(newline="", encoding="utf8") as f:
        samples = list(csv.DictReader(f))
    d = read(folder / "done.json")
    assert len(samples) == int(d["samples"]) and j == d["job"]
    result = []
    saved = set()
    times = None
    for x, i, k in intervals(samples):
        if times is None:
            times = solve_times(j, d)
        a, b = samples[i], samples[k]
        ta, tb = (float(y["offset_s"]) for y in (a, b))
        dur = tb - ta

        def diff(key):
            return float(b[key]) - float(a[key])

        def diff_bytes(key):
            return int(b[key]) - int(a[key])

        steps = [z for lo, hi, z in times if lo < tb and hi > ta]
        if not steps:
            phase = "startup" if tb <= times[0][0] else "shutdown" if ta >= times[-1][1] else "between"
        else:
            phase = "solver" if any(lo <= ta and hi >= tb for lo, hi, _ in times) else "boundary"
        gap = max(
            float(samples[u + 1]["offset_s"]) - float(samples[u]["offset_s"]) for u in range(i, k)
        )
        action = diff_bytes("write_bytes")
        io = diff_bytes("read_bytes")
        ev = dict(
            run=j["label"],
            campaign=category,
            plan=name,
            profile=j["profile"],
            backend=d["backend"],
            kind=x,
            first=i,
            last=k,
            start_s=ta,
            end_s=tb,
            duration_s=dur,
            cpu_s=diff("cpu_s"),
            samples=k - i + 1,
            max_gap_s=gap,
            phase=phase,
            steps=steps,
            read_bytes=io,
            write_bytes=action,
            faults=diff_bytes("faults"),
            start_rss_MiB=int(a["rss"]) / MIB,
            rss_change_MiB=diff_bytes("rss") / MIB,
            private_change_MiB=diff_bytes("private") / MIB,
            scratch_start=int(a["scratch_bytes"]),
            scratch_change=diff_bytes("scratch_bytes"),
            free_start_MiB=int(a["available"]) / MIB,
            free_change_MiB=diff_bytes("available") / MIB,
            os_threads_start=int(a["threads"]),
            os_threads_end=int(b["threads"]),
            host_busy_s=diff("host_busy_s"),
        )
        result.append(ev)
        saved.update(range(max(i - 4, 0), min(k + 5, len(samples))))
    return result, [dict(run=j["label"], index=n, **samples[n]) for n in sorted(saved)]


def collect(partial=False):
    events = []
    samples = []
    inspected = Counter()
    for category in ("plans", "subsets", "sequences"):
        for plan in sorted((ROOT / category).glob("*.json")):
            for j in read(plan):
                if partial and not (RAW / j["label"] / "done.json").exists():
                    continue
                v, window = analyze(j, category, plan.stem)
                inspected[category] += 1
                events.extend(v)
                samples.extend(window)
    out = (RAW / "event-preview" if partial else OUT) / "events"
    write("intervals", events, out)
    write("samples", samples, out, zipped=True)
    print(dict(inspected), "runs with events", len({v["run"] for v in events}))
    for group in ("capture", "plain", "lu"):
        subset = [r for r in events if r["profile"] == group]
        print(group, Counter(r["kind"] for r in subset))
        for k in ("flat", "sample_gap", "longest_low"):
            z = [r for r in subset if r["kind"] == k]
            if z:
                v = max(z, key=lambda x: x["duration_s"])
                print(
                    " longest",
                    k,
                    v["run"],
                    round(v["duration_s"], 3),
                    round(v["cpu_s"], 4),
                    v["phase"],
                    v["write_bytes"],
                    "written",
                )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--partial", action="store_true")
    collect(p.parse_args().partial)
