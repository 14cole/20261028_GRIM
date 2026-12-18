"""Investigate performance alerts using process counters inside each frequency.

The Windows clock is common to the controller and worker. Use only the first
and last observations inside a call for sampled CPU and background work.
Full worker and process clocks remain the primary timing measurements.
"""

import hashlib
import os
from collections import defaultdict
from itertools import groupby
from pathlib import Path
from statistics import median

from rollup import num, save
from tables import OUT, read_table, write
from verify import close, read, unique

PHASES = ("whole", "follow", "one", "recheck")
HERE = OUT / "series" / "context"
COUNTERS = (
    "offset_s cpu_s host_busy_s rss private faults read_bytes write_bytes threads available".split()
)


def clean_runs():
    for phase in PHASES:
        folder = OUT / "series" / phase
        for r in read_table("runs", folder):
            if r["profile"] == "plain":
                yield r


def collect():
    raw = Path(os.environ["QR_RAW"])
    edges = []

    def observations():
        for r in clean_runs():
            name = r["run"]
            source = raw / name
            info = read(source / "done.json")
            assert info["field"] == r["field"]
            start = info["start_timer"]
            sha = hashlib.sha256((source / "samples.csv").read_bytes()).hexdigest()
            for t in read(source / "intervals.json"):
                edges.append(
                    dict(
                        run=name,
                        frequency=t["freq"],
                        begin=t["start"] - start,
                        end=t["end"] - start,
                        logical=info["logical"],
                        sample_sha=sha,
                    )
                )
            for i, v in enumerate(read_table("samples", source)):
                yield dict(run=name, index=i, **{k: v[k] for k in COUNTERS})

    write("samples", observations(), HERE, True, columns=["run", "index", *COUNTERS])
    write("boundaries", edges, HERE)


def compute(v, step, arm, rows):
    t0, t1 = float(v["begin"]), float(v["end"])
    assert len(rows) >= 2 and step["variant"] == arm["variant"]
    close(t1 - t0, step["elapsed_s"])
    first, last = rows[0], rows[-1]

    def delta(k):
        return float(last[k]) - float(first[k])

    dt = delta("offset_s")
    logical = int(v["logical"])
    busy = delta("host_busy_s")
    cpu = delta("cpu_s")
    assert 0 < dt <= t1 - t0 and 0 <= cpu and 0 <= busy
    gaps = []
    flat = 0
    start = float(first["offset_s"])
    for a, b in zip(rows, rows[1:]):
        end = float(b["offset_s"])
        gaps.append(end - float(a["offset_s"]))
        assert float(b["cpu_s"]) >= float(a["cpu_s"])
        if a["cpu_s"] == b["cpu_s"]:
            flat = max(flat, end - start)
        else:
            start = end
    return dict(
        run=v["run"],
        phase=arm["phase"],
        frequency=v["frequency"],
        variant=arm["variant"],
        contrast=arm["contrast"],
        repeat=arm["repeat"],
        side=arm["side"],
        n=len(rows),
        coverage=dt / (t1 - t0),
        sampled_s=dt,
        sample_cpu_s=cpu,
        cores=cpu / dt,
        other_pct=100 * (busy - cpu) / dt / logical,
        flat_s=flat,
        max_gap_s=max(gaps),
        peak_rss=max(int(k["rss"]) for k in rows),
        peak_private=max(int(k["private"]) for k in rows),
        faults=delta("faults"),
        reads=delta("read_bytes"),
        writes=delta("write_bytes"),
        max_threads=max(int(k["threads"]) for k in rows),
        min_available=min(int(k["available"]) for k in rows),
        **{
            k: float(step[k])
            for k in ("solver_s", "solver_cpu_s", "assembly_s", "factor_s", "angular_s")
        },
    )


def measurements():
    edges = unique("boundaries", "run frequency", HERE)
    steps = {}
    for label in PHASES:
        steps.update(unique("steps", "run frequency", OUT / "series" / label))
    data = {}
    it = groupby(read_table("samples", HERE), key=lambda r: r["run"])
    for (name, items), arm in zip(it, clean_runs(), strict=True):
        assert name == arm["run"] and float(arm["observer_s"]) == 0
        rows = list(items)
        assert len(rows) == int(arm["samples"])
        assert [int(k["index"]) for k in rows] == list(range(len(rows)))
        assert all(float(a["offset_s"]) < float(b["offset_s"]) for a, b in zip(rows, rows[1:]))
        pos = 0
        prev = 0
        for i in range(1, 11):
            tag = name, str(i)
            edge = edges[tag]
            begin, end = float(edge["begin"]), float(edge["end"])
            assert prev <= begin < end <= float(arm["wall_s"])
            while pos < len(rows) and float(rows[pos]["offset_s"]) < begin:
                pos += 1
            ix = pos
            while pos < len(rows) and float(rows[pos]["offset_s"]) <= end:
                pos += 1
            data[tag] = compute(edge, steps[tag], arm, rows[ix:pos])
            prev = end
    assert set(edges) == set(data)
    return data


