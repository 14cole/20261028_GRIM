"""Verify and display the four independent airfoil comparisons at each frequency."""

import statistics as st
from collections import defaultdict

from rollup import save, signed
from tables import read_table, write

PHASES = ("25-nine", "26-high", "27-low", "44-airtime", "45-airfits")
LABELS = {
    "default": "Standard ordinary → weighted support",
    "sQR": "Standard, ordinary → support",
    "wQR": "Weighted, ordinary → support",
    "fitQR": "Support, standard → weighted",
}
TIMES = "wall_s solver_s cpu_s solver_cpu_s assembly_s factor_s angular_s".split()
SUM = TIMES + "coefficients fallback_columns solved_columns support_rows_skipped".split()
LARGEST = "peak_MiB peak_commit_MiB op_MiB inv_MiB storage_MiB max_rank inv_rank scratch_peak".split()


def data(create=False):
    runs = {v["run"]: v for v in read_table("runs") if v["phase"] in PHASES}
    result = defaultdict(list)
    observations = defaultdict(list)
    used = set()
    for x in read_table("pairs"):
        if x["phase"] not in PHASES:
            continue
        left, right = runs[x["run_A"]], runs[x["run_B"]]
        for v in (left, right):
            assert v["run"] not in used and v["profile"] == "plain"
            used.add(v["run"])
        key = (int(x["threads"]), x["contrast"])
        f = int(float(x["freq"]))
        r = int(x["repeat"])
        result[key + (f,)].append((r, left, right))
        observations[key + (r,)].append((f, left, right))
    assert used == set(runs) and len(used) == 640
    assert len(result) == 80 and len(observations) == 32
    totals, table, summaries = [], [], []

    def summary(n, c, items):
        row = dict(threads=n, contrast=c, pairs=len(items))
        for k in SUM + LARGEST:
            a = [float(p[k]) for p, _ in items]
            b = [float(p[k]) for _, p in items]
            row[k + "_A"] = st.median(a)
            row[k + "_B"] = st.median(b)
            if k in TIMES + ["peak_MiB", "peak_commit_MiB"]:
                relative = [100 * (v / u - 1) for u, v in zip(a, b)]
                row.update(
                    {
                        k + "_pct": st.median(relative),
                        k + "_min": min(relative),
                        k + "_max": max(relative),
                        k + "_wins": sum(x < 0 for x in relative),
                    }
                )
        return row

    def merge(v):
        return {k: (sum if k in SUM else max)(float(item[k]) for item in v) for k in SUM + LARGEST}

    for n in (1, 4):
        for c in LABELS:
            aggregates = []
            for freq in range(1, 11):
                chunk = sorted(result[n, c, freq])
                assert [v[0] for v in chunk] == [1, 2, 3, 4]
                pairs = [(a, b) for _, a, b in chunk]
                row = summary(n, c, pairs)
                row.update(
                    GHz=freq,
                    field_matches=sum(v["same_field"] == "True" for pair in pairs for v in pair),
                )
                table.append(row)
            for r in range(1, 5):
                parts = sorted(observations[n, c, r])
                assert [v[0] for v in parts] == list(range(1, 11))
                a, b = [merge([v[i] for v in parts]) for i in (1, 2)]
                aggregates.append((a, b))
                row = dict(threads=n, contrast=c, repeat=r, sequence="AB" if r % 2 else "BA")
                for k in SUM + LARGEST:
                    row[k + "_A"] = a[k]
                    row[k + "_B"] = b[k]
                    if k in TIMES + ["peak_MiB", "peak_commit_MiB"]:
                        row[k + "_pct"] = 100 * (b[k] / a[k] - 1)
                totals.append(row)
            summaries.append(summary(n, c, aggregates))
    for name, z in (("isolated", table), ("individual_sums", totals), ("aggregates", summaries)):
        k = "airfoil/" + name
        if create:
            write(k, z)
        assert [{t: str(v) for t, v in row.items()} for row in z] == list(read_table(k))
    print(len(runs), "independent airfoil arms checked in", len(table), "frequency comparisons.")
    if not create:
        return

    def value(t, k, precision=2):
        return f"{t[k + '_A']:,.{precision}f} → {t[k + '_B']:,.{precision}f}"

    lines = [
        "# Airfoil costs by thread budget and frequency",
        "",
        "[Report](../AIRFOIL.md) · [One process through ten frequencies](series.md) · [Detailed comparisons](../results/airfoil/isolated.csv) · [Each sum](../results/airfoil/individual_sums.csv) · [All trials](../results/runs.csv)",
        "",
        "Each comparison uses four alternating fresh pairs per frequency at a fixed thread count. All 640 arms start fresh. An arm solves both polarizations at every one of 361 directions. Stage and CPU times are seconds. Working set and peak commitment are MiB. A negative percentage indicates a saving. Percentages are medians of the four paired changes. Arm medians can give a different ratio.",
        "",
        "## Summing independent frequencies",
        "",
        "The following descriptive calculation sums the ten separate measured times with the same repeat number for each arm. Peak memory is the largest process peak over those ten separate calls. The table reports medians over the four sums. The frequencies ran at different times and often in different blocks. Only the separately measured continuous test has ten solver calls in one process. Selection of the 9 GHz comparison and the other measurements follows the original plans. Patch-disabled, flagged repeats and linked numerical captures are separate.",
        "",
        "| Threads | Comparison | Sum of solver times | Paired change | Sum of wall times | Sum of CPU | Peak working set | Peak commit |",
        "|---:|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in summaries:
        lines.append(
            f"| {row['threads']} | {LABELS[row['contrast']]} | {value(row, 'solver_s')} | {signed(row['solver_s_pct'])} | {value(row, 'wall_s')} | {value(row, 'cpu_s')} | {value(row, 'peak_MiB', 1)} | {value(row, 'peak_commit_MiB', 1)} |"
        )
    for n in (1, 4):
        for c, title in LABELS.items():
            lines.extend(
                [
                    "",
                    f"## {title}, {n} thread" + ("s" if n > 1 else ""),
                    "",
                    "| GHz | Solver | Change | Range | Faster pairs | Assembly | Factor | Angular | Peak working set | Matches |",
                    "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
                ]
            )
            for row in table:
                if (row["threads"], row["contrast"]) != (n, c):
                    continue
                lines.append(
                    f"| {row['GHz']} | {value(row, 'solver_s', 3)} | {signed(row['solver_s_pct'])} | {signed(row['solver_s_min'])} to {signed(row['solver_s_max'])} | {row['solver_s_wins']}/4 | {value(row, 'assembly_s')} | {value(row, 'factor_s')} | {value(row, 'angular_s')} | {value(row, 'peak_MiB', 1)} | {row['field_matches']}/8 |"
                )
    lines.extend(
        [
            "",
            "Matches count output field digests equal to their separate audited captures. Assembly, factorization and angular timers overlap other measures. [All cost columns](../results/airfoil/aggregates.csv) include coefficient requests, storage, rank peaks, scratch and retries.",
        ]
    )
    save("air-costs", lines)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    data(True)
