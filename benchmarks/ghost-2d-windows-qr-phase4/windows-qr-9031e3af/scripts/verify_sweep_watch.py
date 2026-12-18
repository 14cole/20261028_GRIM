"""Recompute observed low-CPU and sampler gaps for repeated 1–6 GHz calls."""

import hashlib
import math
from collections import defaultdict
from statistics import median

from tables import OUT, read_table, write

# The diagnostic process also imports an older observer package with its own
# module named verify. Keep these CSV checks independent of either entry point.
ROOT = OUT.parent


def unique(name, cols, folder):
    out = {}
    for row in read_table(name, folder):
        key = tuple(row[k] for k in cols.split())
        assert key not in out
        out[key] = row
    return out


def close(a, b):
    assert math.isfinite(a) and math.isfinite(b) and math.isclose(a, b, rel_tol=2e-12, abs_tol=0)


TARGET = OUT / "series" / "latency"


def summarize(run, source, interval, samples):
    lo = float(interval[source + "_start"])
    hi = float(interval[source + "_end"])
    active = [s for s in samples if lo <= float(s["offset_s"]) <= hi]
    assert len(active) >= 2
    a = [float(s["offset_s"]) for s in active]
    c = [float(s["cpu_s"]) for s in active]
    assert sorted(a) == a and sorted(c) == c
    first = 0
    gaps = []
    flat = (0.0, 0, 0)
    for i in range(1, len(a)):
        gaps.append(a[i] - a[i - 1])
        if c[i] != c[first]:
            first = i
        elif a[i] - a[first] > flat[0]:
            flat = (a[i] - a[first], first, i)
    elapsed, left, right = flat

    def delta(k):
        return int(active[right][k]) - int(active[left][k])

    return dict(
        run=run,
        source=source,
        frequency=interval["frequency"],
        seconds=hi - lo,
        samples=len(active),
        cpu_change=c[-1] - c[0],
        median_gap_s=median(gaps),
        longest_gap_s=max(gaps),
        gaps_500ms=sum(t >= 0.5 for t in gaps),
        flat_s=elapsed,
        flat_samples=right - left + 1 if elapsed else 0,
        flat_start=a[left] if elapsed else "",
        flat_end=a[right] if elapsed else "",
        flat_offset_s=a[left] - lo if elapsed else "",
        flat_rss_delta=delta("rss"),
        flat_private_delta=delta("private"),
        flat_available_delta=delta("available"),
        flat_faults=delta("faults"),
        flat_reads=delta("read_bytes"),
        flat_writes=delta("write_bytes"),
    )


def calculate(create=False):
    rows = []
    events = unique("steps", "label", OUT / "series" / "whole")
    runs = unique("runs", "run", TARGET)
    worker = hashlib.sha256(
        (ROOT / "scripts" / "sweep_watch.py").read_bytes().replace(b"\r\n", b"\n")
    ).hexdigest()
    records = defaultdict(list)
    for r in read_table("counters", TARGET):
        g = records[r["run"], r["source"]]
        assert len(g) == int(r["index"])
        g.append(r)
    frames = unique("frames", "run stack", TARGET)
    for role, tbl in (("stacks", "stages"), ("states", "threads")):
        counts = defaultdict(int)
        for v in read_table(tbl, TARGET):
            counts[v["run"]] += 1
            if role == "stacks" and v["main"]:
                assert (v["run"], v["main"]) in frames
        assert all(int(a[role]) == counts[name] > 0 for (name,), a in runs.items())
    calls = unique("calls", "run frequency", TARGET)
    assert set(calls) == {(name, str(i)) for (name,) in runs for i in range(1, 7)}
    for (run, freq), v in calls.items():
        assert runs[run,]["worker"] == worker
        x = events[v["label"],]
        assert (
            x["run"] == run
            and x["frequency"] == freq
            and x["field"] == v["field"]
            and x["backend"] == v["backend"]
        )
        assert x["same_field"] == "True" and x["variant"] == "s-qr" and x["profile"] == "plain"
        assert len(records[run, "replay"]) == int(runs[run,]["samples"])
        close(float(x["elapsed_s"]), float(v["original_end"]) - float(v["original_start"]))
        for source in ("original", "replay"):
            rows.append(summarize(run, source, v, records[run, source]))
    if create:
        write("summary", rows, TARGET)
    assert list(read_table("summary", TARGET)) == [{k: str(t) for k, t in v.items()} for v in rows]
    print("Verified", len(calls), "matching frequency replays.")
    for r in rows:
        if r["frequency"] == "6" or r["gaps_500ms"] or r["flat_s"] >= 0.5:
            print(
                r["run"],
                r["source"],
                r["frequency"],
                "GHz: longest gap",
                r["longest_gap_s"],
                "flat",
                r["flat_s"],
            )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    calculate()