def investigate(data):
    lookup = defaultdict(list)
    flags = {}
    for r in read_table("review/timing"):
        if r["scope"] == "isolated":
            continue
        group = r["group"].split("-", 1)[1]
        key = (r["phase"], group, r["side"], r["frequency"])
        if r["scope"] == "series":
            v = {
                k: float(r[k])
                for k in (
                    "cpu_s",
                    "solver_s",
                    "other_pct",
                    "assembly_s",
                    "angular_s",
                    "factor_s",
                    "flat_s",
                    "max_sample_gap_s",
                )
            }
        else:
            obs = data[r["run"], r["frequency"]]
            v = {**obs, "cpu_s": obs["solver_cpu_s"], "max_sample_gap_s": obs["max_gap_s"]}
        v["run"] = r["run"]
        alert = r["flagged"] == "True"
        lookup[key].append((v, alert))
        if alert:
            flags[r["run"], r["frequency"]] = key, v, r["reason"]
    out = []
    for (run, f), (key, v, reason) in flags.items():
        phase, group, side, _ = key
        # Compare against all four corresponding arms, keeping every observation.
        retry = {"fitQR": "follow", "sQR": "recheck", "wQR": "recheck"}.get(group)
        if phase != "whole":
            retry = "whole" if phase in ("follow", "recheck") and group != "fitAuto" else None
        record = dict(
            run=run, contrast=group, side=side, frequency=f, reason=reason, comparison_phase=retry or ""
        )
        for field in (
            "solver_s",
            "cpu_s",
            "other_pct",
            "assembly_s",
            "factor_s",
            "angular_s",
            "flat_s",
            "max_sample_gap_s",
        ):
            record[field] = v[field]
        for origin, scope in (("initial", key), ("comparison", (retry, group, side, f))):
            if scope not in lookup:
                continue
            items = lookup[scope]
            assert len(items) == 4
            record[origin + "_flags"] = sum(x[1] for x in items)
            record[origin + "_runs"] = " ".join(t.get("run", "") for t, _ in items).strip()
            for k in ("solver_s", "cpu_s", "other_pct", "assembly_s", "factor_s", "angular_s"):
                record[origin + "_" + k] = median(x[k] for x, _ in items)
        out.append(record)
    return out


def verify_context(emit=False):
    data = measurements()
    alerts = investigate(data)
    for name, rows in (("windows", list(data.values())), ("alerts", alerts)):
        if emit:
            write(name, rows, HERE)
        for r, v in zip(rows, read_table(name, HERE), strict=True):
            for k, x in r.items():
                if isinstance(x, float):
                    close(x, v[k])
                else:
                    assert str(x) == v[k]
    if emit:
        report(alerts)
    print(
        len(data),
        "calls aligned to process counters,",
        len(alerts),
        "flagged series and steps examined",
    )


def report(alerts):
    page = [
        "# Continuous sweep timing review",
        "",
        "[Cost report](../PERFORMANCE.md) · [All timing alerts](deviations.md) · [Aligned observations](../results/series/context/windows.csv) · [Source comparisons](../results/series/context/alerts.csv) · [Repeat measurements](series-recheck.md)",
        "",
        "Each flagged observation is compared with the median of its four original same-side observations and the corresponding four in the independent block. The order is flagged value / original median / repeat median. A dash means there is no second block. A row marked all uses process CPU, solver total and the controller’s average host estimate. Frequency rows use solver CPU, solver time and the sampled host estimate within the call. The final column counts other-block alarms at the same scope, comparison and arm. All timings, including the flags, stay in their original summaries.",
        "",
        "The background estimate is total busy processor time less the solver process CPU, divided by logical processor count and elapsed time, in percent. For a frequency this compares the first and last observations contained inside the call. It can suggest host activity but cannot identify a process, resource wait or scheduler cause.",
        "",
        "| Process | GHz | Alarm | Solver seconds | CPU seconds | Background % | Assembly seconds | Other block | Flags there |",
        "|---|---:|---|---:|---:|---:|---:|---|---:|",
    ]
    for r in alerts:

        def cells(k):
            return " / ".join(num(r.get(s + k)) for s in ("", "initial_", "comparison_"))

        page.append(
            f"| {r['run']} | {r['frequency'] or 'all'} | {r['reason']} | {cells('solver_s')} | {cells('cpu_s')} | {cells('other_pct')} | {cells('assembly_s')} | {r['comparison_phase'] or '—'} | {r.get('comparison_flags', '—')} |"
        )
    save("sweep-review", page)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    collect()
    verify_context(True)
