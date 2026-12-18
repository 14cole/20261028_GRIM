"""Process and per-frequency comparisons for the ten-call Windows series."""

from collections import defaultdict
from statistics import median

from rollup import pair_value, save, signed
from tables import OUT, read_table, write
from verify import close, unique

SERIES = OUT / "series" / "whole"
METRICS = """elapsed_s solver_s solver_cpu_s assembly_s hmatrix_s factor_s angular_s linear_s condition_s excitation_s projection_s peak_so_far_MiB op_MiB inv_MiB storage_MiB max_rank inv_rank coefficients queries support_qr_attempts support_rows_skipped solved_columns fallback_batches fallback_columns accepted_batches refinement_steps sheet_corrected_columns""".split()


def reduce_steps(folder=SERIES, emit=False):
    data = unique("steps", "run frequency", folder)
    jobs = unique("runs", "run", folder)
    steps = []
    groups = defaultdict(list)
    for pair in read_table("pairs", folder):
        ca, cb = pair["run_A"], pair["run_B"]
        a, b = (jobs[x,] for x in (ca, cb))
        assert a["pair"] == b["pair"] == pair["pair"] and a["profile"] == b["profile"] == "plain"
        assert int(a["repeat"]) == int(b["repeat"])
        assert a["sequence"] == b["sequence"] == pair["sequence"]
        assert a["side"] == "A" and b["side"] == "B"
        for f in map(str, range(1, 11)):
            x = data[ca, f]
            y = data[cb, f]
            assert x["n"] == y["n"] and x["variant"] == a["variant"] and y["variant"] == b["variant"]
            out = dict(
                contrast=a["contrast"],
                frequency=f,
                n=x["n"],
                pair=a["pair"],
                repeat=a["repeat"],
                sequence=a["sequence"],
                run_A=ca,
                run_B=cb,
                control=x["variant"],
                candidate=y["variant"],
                matched=x["same_field"] == y["same_field"] == "True",
            )
            for key in METRICS:
                if x.get(key) in ("", None) or y.get(key) in ("", None):
                    continue
                lo, hi = float(x[key]), float(y[key])
                out.update({key + "_A": lo, key + "_B": hi, key + "_delta": hi - lo})
                if lo > 0:
                    out[key + "_pct"] = 100 * (hi / lo - 1)
            groups[out["contrast"], f].append(out)
            steps.append(out)
    rows = []
    for group in sorted(groups, key=lambda k: (k[0], int(k[1]))):
        g = sorted(groups[group], key=lambda x: int(x["repeat"]))
        assert [v["sequence"] for v in g] == ["AB", "BA", "AB", "BA"]
        summary = {k: g[0][k] for k in ("contrast", "frequency", "n", "control", "candidate")}
        assert all(all(v[k] == summary[k] for k in summary) for v in g)
        summary.update(
            pairs=len(g),
            matching=sum(v["matched"] for v in g),
            wins=sum(v["solver_s_delta"] < 0 for v in g),
        )
        for k in METRICS:
            for suffix in ("_A", "_B", "_delta", "_pct"):
                key = k + suffix
                if all(key in v for v in g):
                    summary[key] = median(v[key] for v in g)
        for side in ("A", "B"):
            for k in ("fallback_columns", "solved_columns"):
                vals = [v[k + "_" + side] for v in g]
                summary[k + "_" + side + "_min"] = min(vals)
                summary[k + "_" + side + "_max"] = max(vals)
        summary["solver_s_min"] = min(v["solver_s_pct"] for v in g)
        summary["solver_s_max"] = max(v["solver_s_pct"] for v in g)
        rows.append(summary)
    assert len(rows) == {"one": 50, "whole": 40, "follow": 20, "recheck": 20}[folder.name] and len(
        steps
    ) == 4 * len(rows)
    for name, objects in [("frequency_pairs", steps), ("by_frequency", rows)]:
        if emit:
            write(name, objects, folder)
        else:
            got = list(read_table(name, folder))
            for expected, observed in zip(objects, got, strict=True):
                for k, v in expected.items():
                    if isinstance(v, float):
                        close(v, observed[k])
                    else:
                        assert str(v) == observed[k]
    return rows


