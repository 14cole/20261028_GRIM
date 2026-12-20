"""Make compact paired tables from clean runs only. Keep all per-step and process measures."""

from collections import defaultdict
import json
from statistics import median

from scopes import markdown
from tables import OUT, read_table, write


def number(x):
    if x in ("", None):
        return None
    return float(x)


def fmt(n, dec=2):
    return "—" if n is None else f"{n:,.{dec}f}"


def pct(n):
    return "—" if n is None else f"{n:+.2f}%"


def key_order(k):
    if k == "band":
        return (0, 0)
    if k.startswith("GHz"):
        return (1, int(k[3:]))
    for i, name in enumerate(
        ["primary", "tiled", "tiles", "small", "half", "nested", "full"], 2
    ):
        if k.startswith(name):
            return (i, k)
    return (20, k)


def tabulate(data):
    bykey = defaultdict(list)
    for s in data:
        bykey[s["group"], s["threads"], s["arm"] + s["mode"][0]].append(s)
    detail = []
    for (g, t, arm), rows in sorted(
        bykey.items(), key=lambda x: (key_order(x[0][0]), x[0][1:])
    ):
        n = len(rows)
        assert n == len({r["repeat"] for r in rows})
        x = rows[0]
        rec = dict(
            group=g,
            case=x["case"],
            kind=x["kind"],
            threads=t,
            code=arm,
            repeats=n,
            exact_matches=sum(r["same_field"] == "True" for r in rows),
            backends=sorted({r["backend"] for r in rows}),
        )
        for k, v in x.items():
            if (
                k
                in "group case kind threads arm mode phase key process sequence contrast run start profile repeat same_field backend freq".split()
            ):
                continue
            a = [number(r[k]) for r in rows if r[k] != ""]
            if not a:
                continue
            assert len(a) == n, (k, g, arm)
            rec[k] = median(a)
            rec[k + "_min"] = min(a)
            rec[k + "_max"] = max(a)
        detail.append(rec)
    write("timing/medians", detail)
    return detail


def changes(group, pairs):
    result = []
    for r in group:
        parts = pairs[r["group"], r["threads"], r["control"], r["candidate"]]
        assert len(parts) == int(r["pairs"])
        ordered = {"control_first": [], "candidate_first": []}
        for it in parts:
            ordered[
                "control_first"
                if it["order"].split(">")[0] == it["control"]
                else "candidate_first"
            ].append(float(it["solver_s_pct"]))
        obs = sorted(float(t["solver_s_pct"]) for t in parts)
        leave = (
            [median(obs[:j] + obs[j + 1 :]) for j in range(len(obs))]
            if len(obs) > 1
            else []
        )
        result.append(
            dict(
                group=r["group"],
                threads=r["threads"],
                control=r["control"],
                candidate=r["candidate"],
                pairs=len(parts),
                first_n=len(ordered["control_first"]),
                second_n=len(ordered["candidate_first"]),
                first_pct=median(ordered["control_first"])
                if ordered["control_first"]
                else None,
                second_pct=median(ordered["candidate_first"])
                if ordered["candidate_first"]
                else None,
                low_pct=obs[0],
                high_pct=obs[-1],
                median_pct=median(obs),
                faster=sum(v < 0 for v in obs),
                minimum_omit_one_pct=min(leave) if leave else None,
                maximum_omit_one_pct=max(leave) if leave else None,
                verified=sum(t["reproduced"] == "True" for t in parts),
            )
        )
    write("timing/order", result)


def tablecost(rows):
    return markdown(
        [
            "Config",
            "T",
            "Arm",
            "Runs",
            "Solver s",
            "Wall s",
            "CPU s",
            "Assembly s",
            "Factor s",
            "Angular s",
            "Peak MiB",
            "Commit MiB",
            "Field match",
        ],
        [
            [
                r["group"],
                r["threads"],
                r["code"],
                r["repeats"],
                *(
                    fmt(r.get(k))
                    for k in "solver_s wall_s cpu_s assembly_s factor_s angular_s peak_MiB peak_commit_MiB".split()
                ),
                r["exact_matches"],
            ]
            for r in rows
        ],
    )


def paired(rows, wide=True):
    k = [
        "Config",
        "T",
        "Arms",
        "n",
        "Solver Δ",
        "Range",
        "Faster",
        "Process Δ",
        "CPU Δ",
        "Peak Δ MiB",
        "Commit Δ MiB",
        "Angular Δ",
    ]
    if not wide:
        k = k[:7] + [k[-1]]

    def view(r):
        def val(k):
            return number(r.get(k))

        v = [
            r["group"],
            r["threads"],
            r["control"] + " → " + r["candidate"],
            r["pairs"],
            pct(val("solver_s_pct")),
            f"{pct(val('solver_s_min'))} … {pct(val('solver_s_max'))}",
            r["solver_s_wins"],
        ]
        if wide:
            v += [
                pct(val("wall_s_pct")),
                pct(val("cpu_s_pct")),
                fmt(val("peak_MiB_difference")),
                fmt(val("peak_commit_MiB_difference")),
            ]
        return v + [pct(val("angular_s_pct"))]

    return markdown(k, [view(x) for x in rows])


