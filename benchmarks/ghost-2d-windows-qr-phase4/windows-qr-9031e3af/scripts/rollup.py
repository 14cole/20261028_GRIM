"""Full Markdown tables and compact summaries. No solver imports."""

from collections import defaultdict

from tables import OUT, read_table, write

ROOT = OUT.parent
M = ROOT / "tables"
METRICS = "physical equilibrated field any".split()
MAXIMA = "physical equilibrated field retained_e operator_e retained_p operator_p relative_L2".split()


def save(title, lines):
    M.mkdir(exist_ok=True, parents=True)
    (M / (title + ".md")).write_bytes(("\n".join(lines).rstrip() + "\n").encode())


def fmt(v, n=3):
    if v in (None, ""):
        return "—"
    return f"{float(v):.{n}g}"


def signed(v):
    return "—" if v in (None, "") else f"{float(v):+.2f}%"


def num(v):
    return "—" if v in (None, "") else f"{float(v):,.2f}"


def pair_value(v, k):
    return num(v.get(k + "_A")) + " → " + num(v.get(k + "_B"))


def section(name):
    return "## " + name.replace("-", " · ", 1)


def rollup():
    acc = defaultdict(dict)
    for r in read_table("accuracy"):
        acc[r["run"]][r["pol"]] = r
    rows = []
    for r in read_table("runs"):
        if r["profile"] != "capture":
            continue
        label = r["run"]
        x = acc[label]
        assert set(x) == {"VV", "HH"}
        a = dict(
            **{
                k: r[k]
                for k in "run block key case degree freq threads width order variant backend dofs support_qr_attempts support_rows_skipped checked_batches checked_misses fallback_batches fallback_columns solved_columns accepted_batches coefficients max_rank inv_rank op_MiB inv_MiB".split()
            },
            lu=x["VV"]["lu"],
        )
        for key in METRICS + ["retained_e", "operator_e", "hidden_e"]:
            a[key + "_miss" if key != "hidden_e" else key] = sum(
                int(b[key + "_miss" if key != "hidden_e" else key]) for b in x.values()
            )
        a["total"] = sum(int(b["columns"]) for b in x.values())
        a["passed"] = a["total"] - a["any_miss"]
        for key in MAXIMA:
            where = max(x.values(), key=lambda v: float(v[key]))
            a[key] = float(where[key])
            a[key + "_pol"] = where["pol"]
            a[key + "_angle"] = where[key + "_angle"]
        for pol in ("VV", "HH"):
            for key in METRICS:
                a[pol + "_" + key + "_miss"] = x[pol][key + "_miss"]
        rows.append(a)
    write("audit_summary", rows)
    groups = defaultdict(list)
    for row in rows:
        groups[row["block"], row["variant"], row["threads"]].append(row)
    summaries = []
    for (block, v, t), cases in sorted(groups.items()):
        a = dict(
            block=block,
            variant=v,
            threads=t,
            runs=len(cases),
            all_pass=sum(r["any_miss"] == 0 for r in cases),
            shortened=sum(int(r["support_qr_attempts"]) > 0 for r in cases),
        )
        for key in (
            "physical_miss",
            "equilibrated_miss",
            "field_miss",
            "any_miss",
            "hidden_e",
            "total",
            "passed",
            "checked_misses",
            "fallback_batches",
            "fallback_columns",
        ):
            a[key] = sum(int(r[key]) for r in cases)
        for key in MAXIMA:
            r = max(cases, key=lambda x: x[key])
            a[key] = r[key]
            a[key + "_run"] = r["run"]
        summaries.append(a)
    write("groups", summaries)
    return rows, acc


