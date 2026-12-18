"""Review all flagged timing runs and corresponding per-stage changes, without exclusion."""

from collections import defaultdict
from statistics import median

from rollup import save, signed
from tables import OUT, read_table, write

HIGHLIGHTS = "angular_s assembly_s factor_s".split()
STAGES = HIGHLIGHTS + "condition_s excitation_s projection_s".split()
NORMAL = "wall_s solver_s cpu_s peak_MiB peak_commit_MiB".split()


def changes(x, rows):
    observed = {}
    flagged = []
    relevant = (
        NORMAL if "frequency" not in x else ["elapsed_s", "solver_s", "solver_cpu_s", "peak_so_far_MiB"]
    )
    for k in relevant + STAGES:
        if any(v.get(k) in ("", None) for v in rows):
            continue
        data = [float(v[k]) for v in rows]
        mid = median(data)
        diff = float(x[k]) - mid
        mad = median(abs(t - mid) for t in data)
        observed[k + "_change"] = diff
        observed[k + "_center"] = mid
        observed[k + "_mad"] = mad
        if mid > 0:
            observed[k + "_pct"] = diff / mid * 100
            if k in relevant + HIGHLIGHTS and abs(diff) > max(
                4 * mad, (0.10 if k in relevant else 0.25) * mid
            ):
                flagged.append(k)
    if "frequency" not in x:
        for k, edge in (("flat_s", 0.5), ("max_sample_gap_s", 0.5), ("other_pct", 25)):
            if float(x[k]) >= edge:
                flagged.append(k)
    if x.get("same_field") == "False":
        flagged.append("field_hash")
    if x.get("same_routing") == "False":
        flagged.append("angular_path")
    largest = max(
        (k for k in STAGES if k + "_change" in observed),
        key=lambda k: abs(observed[k + "_change"]),
        default=None,
    )
    if largest:
        observed["largest_stage"] = largest
        observed["largest_change_s"] = observed[largest + "_change"]
    return flagged, observed


def inspect(origin, v):
    prior = {}
    if origin == "isolated" and (OUT / "anomalies.csv").exists():
        prior = {r["run"]: r["reasons"].split() for r in read_table("anomalies")}
    groups = defaultdict(list)
    for r in v:
        if r["profile"] == "plain":
            groups[r["phase"], r["group"], r["side"], r.get("frequency")].append(r)
    for key, items in groups.items():
        assert len(items) >= 4
        for r in items:
            reasons, stats = changes(r, items)
            if origin == "isolated":
                if "angular_path" in prior.get(r["run"], []):
                    reasons.append("angular_path")
                assert set(reasons) == set(prior.get(r["run"], []))
            record = dict(
                scope=origin,
                phase=key[0],
                group=key[1],
                side=key[2],
                frequency=key[3],
                run=r["run"],
                variant=r["variant"],
                pair=r["pair"],
                sequence=r["sequence"],
                reason=" ".join(reasons),
                flagged=bool(reasons),
                **stats,
            )
            for col in (
                NORMAL
                + STAGES
                + [
                    "solver_cpu_s",
                    "elapsed_s",
                    "other_pct",
                    "flat_s",
                    "max_sample_gap_s",
                    "faults",
                    "peak_so_far_MiB",
                    "free_low_MiB",
                    "scratch_peak",
                    "solved_columns",
                    "fallback_columns",
                    "support_rows_skipped",
                ]
            ):
                if r.get(col) not in ("", None):
                    record[col] = r[col]
            yield record