def main():
    raw = list(read_table("timing/raw"))
    data = tabulate(raw)
    summary = sorted(
        read_table("timing/summary"),
        key=lambda x: (
            key_order(x["group"]),
            x["threads"],
            x["contrast"],
            x["candidate"],
            x["control"],
        ),
    )
    by = defaultdict(list)
    for p in read_table("timing/pairs"):
        by[p["group"], p["threads"], p["control"], p["candidate"]].append(p)
    changes(summary, by)
    text = [
        "# Clean Windows timing tables",
        "",
        "B is the original baseline, Q is Phase 4 and R is the recovery patch. Lowercase s, w and t stand for standard, weighted and tight fitting. T is the thread budget. Times below are medians in seconds. Wall includes all waiting. CPU, peak working set and commitment use the main solver process. Some tiled jobs spawn additional workers. See [worker accounting](timing/WORKERS.md) for the original sampled process-tree memory and the separate repeated measurements of combined CPU and memory. Solver time includes only the solve. Stages can nest. Field match counts runs whose complete returned field digest equals its audited capture. No observations are excluded.",
        "",
        "A full airfoil process makes ten public calls in ascending frequency order. Its solver measure sums those ten calls. Peak and commitment apply to that entire process. Individual GHz measurements use the same temporal position within each process. Consequently their paired percentages have no separate process totals. See [frequency memory](timing/frequency_memory.csv) for in-step observed and cumulative counters.",
        "",
        "Comparisons are medians of individual paired percentages. Negative values mean a reduction. Range covers every paired percentage. Faster is the number of pairs where the second solver took less time. Resource differences are medians of absolute signed differences. Refer to [raw](timing/raw.csv), [paired observations](timing/pairs.csv.gz), [summaries](timing/summary.csv), [arm medians and ranges](timing/medians.csv) and [order and leave-one-pair-out checks](timing/order.csv).",
        "",
        "## Airfoil sweeps",
        "",
        tablecost([r for r in data if r["kind"] == "sweep"]),
        "### Hold the fit fixed",
        "",
        paired(
            [r for r in summary if r["group"] == "band" and r["contrast"] == "solver"]
        ),
        "### Hold the solver fixed",
        "",
        paired([r for r in summary if r["group"] == "band" and r["contrast"] == "fit"]),
        "### Change both solver and fitting",
        "",
        paired(
            [r for r in summary if r["group"] == "band" and r["contrast"] == "joint"]
        ),
        "## Airfoil frequency detail",
        "",
        "All values below use clean runs. The angular counts, ranks, coefficient changes and rejected angles come from separate [capture records](airfoil/channels.csv), [solution comparisons](airfoil/differences.csv) and [failed proposals](airfoil/rejected.csv).",
        "",
    ]
    for t in ("1", "4"):
        for fit, caption in (("s", "standard"), ("w", "weighted")):
            sel = [
                r
                for r in data
                if r["kind"] == "frequency"
                and r["threads"] == t
                and r["code"][1] == fit
            ]
            if not sel:
                continue
            group = {(r["group"], r["code"][0]): r for r in sel}

            def take(g, a, k):
                return fmt(group[g, a].get(k))

            def match(g, a, k):
                return next(
                    s[k]
                    for s in summary
                    if s["group"] == g
                    and s["threads"] == t
                    and s["control"] == a + fit
                    and s["candidate"] == "R" + fit
                )

            unit = "thread" if t == "1" else "threads"
            lines = []
            for f in range(1, 11):
                g = "GHz" + str(f)
                lines.append(
                    [
                        f,
                        *(take(g, a, "solver_s") for a in "BQR"),
                        pct(float(match(g, "B", "solver_s_pct"))),
                        pct(float(match(g, "Q", "solver_s_pct"))),
                        *(
                            take(g, "R", k)
                            for k in "solver_cpu_s assembly_s factor_s angular_s".split()
                        ),
                        fmt(group[g, "R"].get("max_rank"), 0),
                        fmt(group[g, "R"].get("inv_rank"), 0),
                        fmt(group[g, "R"].get("coefficients"), 0),
                    ]
                )
            text.extend(
                [
                    f"### {t} {unit}, {caption}",
                    "",
                    "B, Q and R are median solver times. The last seven columns describe R.",
                    "",
                    markdown(
                        [
                            "GHz",
                            "B s",
                            "Q s",
                            "R s",
                            "R vs B",
                            "R vs Q",
                            "CPU s",
                            "Assembly s",
                            "Factor s",
                            "Angular s",
                            "Rank",
                            "Inv. rank",
                            "Coefficients",
                        ],
                        lines,
                    ),
                ]
            )
    single = [r for r in data if r["kind"] == "single"]
    if single:
        text.extend(
            [
                "## Single-geometry controls",
                "",
                "The configuration suffix identifies the budget except for the archived full requests, whose numbers identify cases. Groups with a tile backend do not use H-matrix fitting even when a fitting label is present.",
                "",
                tablecost(single),
                "### Hold the fit fixed",
                "",
                paired(
                    [
                        r
                        for r in summary
                        if r["kind"] == "single"
                        and r["contrast"] == "solver"
                        and r["candidate"][0] == "R"
                    ]
                ),
                "### Hold the solver fixed",
                "",
                paired(
                    [
                        r
                        for r in summary
                        if r["kind"] == "single" and r["contrast"] == "fit"
                    ]
                ),
            ]
        )
    (OUT / "COST.md").write_text("\n".join(text), encoding="utf8", newline="\n")
    print(
        len(raw),
        "clean rows,",
        len(data),
        "group medians,",
        len(summary),
        "comparisons",
    )
    if (OUT / "timing/anomalies.csv").exists():
        flags = defaultdict(int)
        for row in read_table("timing/anomalies"):
            for flag in json.loads(row["reasons"]):
                flags[flag] += 1
        print(dict(flags))


if __name__ == "__main__":
    main()