def accuracy():
    rows, by = rollup()
    common = [
        "[Report](../README.md) · [Methods](../METHOD.md) · [Run table](../results/audit_summary.csv) · [Every channel](../results/accuracy.csv)",
        "",
        "The limits are P and E ≤ 1e−12 and F ≤ 1e−10. Miss counts are shown separately. The last count is the union. Each trial has 361 VV and 361 HH columns. Each count comes from the independent all-row audit. Reduced proposals count calls to QR on a smaller row set. Fallbacks include unsuccessful proposals. §s§, §t§ and §w§ mean standard, tight and weighted. §auto§ and §off§ use a clean checkout. §idle§ disables the patch. §qr§ enables support QR. §idleoff§ and §qroff§ exercise the disabled and enabled patch with compression off. The 361-wide rows are lower-level diagnostics.".replace(
            "§", "\u0060"
        ),
        "",
    ]
    result = ["# Every accuracy comparison", "", *common]
    details = [
        "# Channel-level maxima",
        "",
        *common,
        "Peak values in different columns can occur at different angles. The retained and operator columns give simultaneous values at maximum E. The component vectors can partially cancel. Relative L₂ compares solution coefficients.",
        "",
    ]
    last = None
    for a in rows:
        if a["block"] != last:
            last = a["block"]
            result.extend(
                [
                    "",
                    section(last),
                    "",
                    "| Run | Unknowns | P peak | E peak | E location | F peak | F location | P / E / F misses | Any | Reduced proposals | Fallbacks |",
                    "|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|",
                ]
            )
            details.extend(
                [
                    "",
                    section(last),
                    "",
                    "| Run | Pol | Peak P | Peak E | Angle | Retained at E | Operator at E | Peak F | Angle | Relative L₂ | P / E / F misses |",
                    "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
                ]
            )

        def misses(z):
            return " / ".join(str(z[k + "_miss"]) for k in METRICS[:3])

        name = a["run"]

        def loc(k):
            return a[k + "_pol"] + " " + a[k + "_angle"] + "°"

        result.append(
            f"| [{name}](../results/columns/{a['lu']}.csv.gz) | {int(a['dofs']):,} | {fmt(a['physical'])} | {fmt(a['equilibrated'])} | {loc('equilibrated')} | {fmt(a['field'])} | {loc('field')} | {misses(a)} | {a['any_miss']} | {a['support_qr_attempts']} | {a['fallback_batches']} |"
        )
        for r in by[name].values():
            details.append(
                f"| {name} | {r['pol']} | {fmt(r['physical'])} | {fmt(r['equilibrated'])} | {r['equilibrated_angle']}° | {fmt(r['retained_e_at_e'])} | {fmt(r['operator_e_at_e'])} | {fmt(r['field'])} | {r['field_angle']}° | {fmt(r['relative_L2'])} | {misses(r)} |"
            )
    save("accuracy", result)
    save("channels", details)


def timing():
    t = [
        "# Clean timings",
        "",
        "[Report](../README.md) · [Methods](../METHOD.md) · [Pairs](../results/pairs.csv) · [All statistics](../results/contrasts.csv)",
        "",
        "All observed pairs are retained. Times and resource levels are medians for A → B. The percent column is the median of the within-pair percentage changes. Negative means B used less. Range covers all pair changes. Wall and solver are in seconds, working set and commit in MiB. Solver times exclude process initialization. Wins count strictly faster process times for B. Details for every stage and ordered trial appear in the linked CSV files.",
        "",
    ]
    costs = [
        "# Stage and storage comparisons",
        "",
        "[Clean timings](timing.md) · [All statistics](../results/contrasts.csv) · [Process records](../results/runs.csv)",
        "",
        "Each cell shows A → B medians. Component times in seconds are inclusive. Storage in MiB is for retained operators and final inverses. The two rank columns show maximum operator and inverse ranks. Shared coefficient requests count once. A dash indicates that the counter is unavailable or inapplicable.",
        "",
    ]
    prev = None
    for r in read_table("contrasts"):
        if prev != r["phase"]:
            prev = r["phase"]
            t.extend(
                [
                    "",
                    section(prev),
                    "",
                    "| Group | A → B | Pairs | Wall | Change | Range | Wins | Solver | CPU | Working set | Commit |",
                    "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
                ]
            )
            costs.extend(
                [
                    "",
                    section(prev),
                    "",
                    "| Group | A → B | Assembly | Factor | RHS | Linear | Operator | Inverse | Rank | Inverse rank | Coefficients |",
                    "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
                ]
            )

        def col(k):
            return pair_value(r, k)

        def counts(k):
            return " → ".join(
                f"{float(r[k + '_' + z]):,.0f}" if r.get(k + "_" + z) else "—" for z in "AB"
            )

        tag = f"| {r['group']} | {r['control']} → {r['candidate']} |"
        t.append(
            tag
            + f" {r['pairs']} | {col('wall_s')} | {signed(r['wall_s_pct'])} | {signed(r['wall_s_min'])} to {signed(r['wall_s_max'])} | {r['wall_wins']} | {col('solver_s')} | {col('cpu_s')} | {col('peak_MiB')} | {col('peak_commit_MiB')} |"
        )
        costs.append(
            tag
            + f" {col('assembly_s')} | {col('factor_s')} | {col('angular_s')} | {col('linear_s')} | {col('op_MiB')} | {col('inv_MiB')} | {counts('max_rank')} | {counts('inv_rank')} | {counts('coefficients')} |"
        )
    save("timing", t)
    save("stages", costs)


if __name__ == "__main__":
    accuracy()
    if (OUT / "contrasts.csv").exists():
        timing()
