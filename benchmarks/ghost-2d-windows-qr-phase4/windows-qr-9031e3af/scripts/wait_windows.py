"""Cross-check low-CPU intervals using independent Windows and worker samples.

Uses only the exported timing series. Unknown observations stay unknown.
"""

from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict

from rollup import save
from tables import OUT, read_table, write
from verify import unique


def category(trace):
    if "residual_spool.py/__init__/61" in trace:
        return "Residual write"
    if "residual_spool.py/__init__/62" in trace:
        return "Residual flush"
    if "residual_spool.py/" in trace:
        return "Residual file"
    if not trace:
        return "Missing"
    return trace.split(" > ")[0]


def ordered(label, field):
    arr = defaultdict(list)
    for r in read_table("latency/" + label):
        arr[r["run"]].append(r)
    result = {}
    for k, rows in arr.items():
        ts = [float(r[field]) for r in rows]
        assert ts == sorted(ts)
        result[k] = (ts, rows)
    return result


def within(series, lo, hi):
    ts, rows = series
    return rows[bisect_left(ts, lo - 1e-7) : bisect_right(ts, hi + 1e-7)]


def gap(series, lo, hi):
    ts = series[0]
    points = [lo, *ts[bisect_left(ts, lo) : bisect_right(ts, hi)], hi]
    return max(v - u for u, v in zip(points, points[1:]))


def diff(data, k):
    if not data:
        return None
    if k == "cpu_s":
        return float(data[-1][k]) - float(data[0][k])
    return int(data[-1][k]) - int(data[0][k])


def intervals():
    frames = unique("latency/frames", "run stack", OUT)
    threads = ordered("threads", "time_s")
    parents = ordered("counters", "offset_s")
    stacks = ordered("stages", "time_s")
    out = []
    for name, m in stacks.items():
        # Reference time resets only when CPU advanced by more than one 31.25 ms budget.
        periods = {}
        for v in m[1]:
            duration = float(v["low_s"])
            if duration < 1:
                continue
            hi = float(v["time_s"])
            lo = hi - duration
            periods[round(lo, 5)] = (lo, hi, v)
        for a, b, v in periods.values():
            observations = within(m, a, b)
            sched = within(threads[name], a, b)
            own = within(parents[name], a, b)
            codes = Counter(
                category(frames[name, r["main"]]["frames"] if r["main"] else "") for r in observations
            )
            states = Counter(r["main"] or "unseen" for r in sched)
            dominant, n = codes.most_common(1)[0]
            last = category(frames[name, v["main"]]["frames"] if v["main"] else "")
            assert diff(observations, "cpu_s") <= 0.03125
            prev = parents[name][0]
            left = bisect_left(prev, a)
            right = bisect_right(prev, b)
            edge = parents[name][1][max(0, left - 1) : right + 1]
            row = dict(
                run=name,
                start_s=a,
                end_s=b,
                duration_s=b - a,
                cpu_watch_s=diff(observations, "cpu_s"),
                main_cpu_s=v.get("main_cpu_since_reset", ""),
                last_stack=v["main"],
                last=last,
                dominant=dominant,
                matching=n,
                frames=len(observations),
                frame_gap_s=gap(m, a, b),
                states=len(sched),
                state_gap_s=gap(threads[name], a, b),
                counters=len(own),
                counter_gap_s=gap(parents[name], a, b),
                cpu_sample_s=diff(own, "cpu_s"),
                faults=diff(own, "faults"),
                read=diff(own, "read_bytes"),
                written=diff(own, "write_bytes"),
                window_write=diff(edge, "write_bytes"),
                window_read=diff(edge, "read_bytes"),
                frame_counts=" | ".join(f"{k}={z}" for k, z in codes.most_common()),
                state_counts=" | ".join(f"{k}={z}" for k, z in states.most_common()),
            )
            out.append(row)
    return out


def produce(check=False):
    items = intervals()
    if check:
        for x, y in zip(items, read_table("latency/slow_windows"), strict=True):
            assert {k: str(v) if v is not None else "" for k, v in x.items()} == y
    else:
        write("latency/slow_windows", items)
        lines = [
            "# Low CPU activity in the instrumented repeats",
            "",
            "[Method](../METHOD.md#separating-process-waits-from-sampling-gaps) · [All intervals](../results/latency/slow_windows.csv) · [Interpreter samples](../results/latency/stages.csv.gz) · [Thread states](../results/latency/threads.csv.gz) · [Counter samples](../results/latency/counters.csv.gz)",
            "",
            "These are the repeat observations only. The worker starts a new interval when cumulative process CPU grows by more than 31.25 ms. This table includes each interval lasting at least one second, ending at the last qualifying worker sample. Duration is elapsed time including gaps between observations. A stack sampled twice on a write does not establish that the same write continued uninterrupted. CPU measures the change observed by the worker, in milliseconds. Main CPU uses the main thread’s own readings around the reset and may have a slightly different sampling interval.",
            "",
            "The stack column is the most frequent location at the Python level. Counts show matching frames over all snapshots within this interval. Thread states are independently observed .NET states of the main thread. The three largest gaps in seconds include interval boundaries, in the order Python, thread sampler and parent counter. Write and read deltas use only counter samples inside the window. Process I/O includes observer logs and can be charged upon completion of an operation. The CSV also gives the changes including a neighboring sample on either side. State labels do not identify a unique kernel wait reason.",
            "",
            "| Worker | Start, s | Elapsed, s | CPU ms | Main ms | Python location | Count | Main states | Max gaps, s | Written / read bytes |",
            "|---|---:|---:|---:|---:|---|---:|---|---:|---:|",
        ]
        for v in sorted(items, key=lambda v: -v["duration_s"]):
            counts = v["state_counts"].replace(" | ", ", ") or "—"
            ms = f"{float(v['main_cpu_s']) * 1000:.2f}" if v["main_cpu_s"] else "—"
            gaps = " / ".join(f"{v[k]:.2f}" for k in ("frame_gap_s", "state_gap_s", "counter_gap_s"))
            data = (
                f"{v['written']:,} / {v['read']:,}"
                if v["written"] is not None and v["counters"] >= 2
                else "—"
            )
            lines.append(
                f"| {v['run']} | {v['start_s']:.3f} | {v['duration_s']:.3f} | {v['cpu_watch_s'] * 1000:.2f} | {ms} | {v['dominant']} | {v['matching']}/{v['frames']} | {counts} | {gaps} | {data} |"
            )
        save("windows-waits", lines)
    print(len(items), "low-CPU windows", dict(Counter(v["dominant"] for v in items)))


if __name__ == "__main__":
    produce()
