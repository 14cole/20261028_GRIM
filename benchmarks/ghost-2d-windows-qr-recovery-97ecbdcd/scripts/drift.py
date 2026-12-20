"""Retain paired time variation, the two observed airfoil blocks and evidence for timing exceptions."""

import json
from collections import defaultdict
from math import floor
from statistics import median

from config import RAW, read
from tables import OUT, read_table, write
from scopes import markdown

STAGES = "solver_s solver_cpu_s assembly_s operators_s factor_s angular_s linear_s condition_s projection_s excitation_s validation_s".split()
WHOLE = STAGES + "wall_s cpu_s peak_MiB peak_commit_MiB flat_s low_s other_pct".split()
FINGERPRINTS = "backend dofs panels max_rank inv_rank coefficients queries op_MiB inv_MiB min_blas max_blas fallback_columns solved_columns retained_corrected_columns support_rows_skipped forecast_MiB field_hash".split()


def number(r, k):
    return float(r[k]) if r.get(k) else None


def stages(rows):
    all_runs = defaultdict(list)
    for r in rows:
        if r["kind"] in ("sweep", "frequency"):
            all_runs[r["threads"], r["arm"] + r["mode"][0], r["group"]].append(r)
    output = []
    for (t, code, g), arr in sorted(all_runs.items()):
        assert sorted(int(v["repeat"]) for v in arr) == list(range(1, 7))
        a = [x for x in arr if int(x["repeat"]) <= 3]
        b = [x for x in arr if int(x["repeat"]) > 3]
        rec = dict(threads=t, arm=code, group=g)
        for k in WHOLE:
            if any(number(v, k) is None for v in arr):
                continue
            x = median(float(v[k]) for v in a)
            y = median(float(v[k]) for v in b)
            rec[k + "_early"] = x
            rec[k + "_late"] = y
            rec[k + "_diff"] = y - x
            rec[k + "_pct"] = 100 * (y - x) / x if x > 0 else None
        output.append(rec)
    write("timing/drift", output)
    return output


def blocks():
    comparisons = defaultdict(list)
    for r in read_table("timing/pairs"):
        if r["group"] == "band":
            comparisons[r["threads"], r["control"], r["candidate"]].append(r)
    reports = []
    for (t, c, r), arr in sorted(comparisons.items()):
        rec = dict(threads=t, control=c, candidate=r)
        for g, sel in [
            ("early", [v for v in arr if int(v["repeat"]) <= 3]),
            ("late", [v for v in arr if int(v["repeat"]) > 3]),
            ("all", arr),
        ]:
            for k in (
                "solver_s",
                "assembly_s",
                "angular_s",
                "factor_s",
                "solver_cpu_s",
                "wall_s",
                "cpu_s",
                "peak_MiB",
                "peak_commit_MiB",
            ):
                rec[g + "_" + k + "_pct"] = median(float(x[k + "_pct"]) for x in sel)
                rec[g + "_" + k + "_delta"] = median(
                    float(x[k + "_delta"]) for x in sel
                )
            rec[g + "_wins"] = sum(float(v["solver_s_pct"]) < 0 for v in sel)
        reports.append(rec)
    write("timing/blocks", reports)
    return reports


def compare_signature(runs):
    groups = defaultdict(list)
    for r in runs:
        if r["process"].startswith("band"):
            groups[r["threads"], r["arm"] + r["mode"][0], int(float(r["freq"]))].append(
                r
            )
    report = []
    for (t, code, f), arr in sorted(groups.items()):
        assert len(arr) == 6
        changes = {
            k: sorted({r[k] for r in arr})
            for k in FINGERPRINTS
            if len({r[k] for r in arr}) > 1
        }
        report.append(
            dict(
                threads=t,
                code=code,
                freq=f,
                runs=len(arr),
                identical=not changes,
                changes=changes,
                **{k: arr[0][k] for k in FINGERPRINTS if k not in changes},
            )
        )
    write("timing/work", report)
    return report