def retests(emit=False):
    """Compare fresh follow-ups with their source groups, without pooling draws."""
    pairs = defaultdict(list)
    sources = defaultdict(list)
    for x in read_table("pairs"):
        pairs[x["group"], x["phase"]].append(x)
    for group, phase in pairs:
        if phase not in {"35-retest", "46-reair"}:
            sources[group].append(phase)
    tags = {x["run"]: x["reasons"].split() for x in read_table("anomalies")}
    runs = {x["run"]: x for x in read_table("runs") if x["profile"] == "plain"}
    assert set(tags) <= set(runs)
    records = []
    for (g, follow), group in sorted(pairs.items()):
        if follow not in {"35-retest", "46-reair"}:
            continue
        (original,) = sources[g]
        x = dict(
            group=g,
            original=original,
            followup=follow,
            control=group[0]["control"],
            candidate=group[0]["candidate"],
            threads=group[0]["threads"],
        )
        for src, name in ((original, "initial"), (follow, "repeat")):
            batch = pairs[g, src]
            labels = [p["run_" + side] for p in batch for side in ("A", "B")]
            assert len(labels) == len(set(labels))
            assert all(
                p[k] == group[0][k]
                for p in batch
                for k in "key case freq degree width order contrast control candidate threads".split()
            )
            for side in ("A", "B"):
                a = runs[group[0]["run_" + side]]
                assert all(
                    all(
                        runs[p["run_" + side]][k] == a[k]
                        for k in (
                            "capture",
                            "ref",
                            "settings",
                            "snapshot",
                            "variant",
                            "dofs",
                            "backend",
                        )
                    )
                    for p in batch
                )
            x[name + "_pairs"] = len(batch)
            x[name + "_field_changes"] = sum(runs[k]["same_field"] != "True" for k in labels)
            x[name + "_flags"] = sum(k in tags for k in labels)
            x[name + "_flagged_runs"] = " ".join(k for k in labels if k in tags)
            x[name + "_reasons"] = " ".join(sorted({v for k in labels for v in tags.get(k, ())}))
            for metric in (
                "solver_s",
                "wall_s",
                "cpu_s",
                "assembly_s",
                "factor_s",
                "angular_s",
                "peak_MiB",
                "peak_commit_MiB",
            ):
                val = [
                    100 * (float(runs[p["run_B"]][metric]) / float(runs[p["run_A"]][metric]) - 1)
                    for p in batch
                ]
                x[name + "_" + metric] = median(val)
                if metric == "solver_s":
                    x[name + "_faster"] = sum(t < 0 for t in val)
                    x[name + "_min"] = min(val)
                    x[name + "_max"] = max(val)

        x["recurring"] = " ".join(
            sorted(set(x["initial_reasons"].split()) & set(x["repeat_reasons"].split()))
        )
        x["solver_same_direction"] = x["initial_solver_s"] * x["repeat_solver_s"] > 0
        records.append(x)
    if emit:
        write("review/retests", records)
    assert list(read_table("review/retests")) == [{k: str(v) for k, v in r.items()} for r in records]
    print(
        len(records), "independent retests,", sum(r["repeat_pairs"] for r in records), "follow-up pairs"
    )
    if not emit:
        return
    lines = [
        "# Independent checks of unusual timing groups",
        "",
        "[Timing discussion](../PERFORMANCE.md) · [All changes](../results/review/retests.csv) · [Flagged processes](deviations.md) · [Fresh pairs](../results/pairs.csv)",
        "",
        "The initial campaign highlighted 19 comparisons. The 8 GHz combined change was also repeated because one pair ran slower despite a shorter angular stage. The complete groups were rerun in new processes with new native validation samples. All initial and follow-up observations remain separate. The first and second entries in a cell report the initial and repeat campaigns respectively.",
        "",
        "The time and memory columns show median paired percentage changes from control to candidate. Negative means less time or memory. Flags count individual processes. A recurring flag is the same diagnostic criterion in both campaigns for that group. It may involve a different arm or a different cause. A field change counts a complex output digest that differs from the matched numerical capture.",
        "",
        "| Group | Pairs | Solver | Process | CPU | Assembly | Angular | Peak working set | Flags | Recurring criteria | Field changes |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|",
    ]
    for rec in records:

        def both(k, fmt=str):
            return " → ".join(fmt(rec[t + "_" + k]) for t in ("initial", "repeat"))

        columns = [rec["group"], both("pairs")] + [
            both(k, signed)
            for k in ("solver_s", "wall_s", "cpu_s", "assembly_s", "angular_s", "peak_MiB")
        ]
        lines.append(
            "| "
            + " | ".join(columns + [both("flags"), rec["recurring"] or "—", both("field_changes")])
            + " |"
        )
    save("retests", lines)


def analyze():
    arms = {}
    steps = []
    for plan in ("whole", "follow", "one", "recheck"):
        series = OUT / "series" / plan
        fresh = {r["run"]: r for r in read_table("runs", series)}
        assert not set(arms).intersection(fresh)
        arms.update(fresh)
        for r in read_table("steps", series):
            arm = arms[r["run"]]
            steps.append(dict(r, **{k: arm[k] for k in ("phase", "group", "side", "pair", "sequence")}))
    all_rows = [
        *inspect("isolated", read_table("runs")),
        *inspect("series", arms.values()),
        *inspect("step", steps),
    ]
    write("review/timing", all_rows, zipped=True)
    flags = [r for r in all_rows if r["flagged"]]
    write("review/flagged", flags)
    doc = [
        "# Timing observations requiring review",
        "",
        "[Report](../README.md) · [Every timing deviation](../results/review/timing.csv.gz) · [Sample events](../results/events/intervals.csv) · [Selection method](../DATA.md)",
        "",
        "Each reference median is for the same contrast, arm, thread budget and, where applicable, frequency. A step belongs to a whole-process run, so the counts are not independent. All measurements stay in the paired estimates. Changes are relative to each arm's own median. A negative change means lower time or memory.",
        "",
        "The largest stage is the largest absolute change in seconds among the recorded assembly, factorization, angular, condition, excitation and projection times. Overlap between stage clocks and operating-system effects prevent assigning a causal delay to a single component. The duration is full process time, or the step clock for frequency rows. The CPU time of a step covers only its solver call.",
        "",
        "| Scope | Records | Flagged | Distinct processes flagged |",
        "|---|---:|---:|---:|",
    ]
    for tag in ("isolated", "series", "step"):
        selected = [r for r in flags if r["scope"] == tag]
        doc.append(
            f"| {tag} | {sum(r['scope'] == tag for r in all_rows)} | {len(selected)} | {len({r['run'] for r in selected})} |"
        )
    doc.extend(
        [
            "",
            "## Individual events",
            "",
            "| Process | Scope | GHz | Reasons | Duration | Solver | CPU | Largest stage | Shift (s) |",
            "|---|---|---:|---|---:|---:|---:|---|---:|",
        ]
    )
    for r in flags:
        duration = "elapsed_s" if r["scope"] == "step" else "wall_s"
        cpu = "solver_cpu_s" if r["scope"] == "step" else "cpu_s"
        doc.append(
            f"| {r['run']} | {r['scope']} | {r['frequency'] or '—'} | {r['reason']} | {signed(r[duration + '_pct'])} | {signed(r['solver_s_pct'])} | {signed(r[cpu + '_pct'])} | {r.get('largest_stage', '—')} | {r.get('largest_change_s', 0.0):+.3f} |"
        )
    if not flags:
        doc.append("| No flags | | | | | | | | |")
    save("deviations", doc)
    retests(True)
    print(len(all_rows), "timing observations checked,", len(flags), "flags")


if __name__ == "__main__":
    analyze()
