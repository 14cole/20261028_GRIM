"""Compare clean, serial, fresh processes in matched blocks. Include anomalous runs."""

from collections import defaultdict
from itertools import combinations
from statistics import median
import math
from datetime import datetime

from config import RAW, read
from tables import read_table, write
from resources import get

PROC = "wall_s cpu_s peak_MiB peak_commit_MiB peak_private_sample_MiB scratch_peak other_pct flat_s low_s".split()
ADDITIVE = (
    "solver_s solver_cpu_s assembly_s operators_s factor_s angular_s linear_s excitation_s condition_s projection_s "
    "validation_s coefficients queries tile_channel_coefficients tile_channel_queries support_qr_attempts "
    "support_rows_skipped fallback_columns fallback_batches solved_columns suspended_batches retained_corrected_columns "
    "sheet_corrected_columns gmres_columns refinement_steps rebuilt backend_fallbacks extra_inverse_builds"
).split()
MAXIMUM = (
    "op_MiB inv_MiB storage_MiB max_rank inv_rank forecast_MiB planned_scratch".split()
)
MEASURE = PROC + ADDITIVE + MAXIMUM + ["step_s"]


def number(r, k):
    return float(r[k]) if r.get(k) not in (None, "") else None


def flatten(r):
    v = get(
        r,
        "run process case phase threads mode arm profile sequence contrast repeat freq backend",
    )
    v.update({k: number(r, k) for k in MEASURE})
    v.update(start=r["start"], same_field=r["same_field"] == "True", key=r["key"])
    return v


def blocks(rows, processes):
    steps = defaultdict(list)
    whole = []
    for r in rows:
        if r["profile"] != "plain":
            continue
        assert (
            r["quality_gate"] == "True"
            and r["observer_s"] in ("0.0", "0")
            and not r["seed"]
        )
        step = flatten(r)
        p = processes[step["process"]]
        if step["run"] == step["process"]:
            step.update(kind="single", group=r["key"])
            whole.append(step)
        else:
            step.update(
                kind="frequency",
                group="GHz" + str(int(float(r["freq"]))),
                start=p["start"],
            )
            whole.append(step)
            steps[step["process"]].append(step)
    for name, items in steps.items():
        assert len(items) == 10 and [
            int(x["freq"] and float(x["freq"])) for x in items
        ] == list(range(1, 11))
        ref = items[0]
        p = processes[name]
        assert all(
            all(
                v[k] == ref[k] for k in ("threads", "mode", "arm", "sequence", "repeat")
            )
            for v in items
        )
        total = get(
            ref, "threads mode arm sequence repeat contrast start profile phase"
        )
        total.update(
            run=name,
            process=name,
            group="band",
            kind="sweep",
            case="airfoil",
            freq="1-10",
            backend=",".join(dict.fromkeys(v["backend"] for v in items)),
            same_field=all(v["same_field"] for v in items),
        )
        for k in PROC:
            total[k] = number(p, k)
        for k in ADDITIVE + MAXIMUM + ["step_s"]:
            val = [x[k] for x in items if x[k] is not None]
            total[k] = (max(val) if k in MAXIMUM else math.fsum(val)) if val else None
        assert (
            total["solver_s"] <= total["step_s"] <= total["wall_s"]
            and total["solver_cpu_s"] <= total["cpu_s"] + 0.2
        )
        whole.append(total)
    return whole


def pairs(blocks):
    by = defaultdict(dict)
    for r in blocks:
        idx = (r["kind"], r["group"], r["threads"], int(r["repeat"]))
        code = r["arm"] + r["mode"][0]
        assert code not in by[idx]
        by[idx][code] = r
    for (kind, key, t, rep), group in by.items():
        for left, right in combinations(sorted(group), 2):
            a = group[left]
            b = group[right]
            if a["mode"] == b["mode"]:
                contrast = "solver"
            elif a["arm"] == b["arm"]:
                contrast = "fit"
            elif (left, right) in (("Bs", "Rw"), ("Qs", "Rw")):
                contrast = "joint"
            else:
                continue
            # Order fits as standard, then weighted, then tight.
            if contrast == "fit" and left[1] == "t":
                a, b = b, a
                left, right = right, left
            order = (
                left + ">" + right if a["start"] < b["start"] else right + ">" + left
            )
            if contrast == "solver":
                assert a["sequence"] == b["sequence"] and (a["start"] < b["start"]) == (
                    a["sequence"].index(a["arm"]) < a["sequence"].index(b["arm"])
                )
            pair = dict(
                kind=kind,
                group=key,
                threads=t,
                case=a["case"],
                frequency=a["freq"],
                contrast=contrast,
                control=left,
                candidate=right,
                repeat=rep,
                order=order,
                sequence=a["sequence"],
                run_a=a["run"],
                run_b=b["run"],
                reproduced=a["same_field"] and b["same_field"],
                same_backend=a["backend"] == b["backend"],
            )
            for k in MEASURE:
                x = a.get(k)
                y = b.get(k)
                if x is None or y is None:
                    continue
                pair.update({k + "_a": x, k + "_b": y, k + "_delta": y - x})
                if x > 0:
                    pair[k + "_pct"] = 100 * (y - x) / x
            yield pair