def report(folder=SERIES):
    data = reduce_steps(folder, emit=True)
    rows = [
        "# Airfoil from 1 through 10 GHz in a single process",
        "",
        "[Report](../README.md) · [Fresh single-frequency trials](timing.md) · [Each frequency](../results/series/whole/steps.csv) · [Pair deltas](../results/series/whole/frequency_pairs.csv) · [All metrics](../results/series/whole/by_frequency.csv)",
        "",
        "Each arm starts a fresh process and makes ten calls in increasing frequency order at four threads. Each contrast has its own four alternating pairs. Each call solves 361 angles for VV and HH. Solver time excludes process setup. Table entries are separate medians, with the percent change computed from matched ratios. A win means a lower candidate time. CPU and elapsed time are in seconds. Memory is in MiB.",
        "",
        "## Complete process",
        "",
        "| A → B | Wall | Change | Wins | Solver | Change | CPU | Peak working set | Peak commit |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    summary = list(read_table("contrasts", folder))
    for r in summary:

        def pv(k):
            return pair_value(r, k)

        rows.append(
            f"| {r['control']} → {r['candidate']} | {pv('wall_s')} | {signed(r['wall_s_pct'])} | {r['wall_wins']} / {r['pairs']} | {pv('solver_s')} | {signed(r['solver_s_pct'])} | {pv('cpu_s')} | {pv('peak_MiB')} | {pv('peak_commit_MiB')} |"
        )
    rows.extend(
        [
            "",
            "## Within each process",
            "",
            "Assembly, factorization and the complete angular stage are inclusive. The last memory value is the running process peak through that frequency. Retry counts describe all columns in discarded batches. Cumulative peaks are distinct from the per-frequency peaks of independent fresh processes. A timing win here compares the solver calls. See the CSV for inverse sizes, ranks, projection, excitation and coefficient counts.",
        ]
    )
    prev = None
    for r in data:
        if r["contrast"] != prev:
            prev = r["contrast"]
            rows.extend(
                [
                    "",
                    f"### {r['control']} → {r['candidate']}",
                    "",
                    "| GHz | Unknowns | Solver | Change | Range | Wins | Solver CPU | Assembly | Factor | RHS | Retry columns | Peak so far |",
                    "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
                ]
            )

        def value(k):
            return pair_value(r, k)

        def retry(s):
            a, b = (int(r["fallback_columns_" + s + "_" + k]) for k in ("min", "max"))
            return str(a) if a == b else f"{a}–{b}"

        rows.append(
            f"| {r['frequency']} | {int(r['n']):,} | {value('solver_s')} | {signed(r['solver_s_pct'])} | {signed(r['solver_s_min'])} to {signed(r['solver_s_max'])} | {r['wins']} / {r['pairs']} | {value('solver_cpu_s')} | {value('assembly_s')} | {value('factor_s')} | {value('angular_s')} | {retry('A')} → {retry('B')} | {value('peak_so_far_MiB')} |"
        )
    name = folder.name
    if name != "whole":
        rows[2] = rows[2].replace("series/whole/", "series/" + name + "/")
        rows[0] += (
            " · "
            + {
                "one": "one thread",
                "follow": "four-thread fit follow-up",
                "recheck": "four-thread QR repeats",
            }[name]
        )
        if name == "one":
            rows[4] = rows[4].replace("at four threads", "at one thread")
        elif name == "recheck":
            rows[4] += (
                " These pairs repeat both fixed-fit QR comparisons after the original stage and CPU alerts. They are reported independently of the first measurements."
            )
        else:
            rows[4] += (
                " The first four pairs repeat the fixed-support fit comparison without other contrasts in between. The next four hold ordinary QR fixed. The original interleaved pairs remain separate."
            )
    save("series" if name == "whole" else "series-" + name, rows)
    reduce_steps(folder)
    print("Checked", len(data), "per-frequency paired contrasts.")


if __name__ == "__main__":
    for directory in ("whole", "follow", "one", "recheck"):
        folder = SERIES.parent / directory
        if (folder / "pairs.csv").exists():
            report(folder)