def events(item, details, flags):
    name = item["process"]
    folder = RAW / name
    done = read(folder / "done.json")
    t0 = done["start_timer"]
    seq = list(read_table("samples", folder))
    assert len(seq) == int(item["samples"])
    stages = []
    if name.startswith("band"):
        stages = read(folder / "intervals.json")
    seconds = [float(y["offset_s"]) for y in seq]

    def freq(at):
        if not stages:
            return None
        return next(
            (v["freq"] for v in stages if v["start"] <= at + t0 <= v["end"]), None
        )

    lo = first = last = 0
    slow = 0.0
    for k, v in enumerate(seq):
        if v["cpu_s"] != seq[lo]["cpu_s"]:
            lo = k
        if seconds[k] - seconds[lo] > slow:
            first, last = lo, k
            slow = seconds[k] - seconds[lo]
    assert abs(float(item["flat_s"]) - slow) < 1e-5
    span = dict(
        process=name,
        flat_s=slow,
        flat_begin=seconds[first] if slow else None,
        flat_end=seconds[last] if slow else None,
        flat_frequency=freq(seconds[first]) if slow else None,
        cpu_s=item["cpu_s"],
        wall_s=item["wall_s"],
        threads=item["threads"],
        sample_n=len(seq),
        other_pct=item["other_pct"],
        peak_threads=item["max_OS_threads"],
        max_gap=item["max_sample_gap_s"],
        longest_low=item["low_s"],
        overlay=item["overlay"],
        free_low_MiB=item["free_low_MiB"],
        observed_cores=float(item["cpu_s"]) / float(item["wall_s"]),
        flags=flags,
    )
    for k in ["faults", "read_bytes", "write_bytes", "rss", "private", "available"]:
        span[k + "_during_flat"] = int(seq[last][k]) - int(seq[first][k])
        span[k + "_initial"] = int(seq[0][k])
        span[k + "_last"] = int(seq[-1][k])
    # One sample per second plus full-resolution points around any measurable stall longer than 0.25 s.
    prev = -1
    for no, x in enumerate(seq):
        sec = floor(seconds[no])
        if sec == prev and (slow < 0.25 or not (first - 5 <= no <= last + 5)):
            continue
        prev = sec
        details.append(dict(process=name, index=no, frequency=freq(seconds[no]), **x))
    return span


def investigate(all_samples, runs, flags):
    counted = {r["process"]: r for r in all_samples}
    stage_data = defaultdict(list)
    buckets = defaultdict(list)
    for r in runs:
        stage_data[r["process"]].append(r)
    for x in all_samples:
        r = stage_data[x["process"]][0]
        buckets[r["contrast"], r["arm"]].append(x["process"])
    aggregated = []
    for name, items in stage_data.items():
        data = dict(process=name, flag=flags.get(name, []))
        for k in STAGES:
            values = [float(o[k]) for o in items if o.get(k)]
            if values:
                data[k] = sum(values)
        for k in (
            "faults",
            "system_s",
            "user_s",
            "cpu_s",
            "wall_s",
            "other_pct",
            "peak_MiB",
            "peak_commit_MiB",
        ):
            data[k] = number(counted[name], k)
        data["external_s"] = data["wall_s"] - data["solver_s"]
        data["frequencies"] = len(items)
        data["captured_field_equal"] = all(x["same_field"] == "True" for x in items)
        data["capacity_changes"] = sum(int(x["capacity_changes"]) for x in items)
        data["retries"] = sum(int(x["fallback_columns"] or 0) for x in items)
        aggregated.append(data)
    a = {r["process"]: r for r in aggregated}
    reports = []
    for g, names in sorted(buckets.items()):
        for name in names:
            row = a[name]
            others = [a[p] for p in names if p != name]
            if not row["flag"] or not others:
                continue
            item = dict(
                process=name,
                contrast=g[0],
                arm=g[1],
                flags=row["flag"],
                peers=len(others),
                captured_field_equal=row["captured_field_equal"],
                capacity_changes=row["capacity_changes"],
                retries=row["retries"],
            )
            for k in STAGES + [
                "wall_s",
                "cpu_s",
                "external_s",
                "other_pct",
                "peak_MiB",
                "peak_commit_MiB",
                "faults",
                "system_s",
                "user_s",
            ]:
                if row.get(k) is None or any(v.get(k) is None for v in others):
                    continue
                ref = median(v[k] for v in others)
                item[k] = row[k]
                item[k + "_peer"] = ref
                item[k + "_delta"] = row[k] - ref
            item["largest_stage_difference"] = max(
                (k for k in STAGES[2:] if item.get(k + "_delta") is not None),
                key=lambda k: abs(item[k + "_delta"]),
                default=None,
            )
            reports.append(item)
    write("timing/investigated", reports)
    return reports