def summarize(matches):
    per = defaultdict(list)
    tags = "kind group threads case frequency contrast control candidate".split()
    for row in matches:
        per[tuple(row[k] for k in tags)].append(row)
    for tags0, arr in sorted(per.items()):
        common = dict(zip(tags, tags0, strict=True))
        assert len(arr) == len({p["repeat"] for p in arr})
        summary = dict(
            common,
            pairs=len(arr),
            orders=[v["order"] for v in arr],
            fields_verified=sum(p["reproduced"] for p in arr),
            same_backend=sum(p["same_backend"] for p in arr),
        )
        for k in MEASURE:
            a = [p[k + "_a"] for p in arr if k + "_a" in p]
            b = [p[k + "_b"] for p in arr if k + "_b" in p]
            if not a:
                continue
            s = [p[k + "_pct"] for p in arr if k + "_pct" in p]
            summary.update(
                {
                    k + "_a": median(a),
                    k + "_b": median(b),
                    k + "_difference": median(y - x for x, y in zip(a, b, strict=True)),
                    k + "_wins": sum(y < x for x, y in zip(a, b, strict=True)),
                }
            )
            if len(s) == len(a):
                summary.update(
                    {k + "_pct": median(s), k + "_min": min(s), k + "_max": max(s)}
                )
        yield summary


def band_details(rows):
    for name, arr in rows.items():
        first = arr[0]
        proc = read(RAW / name / "done.json")
        intervals = read(RAW / name / "intervals.json")
        with (RAW / name / "samples.csv").open(encoding="utf8") as f:
            import csv

            timeline = list(csv.DictReader(f))
        for item, step in zip(arr, intervals, strict=True):
            # Windows perf_counter is system-wide. Bound the per-step peaks from samples inside the step.
            points = [
                v
                for v in timeline
                if step["start"]
                <= proc["start_timer"] + float(v["offset_s"])
                <= step["end"]
            ]
            assert len(points) > 1
            yield dict(
                **get(first, "arm mode threads repeat sequence"),
                process=name,
                run=item["run"],
                freq=item["freq"],
                step_s=step["step_s"],
                solver_s=item["solver_s"],
                solver_cpu_s=item["solver_cpu_s"],
                observed_peak_MiB=max(int(v["rss"]) for v in points) / 2**20,
                observed_private_MiB=max(int(v["private"]) for v in points) / 2**20,
                cumulative_peak_MiB=step["peak"] / 2**20,
                cumulative_commit_MiB=step["commit"] / 2**20,
                samples=len(points),
                scratch_observed=max(int(v["scratch_bytes"]) for v in points),
            )


def exceptions(processes, rows):
    per = defaultdict(list)
    seq = defaultdict(list)
    for r in processes.values():
        if r["profile"] == "plain":
            per[(r["contrast"], r["arm"])].append(r)
    for r in rows:
        seq[r["process"]].append(r)
    for items in per.values():
        for r in items:
            peers = [number(s, "wall_s") for s in items if s is not r]
            reasons = []
            if r["same_field"] != "True":
                reasons.append("field-hash")
            if number(r, "flat_s") >= 0.5:
                reasons.append("cpu-flat")
            if number(r, "low_s") >= 1.0:
                reasons.append("cpu-low")
            if number(r, "other_pct") >= 20:
                reasons.append("host-load")
            if number(r, "max_sample_gap_s") >= 0.5:
                reasons.append("sampling-gap")
            if (
                peers
                and len(peers) >= 2
                and abs(number(r, "wall_s") / median(peers) - 1) > 0.1
            ):
                reasons.append("wall-10pct")
            if any(int(s["capacity_changes"]) for s in seq[r["process"]]):
                reasons.append("commit-capacity-change")
            if reasons:
                yield dict(
                    **r,
                    reasons=reasons,
                    median_other_repeats=median(peers) if peers else None,
                )


def run():
    processes = {r["process"]: r for r in read_table("processes")}
    ordered = sorted(processes.values(), key=lambda r: r["start"])
    for a, b in zip(ordered, ordered[1:]):
        assert datetime.fromisoformat(a["end"]) <= datetime.fromisoformat(b["start"])
    source = list(read_table("runs"))
    grouped = blocks(source, processes)
    whole = defaultdict(list)
    for r in grouped:
        if r["kind"] == "frequency":
            whole[r["process"]].append(r)
    if not grouped:
        return
    all_pairs = list(pairs(grouped))
    summary = list(summarize(all_pairs))
    write("timing/raw", grouped)
    write("timing/pairs", all_pairs, zipped=True)
    write("timing/summary", summary)
    write("timing/anomalies", list(exceptions(processes, source)))
    write("timing/frequency_memory", list(band_details(whole)))
    print(
        len(grouped),
        "timed rows",
        len(all_pairs),
        "pairs",
        len(whole),
        "full airfoil processes",
    )


if __name__ == "__main__":
    run()
