"""Order and influence diagnostics. All primary comparisons keep every run."""

from collections import defaultdict
from statistics import median

from rollup import save, signed
from tables import OUT, read_table, write


def sensitivity(values):
    assert len(values) >= 4 and len(values) % 2 == 0
    # Each AB/BA pair of ratios has one first run and one second run
    # for each variant. Drop two adjacent repeats in this cell only.
    influence = [median(values[:i] + values[i + 2 :]) for i in range(0, len(values), 2)]
    ab = median(values[::2])
    ba = median(values[1::2])
    return dict(
        paired_median=median(values),
        wins=sum(x < 0 for x in values),
        ties=values.count(0.0),
        min=min(values),
        max=max(values),
        AB=ab,
        BA=ba,
        drop_low=min(influence),
        drop_high=max(influence),
        stable_lower=int(max(influence + [ab, ba, median(values)]) < 0),
        stable_higher=int(min(influence + [ab, ba, median(values)]) > 0),
    )


def get_rows(folder):
    grouped = defaultdict(list)
    for r in read_table("pairs", folder):
        grouped[r["phase"], r["group"]].append(r)
    data = []
    for k, g in sorted(grouped.items()):
        g.sort(key=lambda v: int(v["repeat"]))
        assert [r["sequence"] for r in g] == ["AB", "BA"] * (len(g) // 2)
        assert [int(r["repeat"]) for r in g] == list(range(1, len(g) + 1))
        for name in (
            "solver_s",
            "wall_s",
            "cpu_s",
            "peak_MiB",
            "peak_commit_MiB",
            "factor_s",
            "angular_s",
            "assembly_s",
        ):
            info = {
                key: g[0][key]
                for key in ("phase", "group", "key", "contrast", "control", "candidate", "threads")
            }
            ratios = [100 * (float(x[name + "_B"]) / float(x[name + "_A"]) - 1) for x in g]
            data.append(dict(**info, measure=name, pairs=len(g), **sensitivity(ratios)))
    return data


def produce(emit=False):
    data = get_rows(OUT)
    for plan in ("whole", "follow", "one", "recheck"):
        data.extend(get_rows(OUT / "series" / plan))
    if not emit:
        for row, stored in zip(data, read_table("stability"), strict=True):
            assert {k: str(v) for k, v in row.items()} == stored
        print("Verified", len(data), "order and sensitivity summaries.")
        return
    write("stability", data)
    lines = [
        "# Order and sensitivity of solver time",
        "",
        "[All eight measures](../results/stability.csv) · [Individual pairs](../results/pairs.csv) · [Ten-frequency pairs at four threads](../results/series/whole/pairs.csv) · [Follow-up](../results/series/follow/pairs.csv) · [One thread](../results/series/one/pairs.csv) · [QR repeats](../results/series/recheck/pairs.csv)",
        "",
        "B is the candidate. Negative percentages mean it finished sooner. The primary median uses every pair. AB and BA are the two run orders separately. The last column shows the range of medians obtained by omitting one consecutive AB and BA block at a time in that comparison. No observations are removed from the result. These ranges measure sensitivity to order and individual blocks. They carry no statistical coverage guarantee.",
        "",
        "The corresponding CSV repeats the calculation for process wall, CPU, working set, commit, assembly, factorization and angular time. The lower and higher indicators require the same strict direction for the primary result, both orders and every block omission. They are descriptive only.",
    ]
    previous = None
    for r in data:
        if r["measure"] != "solver_s":
            continue
        if previous != r["phase"]:
            previous = r["phase"]
            lines.extend(
                [
                    "",
                    "## " + previous,
                    "",
                    "| Key | A → B | Faster pairs | Median | All pairs | AB | BA | Leave one block out |",
                    "|---|---|---:|---:|---:|---:|---:|---:|",
                ]
            )

        def span(a, b):
            return signed(r[a]) + " to " + signed(r[b])

        lines.append(
            f"| {r['key']} | {r['control']} → {r['candidate']} | {r['wins']} / {r['pairs']} | {signed(r['paired_median'])} | {span('min', 'max')} | {signed(r['AB'])} | {signed(r['BA'])} | {span('drop_low', 'drop_high')} |"
        )
    save("stability", lines)
    print(len(data), "sensitivity summaries")


if __name__ == "__main__":
    produce(True)
