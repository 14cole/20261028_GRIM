"""Cross-check the two fixed-fit QR effects and the two fixed-QR fit effects.

Use only direct, disjoint paired comparisons. Do not count individual frequency
steps as independent runs. The repeated fit contrast is a separate observation.
"""

from collections import defaultdict
from statistics import median

from rollup import save, signed
from tables import OUT, read_table, write
from verify import close

MEASURES = "solver_s wall_s cpu_s solver_cpu_s assembly_s factor_s angular_s peak_MiB peak_commit_MiB coefficients".split()
CELLS = {
    "sQR": ("s-auto", "s-qr"),
    "wQR": ("w-auto", "w-qr"),
    "fitAuto": ("s-auto", "w-auto"),
    "fitQR": ("s-qr", "w-qr"),
    "default": ("s-auto", "w-qr"),
}


def calculate(data, title, n, repeat=False):
    groups = defaultdict(list)
    arms = set()
    for v in data:
        c = v["contrast"]
        if c not in CELLS or int(v["threads"]) != n:
            continue
        if repeat and c == "fitQR" and v["phase"] == "whole":
            continue
        if not repeat and c == "fitQR" and v["phase"] == "follow":
            continue
        assert CELLS[c] == (v["control"], v["candidate"])
        for key in ("run_A", "run_B"):
            assert v[key] not in arms
            arms.add(v[key])
        groups[c].append(v)
    assert set(groups) == set(CELLS)
    complete = []
    detail = []
    for metric in MEASURES:
        row = dict(target=title, threads=n, repeat=repeat, metric=metric)
        ratios = {}
        for c in CELLS:
            a = sorted(groups[c], key=lambda v: int(v["repeat"]))
            assert len(a) == (8 if title == "coatLarge" and c != "fitAuto" else 4)
            assert [v["sequence"] for v in a] == ["AB", "BA"] * (len(a) // 2)
            assert len({v["phase"] for v in a}) == 1
            values = []
            for v in a:
                x = float(v[metric + "_A"])
                y = float(v[metric + "_B"])
                assert x > 0 and y > 0
                values.append(y / x)
                close(y - x, v[metric + "_delta"])
            ratio = median(values)
            ratios[c] = ratio
            row[c] = 100 * (ratio - 1)
            if repeat and c != "fitQR":
                continue
            second = [v if i % 2 == 0 else 1 / v for i, v in enumerate(values)]
            detail.append(
                dict(
                    target=title,
                    threads=n,
                    phase=a[0]["phase"],
                    contrast=c,
                    metric=metric,
                    N=len(values),
                    median_pct=row[c],
                    AB_pct=100 * (median(values[::2]) - 1),
                    BA_pct=100 * (median(values[1::2]) - 1),
                    second_wins=sum(x < 1 for x in second),
                    second_ties=sum(x == 1 for x in second),
                    second_pct=100 * (median(second) - 1),
                )
            )
        qr = ratios["wQR"] / ratios["sQR"]
        fit = ratios["fitQR"] / ratios["fitAuto"]
        via_qr = ratios["sQR"] * ratios["fitQR"]
        via_fit = ratios["fitAuto"] * ratios["wQR"]
        row.update(
            qr_interaction=100 * (qr - 1),
            fit_interaction=100 * (fit - 1),
            via_qr=100 * (via_qr - 1),
            via_fit=100 * (via_fit - 1),
            direct_over_via_qr=100 * (ratios["default"] / via_qr - 1),
            direct_over_via_fit=100 * (ratios["default"] / via_fit - 1),
        )
        complete.append(row)
    return complete, detail


def check_cost(emit=False):
    coat = [v for v in read_table("pairs") if v["phase"] == "20-principal"]
    sweep = [
        v for folder in ("whole", "one", "follow") for v in read_table("pairs", OUT / "series" / folder)
    ]
    results = []
    orders = []
    for name, n, repeat in (
        ("coatLarge", 1, False),
        ("coatLarge", 4, False),
        ("airfoil", 1, False),
        ("airfoil", 4, False),
        ("airfoil", 4, True),
    ):
        a, b = calculate(coat if name == "coatLarge" else sweep, name, n, repeat)
        results.extend(a)
        orders.extend(b)
    for key, rows in [("cost_interaction", results), ("run_order", orders)]:
        if emit:
            write(key, rows)
        stored = list(read_table(key))
        for x, y in zip(rows, stored, strict=True):
            assert x.keys() == y.keys()
            for k, v in x.items():
                if isinstance(v, float):
                    close(v, y[k])
                else:
                    assert str(v) == y[k]
    print(len(results), "cross-checks and", len(orders), "direct comparisons by order.")
    if emit:
        report(results, orders)


def report(rows, orders):
    doc = [
        "# Does the cost of QR change with fit?",
        "",
        "[Report](../README.md) · [Direct comparisons](../results/run_order.csv) · [All ten measures](../results/cost_interaction.csv) · [Sensitivity to order](stability.md)",
        "",
        "A negative percentage means the second setting costs less. Each of the five measured effects comes from separate, alternating pairs. The airfoil measurements cover one process per arm with ten calls at 1–10 GHz. The four-thread repeat replaces only the fit comparison at fixed support QR in the calculation. The other four measured effects are shared with the original row. The ordinary fit comparison for that budget is from the follow-up block.",
        "",
        "The QR comparison holds fit fixed. The fit comparison changes standard to weighted while holding QR fixed. The combined comparison goes directly from standard ordinary to weighted support. All use the median B/A ratio. The first interaction divides the weighted QR ratio by the standard QR ratio. The second divides the fit ratio on support QR by that on ordinary QR. Both would equal one, shown as 0%, if the changes were exactly multiplicative and the timings noiseless. Disagreement between estimates shows how much the result depends on which observations are used. These descriptive cross-checks have no statistical coverage guarantee.",
    ]
    for key, title in (
        ("solver_s", "Solver time"),
        ("wall_s", "Process wall"),
        ("cpu_s", "Process CPU"),
        ("peak_MiB", "Working set"),
        ("peak_commit_MiB", "Peak commit"),
    ):
        doc.extend(
            [
                "",
                "## " + title,
                "",
                "| Target | Threads | QR on standard | QR on weighted | Fit on ordinary | Fit on support | Combined | Interaction from QR | Interaction from fit |",
                "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
            ]
        )
        for r in rows:
            if r["metric"] != key:
                continue
            target = r["target"] + (" repeat" if r["repeat"] else "")
            doc.append(
                "| "
                + target
                + " | "
                + str(r["threads"])
                + " | "
                + " | ".join(signed(r[k]) for k in (*CELLS, "qr_interaction", "fit_interaction"))
                + " |"
            )
    doc.extend(
        [
            "",
            "## Which process finished sooner?",
            "",
            "Only solver time is shown below. In AB the candidate ran second. In BA the control ran second. The last column is the median change from first to second, independent of setting. A second-place win records a shorter duration for the arm launched second. There are no exclusions.",
            "",
            "| Target | Threads | Change | Phase | Overall | AB | BA | Second faster | Second vs first |",
            "|---|---:|---|---|---:|---:|---:|---:|---:|",
        ]
    )
    for r in orders:
        if r["metric"] != "solver_s":
            continue
        label = " → ".join(CELLS[r["contrast"]])
        doc.append(
            f"| {r['target']} | {r['threads']} | {label} | {r['phase']} | {signed(r['median_pct'])} | {signed(r['AB_pct'])} | {signed(r['BA_pct'])} | {r['second_wins']} / {r['N']} | {signed(r['second_pct'])} |"
        )
    save("cost-interaction", doc)


if __name__ == "__main__":
    check_cost(True)
