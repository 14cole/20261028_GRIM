"""Join clean costs to independent captures. Recount the exact union by direction."""

from collections import defaultdict
from functools import lru_cache

from rollup import fmt, save, section, signed
from tables import OUT, read_table, write
from verify import GATES, POLS, unique


@lru_cache(maxsize=8)
def outcomes(lu):
    observed = defaultdict(dict)
    for r in read_table("columns/" + lu):
        k = r["pol"], int(r["position"])
        result = observed[r["run"]]
        assert k not in result
        failures = tuple(g for g, limit in GATES.items() if float(r[g]) > limit)
        result[k] = (r["angle"], failures)
    return observed


def match(a, b, acc, captures):
    left, right = [captures[k] for k in (a, b)]
    assert left["profile"] == right["profile"] == "capture"
    assert all(
        left[k] == right[k] for k in "input snapshot threads case freq degree order width dofs".split()
    )
    result = dict(capture_A=a, capture_B=b)
    failures = []
    inputs = []
    for side, name in (("A", a), ("B", b)):
        ref = acc[name, "VV"]["lu"]
        assert acc[name, "HH"]["lu"] == ref
        response = outcomes(ref)[name]
        inputs.append({k: v[0] for k, v in response.items()})
        indices = {k for k, v in response.items() if v[1]}
        failures.append(indices)
        result["lu_" + side] = ref
        result["miss_" + side] = len(indices)
        result["backend_" + side] = captures[name]["backend"]
        assert sum(int(acc[name, p]["any_miss"]) for p in POLS) == len(indices)
        assert len(response) == sum(int(acc[name, p]["columns"]) for p in POLS)
        for g in GATES:
            result[g + "_miss_" + side] = sum(g in v[1] for v in response.values())
            result[g + "_peak_" + side] = max(float(acc[name, p][g]) for p in POLS)
            assert result[g + "_miss_" + side] == sum(int(acc[name, p][g + "_miss"]) for p in POLS)
    assert inputs[0] == inputs[1]
    for p in POLS:
        assert acc[a, p]["mesh"] == acc[b, p]["mesh"] and acc[a, p]["peak"] == acc[b, p]["peak"]
    if result["lu_A"] != result["lu_B"]:
        assert captures[result["lu_A"]]["field"] == captures[result["lu_B"]]["field"]
    u, v = failures
    result.update(total=len(inputs[0]), new=len(v - u), cleared=len(u - v), shared=len(u & v))
    return result


def build(timings, ordered, runs):
    samples = defaultdict(list)
    for row in ordered:
        samples[row["phase"], row["group"]].append(row)
    acc = unique("accuracy", "run pol", OUT)
    merged = []
    for r in timings:
        group = r["phase"], r["group"]
        comparisons = samples.pop(group)
        assert len(comparisons) == int(r["pairs"])
        timed = [(runs[t["run_A"]], runs[t["run_B"]]) for t in comparisons]
        sources = {(a["capture"], b["capture"]) for a, b in timed}
        assert len(sources) == 1
        a, b = sources.pop()
        info = match(a, b, acc, runs)
        identical = 0
        for pair in timed:
            for j, side, name in zip(pair, ("A", "B"), (a, b), strict=True):
                assert j["profile"] == "plain" and float(j["observer_s"]) == 0
                assert j["ref"] == info["lu_" + side]
                assert all(
                    j[k] == runs[name][k]
                    for k in "variant input snapshot threads case freq degree order width dofs".split()
                )
                same = j["field"] == runs[name]["field"]
                assert same == (str(j["same_field"]) == "True")
                identical += int(same)
        assert identical == int(r["field_matches"])
        merged.append(
            dict(
                phase=group[0],
                group=group[1],
                contrast=r["contrast"],
                pairs=r["pairs"],
                exact_fields=identical,
                **info,
                **{
                    k: r[k]
                    for k in (
                        "wall_s_pct",
                        "solver_s_pct",
                        "cpu_s_pct",
                        "peak_MiB_pct",
                        "peak_commit_MiB_pct",
                    )
                },
            )
        )
    assert not samples
    return merged


def compare(emit=False):
    runs = {k[0]: r for k, r in unique("runs", "run", OUT).items()}
    result = build(read_table("contrasts"), read_table("pairs"), runs)
    if not emit:
        for r, old in zip(result, read_table("joint"), strict=True):
            assert {k: str(v) for k, v in r.items()} == old
    else:
        write("joint", result)
        lines = [
            "# Accuracy and cost on the same requests",
            "",
            "[Reading the results](../PERFORMANCE.md) · [Full precision](../results/joint.csv) · [Per-stage costs](stages.md) · [Per-channel limits](channels.md)",
            "",
            "Miss counts use the union of the three limits per column in separate instrumented captures. New counts previously passing directions that now fail at least one limit. Cleared counts the reverse. Max F uses the larger of the two independently normalized channel peaks. Times and peak working set report the median change over all matched clean processes. A negative percentage means a reduction. Exact counts the timed fields matching their own capture across both arms. A matching field alone cannot prove identical coefficients. Select either run for all its angle records, including other fits on that mesh.",
            "",
        ]
        previous = None
        for r in result:
            if r["phase"] != previous:
                previous = r["phase"]
                lines.extend(
                    [
                        "",
                        section(previous),
                        "",
                        "| Group | Captures A → B | Misses | New / cleared | Max F | Process | Solver | Working set | Exact |",
                        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
                    ]
                )
            label = " → ".join(
                f"[{r['capture_' + s]}](../results/columns/{r['lu_' + s]}.csv.gz)" for s in ("A", "B")
            )
            lines.append(
                f"| {r['group']} | {label} | {r['miss_A']} → {r['miss_B']} | {r['new']} / {r['cleared']} | {fmt(r['field_peak_A'], 4)} → {fmt(r['field_peak_B'], 4)} | {signed(r['wall_s_pct'])} | {signed(r['solver_s_pct'])} | {signed(r['peak_MiB_pct'])} | {r['exact_fields']}/{2 * int(r['pairs'])} |"
            )
        save("joint", lines)
    print(f"Linked {len(result)} matched contrasts to independently recomputed failure sets.")


if __name__ == "__main__":
    compare(True)