def main():
    costs = list(read_table("timing/raw"))
    runs = [x for x in read_table("runs") if x["profile"] == "plain"]
    proc = [x for x in read_table("processes") if x["profile"] == "plain"]
    flags = (
        {v["process"]: json.loads(v["reasons"]) for v in read_table("timing/anomalies")}
        if (OUT / "timing/anomalies.csv").exists()
        else {}
    )
    summary = stages(costs)
    pair = blocks()
    same = compare_signature(runs)
    traces = []
    rows = [events(x, traces, flags.get(x["process"], [])) for x in proc]
    write("timing/activity", rows)
    write("timing/samples", traces, zipped=True)
    reports = investigate(proc, runs, flags)
    print(
        "Activity checked",
        len(rows),
        "processes,",
        len(reports),
        "flagged,",
        sum(not r["identical"] for r in same),
        "changed workload fingerprints",
    )
    pieces = [
        "# Airfoil timing variation",
        "",
        "These are descriptive checks following an observed timing shift. Both halves include each fit and budget with all three solvers. Early means repeats 1–3. Late means repeats 4–6. The order of the three arms was varied each time. A single aggregate median can fall between these two ranges, especially at four threads. All six repeats contribute to every main median.",
        "",
        "The automatic screen flags a process when its time differs by over 10% from the median of the other repeats with the same solver, fit and thread budget. When three runs are faster and three slower, omitting one leaves a majority from the other group. All six can be flagged. An alert alone establishes neither an external interruption nor an invalid result.",
        "",
        "## Early and late medians",
        "",
        "All times in seconds. Within a row, both sets of three have the same requested work. CPU is solver CPU time. The assembly change is a signed difference in seconds.",
        "",
        markdown(
            [
                "T",
                "Arm",
                "Early wall",
                "Late wall",
                "Change",
                "Early CPU",
                "Late CPU",
                "Assembly Δ",
                "Factor Δ",
                "Angular Δ",
            ],
            [
                [
                    r["threads"],
                    r["arm"],
                    *(f"{r[k]:.2f}" for k in ("solver_s_early", "solver_s_late")),
                    f"{r['solver_s_pct']:+.2f}%",
                    *(
                        f"{r[k]:.2f}"
                        for k in (
                            "solver_cpu_s_early",
                            "solver_cpu_s_late",
                            "assembly_s_diff",
                            "factor_s_diff",
                            "angular_s_diff",
                        )
                    ),
                ]
                for r in summary
                if r["group"] == "band"
            ],
        ),
        "## Within-repeat paired change",
        "",
        "Solver wall time. Negative values favor the second arm. Three pairs per half, six overall. See the [paired timing records](pairs.csv.gz) and [omission sensitivity](order.csv).",
        "",
        markdown(
            ["T", "Control", "Patch", "Early", "Late", "All", "Faster"],
            [
                [
                    r["threads"],
                    r["control"],
                    r["candidate"],
                    *(
                        f"{r[k + '_solver_s_pct']:+.3f}%"
                        for k in ("early", "late", "all")
                    ),
                    r["all_wins"],
                ]
                for r in pair
                if r["candidate"][0] == "R"
                and r["control"][0] != "R"
                and r["candidate"][1] == r["control"][1]
            ],
        ),
        "## Corroboration",
        "",
        "The [work comparison](work.csv) checks backend, mesh size, panels, maximum ranks, solver counters, coefficient queries, storage, budget settings and field digests per arm and frequency. The [per-process activity](activity.csv) includes longest flat CPU intervals, sampled I/O and memory counters. The [trace excerpts](samples.csv.gz) keep one sample per second and additional points surrounding long flat intervals. [Flagged cases](investigated.csv) compare stage times with other repeats. Some timers overlap. Peak CPU frequency, temperature, effective clock per core and operating system scheduler decisions were not measured. The comparison cannot assign the common shift to one of those causes.",
    ]
    (OUT / "timing/VARIATION.md").write_text(
        "\n".join(pieces) + "\n", encoding="utf8", newline="\n"
    )


if __name__ == "__main__":
    main()
