"""Recompute paired estimates and per-case dense outcomes from the portable CSVs, without NumPy."""

import csv
import statistics
import sys
from collections import defaultdict
from pathlib import Path


def read(root, name):
    with (root / f"{name}.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(root, name, data):
    if not data:
        return
    with (root / f"{name}.csv").open("w", newline="", encoding="utf-8") as f:
        out = csv.DictWriter(f, fieldnames=list(data[0]))
        out.writeheader()
        for r in data:
            out.writerow(
                {k: format(v, ".10g") if isinstance(v, float) else v for k, v in r.items()}
            )


def grouped(rows, *keys):
    groups = defaultdict(list)
    for r in rows:
        groups[tuple(r[k] for k in keys)].append(r)
    return groups


def timing(root, pooled=False):
    data = read(root, "pairs")
    if pooled:
        for r in data:
            r["group"] = {"repeat": "sweep", "repband": "band"}.get(r["group"], r["group"])
    runs = {r["run"]: r for r in read(root, "runs")}
    out = []
    for (group, mode, case), pairs in grouped(data, "group", "mode", "case").items():
        if case == "process" and group == "other":
            continue

        def values(k):
            return [float(p[k]) for p in pairs]

        def mean(k):
            return statistics.mean(values(k))

        ds = values("delta_s")
        pct = values("pct")
        a = mean("stock_s")
        b = mean("candidate_s")
        n = len(pairs)
        ab = sum(runs[p["control"]]["start"] < runs[p["candidate"]]["start"] for p in pairs)
        out.append(
            dict(
                group=group,
                mode=mode,
                case=case,
                n=n,
                AB=ab,
                BA=n - ab,
                wins=sum(d < 0 for d in ds),
                stock_s=a,
                candidate_s=b,
                pct=100 * (b / a - 1),
                delta_s=mean("delta_s"),
                paired_pct=mean("pct"),
                median_pct=statistics.median(pct),
                min_pct=min(pct),
                max_pct=max(pct),
                sd_delta_s=statistics.stdev(ds) if n > 1 else None,
                assembly_delta_s=mean("assembly_delta_s"),
                factor_delta_s=mean("factor_delta_s"),
                angular_delta_s=mean("angular_delta_s"),
                stock_MiB=mean("stock_MiB"),
                candidate_MiB=mean("candidate_MiB"),
                delta_MiB=mean("delta_MiB"),
            )
        )
    return out


def order_effects(root):
    """Compare identical workloads in both launch orders, including confirmation blocks."""
    runs = {r["run"]: r for r in read(root, "runs")}
    pairs = [
        dict(
            p,
            workload=runs[p["control"]]["case"],
            order="AB" if runs[p["control"]]["start"] < runs[p["candidate"]]["start"] else "BA",
        )
        for p in read(root, "pairs")
        if p["case"] == "process"
    ]
    out = []
    for (workload, mode), group in grouped(pairs, "workload", "mode").items():

        def means(rows, key):
            return tuple(
                statistics.mean(float(runs[p[k]][key]) for p in rows)
                for k in ("control", "candidate")
            )

        def pct(rows, key="wall_s"):
            if not rows:
                return None
            a, b = means(rows, key)
            return 100 * (b / a - 1)

        ab = [p for p in group if p["order"] == "AB"]
        ba = [p for p in group if p["order"] == "BA"]
        a, b = means(group, "wall_s")
        r = dict(
            workload=workload,
            mode=mode,
            blocks=" ".join(dict.fromkeys(p["group"] for p in group)),
            pairs=len(group),
            AB=len(ab),
            BA=len(ba),
            wins=sum(float(p["delta_s"]) < 0 for p in group),
            stock_s=a,
            candidate_s=b,
            pct=pct(group),
            AB_pct=pct(ab),
            BA_pct=pct(ba),
            min_pct=min(float(p["pct"]) for p in group),
            max_pct=max(float(p["pct"]) for p in group),
            frequency_pct=pct(group, "seconds"),
        )
        for key in (
            "before_first_s",
            "seconds",
            "between_s",
            "after_last_s",
            "assembly_s",
            "factor_s",
            "angular_s",
            "peak_MiB",
        ):
            left, right = means(group, key)
            r["delta_" + key] = right - left
        out.append(r)
    return out


def processes(root):
    """Pool identical workloads only, retaining full process cost and OS peak."""
    runs = {r["run"]: r for r in read(root, "runs")}
    pairs = [
        dict(
            p,
            workload=runs[p["control"]]["case"],
            block={"repeat": "sweep", "repband": "band"}.get(p["group"], p["group"]),
        )
        for p in read(root, "pairs")
        if p["case"] == "process"
    ]
    out = []
    for (group, workload, mode), group_pairs in grouped(pairs, "block", "workload", "mode").items():
        pct = [float(p["pct"]) for p in group_pairs]
        ab = sum(runs[p["control"]]["start"] < runs[p["candidate"]]["start"] for p in group_pairs)
        result = dict(
            group=group,
            workload=workload,
            mode=mode,
            pairs=len(pct),
            AB=ab,
            BA=len(pct) - ab,
            wins=sum(q < 0 for q in pct),
            min_pct=min(pct),
            max_pct=max(pct),
        )
        for k in (
            "wall_s",
            "peak_MiB",
            "cpu_s",
            "assembly_s",
            "factor_s",
            "angular_s",
            "retry_s",
            "repairs_s",
            "failed",
            "repaired",
            "retried",
        ):
            a, b = [
                statistics.mean(float(runs[p[role]][k]) for p in group_pairs)
                for role in ("control", "candidate")
            ]
            result["stock_" + k] = a
            result["candidate_" + k] = b
            result["delta_" + k] = b - a
            if k == "wall_s":
                result["pct"] = 100 * (b / a - 1)
        out.append(result)
    return out


def recovery(root):
    groups = {r["run"]: r["mode"] for r in read(root, "runs") if r["profile"] == "timing"}
    keys = {
        p[k]
        for p in read(root, "pairs")
        if p["group"] in ("band", "sweep", "repeat", "repband") and p["case"] == "process"
        for k in ("control", "candidate")
    }
    select = [
        dict(b, mode=groups[b["run"]])
        for b in read(root, "batches")
        if b["run"] in keys and b["pol"] == "HH" and b["case"] in ("air8", "air9", "air10")
    ]
    out = []
    for (mode, case, start), rows in sorted(grouped(select, "mode", "case", "start").items()):
        result = dict(
            mode=mode,
            case=case,
            start=start,
            n=len(rows),
            actions="/".join(sorted(set(r["action"] for r in rows))),
        )
        for metric in (
            "rank",
            "attempted_bad",
            "fixed",
            "full_retry",
            "attempt_s",
            "basis_s",
            "repair_s",
            "retry_s",
            "direct_s",
            "wall_s",
            "start_MiB",
            "attempt_peak_MiB",
            "recovery_peak_MiB",
            "peak_MiB",
            "end_MiB",
            "verified_peak_MiB",
            "attempt_private_MiB",
            "verified_private_MiB",
            "verified_end_MiB",
            "verified_high_water_gain_MiB",
        ):
            values = [float(r[metric]) for r in rows if r[metric] != ""]
            result[metric] = statistics.mean(values) if values else None
        for metric in ("attempted_max", "fix_max", "after_max"):
            values = [float(r[metric]) for r in rows if r[metric] != ""]
            result[metric] = max(values, default=None)
        out.append(result)
    return out


def refusals(root):
    """Where did a refusal pay or sacrifice another batch? Pair the same logical incidences."""
    indexed = grouped(read(root, "batches"), "run", "case")
    report = []
    for pair in read(root, "pairs"):
        if pair["case"] == "process" or pair["mode"] not in (
            "screen",
            "precheck",
            "probe",
            "direct",
        ):
            continue
        a, b, case = pair["control"], pair["candidate"], pair["case"]
        for x, y in zip(indexed[a, case], indexed[b, case], strict=True):
            assert all(x[k] == y[k] for k in ("case", "pol", "start", "columns", "n"))
            original, action = x["action"], y["action"]
            if original == "retry":
                classification = {
                    "screened": "refused-before-retry",
                    "retry": "retried",
                    "suspended": "retry-lost-to-suspension",
                    "off": "retry-with-compression-off",
                }.get(action, "changed-on-retry")
            elif original == "accepted":
                classification = {
                    "screened": "refused-pass",
                    "suspended": "pass-lost-to-suspension",
                    "off": "pass-with-compression-off",
                    "accepted": "pass-preserved",
                }.get(action, "changed-on-pass")
            else:
                classification = "no-stock-attempt"
            report.append(
                dict(
                    group=pair["group"],
                    mode=pair["mode"],
                    case=case,
                    control=a,
                    candidate=b,
                    pol=x["pol"],
                    start=x["start"],
                    columns=x["columns"],
                    stock_action=original,
                    candidate_action=action,
                    comparison=classification,
                    original_failures=x["attempted_bad"],
                    screen_risk=y["screen_risk"],
                    probe_angle=y.get("probe_angle"),
                    probe_columns=y.get("probe_columns"),
                    probe_reason=y.get("probe_reason"),
                    screen_s=y["until_screen_s"],
                    stock_s=x["wall_s"],
                    candidate_s=y["wall_s"],
                    delta_s=float(y["wall_s"]) - float(x["wall_s"]),
                )
            )
    return report


def by_action(root):
    """Keep coefficient forward error distinct from field and residual thresholds."""
    answer = []
    for table in ["hh_airfoil", "hh_transfer", "hh_controls", "vv_controls"]:
        if not (root / (table + ".csv")).exists():
            continue
        for (ref, case, mode), records in grouped(
            read(root, table), "reference", "case", "mode"
        ).items():
            assert len(records) == 361
            parts = grouped(records, "action")
            parts["all",] = records
            for (action,), rows in parts.items():
                values = sorted(float(e["relative_x_L2"]) for e in rows)
                worst = max(rows, key=lambda e: float(e["relative_x_L2"]))
                fields = max(rows, key=lambda e: float(e["normalized"]))
                answer.append(
                    dict(
                        reference=ref,
                        case=case,
                        mode=mode,
                        pol=table[:2].upper(),
                        action=action,
                        columns=len(rows),
                        coefficient_median=statistics.median(values),
                        coefficient_p95=values[(95 * len(rows) - 1) // 100],
                        coefficient_max=values[-1],
                        coefficient_angle=int(worst["angle"]),
                        field_max=float(fields["normalized"]),
                        field_angle=int(fields["angle"]),
                        physical=max(float(e["physical"]) for e in rows),
                        equilibrated=max(float(e["equilibrated"]) for e in rows),
                    )
                )
    return answer


def dense(root):
    rows = read(root, "dense_rows")
    fields = read(root, "dense_fields")
    out = []
    for (case, mode), blocks in grouped(rows, "case", "mode").items():
        name = f"capture-{case}-{mode}"
        data = {
            r["pol"]: float(r["normalized"])
            for r in fields
            if r["case"] == case and r["run"] == name
        }
        assert sorted(data) == ["HH", "VV"]
        counts = [sum(int(b["columns"]) for b in blocks if b["pol"] == p) for p in ["VV", "HH"]]
        assert counts == [361, 361]

        def peak(key):
            return max(float(b[key]) for b in blocks)

        bad = sum(int(b["failed"]) for b in blocks)
        out.append(
            dict(
                case=case,
                mode=mode,
                n=int(blocks[0]["n"]),
                columns=sum(counts),
                storage=blocks[0]["storage"],
                physical=peak("physical"),
                equilibrated=peak("equilibrated"),
                failed=bad,
                relative_solution_L2_block_max=peak("relative_l2"),
                rhs_max_abs=peak("rhs_max_abs"),
                VV=data["VV"],
                HH=data["HH"],
                pass_all=not bad and max(data.values()) <= 1e-10,
            )
        )
    return out


if __name__ == "__main__":
    root = Path(sys.argv[1])
    if (root / "pairs.csv").exists():
        write(root, "paired_summary", timing(root))
        write(root, "pooled", timing(root, pooled=True))
        write(root, "recovery", recovery(root))
        write(root, "refusals", refusals(root))
        write(root, "process_summary", processes(root))
        write(root, "order_effects", order_effects(root))
    if (root / "dense_rows.csv").exists():
        write(root, "dense_summary", dense(root))
        write(root, "by_action", by_action(root))
