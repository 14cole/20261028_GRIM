"""Cross-thread reproducibility on a fixed input and fit using portable data only."""

from collections import defaultdict
from functools import lru_cache

from rollup import fmt, save
from tables import OUT, read_table, write
from verify import GATES, POLS, unique


@lru_cache(maxsize=8)
def data(label):
    record = defaultdict(list)
    for r in read_table("columns/" + label):
        record[r["run"], r["pol"]].append(r)
    for r in read_table("dense/" + label):
        record[label, r["pol"]].append(r)
    return record


def field(c):
    return complex(float(c["real"]), float(c["imag"]))


def drift(left, right, denominator):
    assert len(left) == len(right) == 361
    assert all(a["angle"] == b["angle"] for a, b in zip(left, right, strict=True))
    return max(abs(field(a) - field(b)) for a, b in zip(left, right, strict=True)) / denominator


def compare():
    pairs = []
    summary = unique("accuracy", "run pol", OUT)
    groups = defaultdict(lambda: defaultdict(list))
    events = defaultdict(list)
    for b in read_table("batches"):
        events[b["run"], b["pol"]].append(b)
    for x in read_table("runs"):
        if x["profile"] == "capture":
            key = tuple(
                x[m] for m in ("snapshot", "case", "width", "degree", "freq", "order", "variant")
            )
            groups[key][int(x["threads"])].append(x)
    for _, arms in groups.items():
        for a in arms[1]:
            for b in arms[4]:
                i, j = a["run"], b["run"]
                for p in POLS:
                    sa, sb = summary[i, p], summary[j, p]
                    assert sa["mesh"] == sb["mesh"]
                    u, v = sa["lu"], sb["lu"]
                    first, other = data(u)[i, p], data(v)[j, p]
                    peak = float(sb["peak"])
                    z = dict(
                        one=i,
                        four=j,
                        variant=a["variant"],
                        pol=p,
                        ref_one=u,
                        ref_four=v,
                        field_change=drift(first, other, peak),
                        dense_change=drift(data(u)[u, p], data(v)[v, p], peak),
                        both_fields=a["field"] == b["field"],
                    )
                    left, right = events[i, p], events[j, p]
                    assert [t["count"] for t in left] == [t["count"] for t in right]
                    for k in (
                        "rhs",
                        "solution",
                        "retained_r",
                        "fallback_columns",
                        "solved_columns",
                        "failed_count",
                    ):
                        z[k + "_match"] = all(t[k] == s[k] for t, s in zip(left, right, strict=True))
                    for k in ("coefficients", "max_rank", "inv_rank", "op_MiB", "inv_MiB"):
                        z[k + "_match"] = a[k] == b[k]
                    one = set()
                    four = set()
                    flips = set()
                    for metric, limit in GATES.items():
                        x = {k for k, r in enumerate(first) if float(r[metric]) > limit}
                        y = {k for k, r in enumerate(other) if float(r[metric]) > limit}
                        one |= x
                        four |= y
                        flips |= x ^ y
                        z[metric + "_one_only"] = len(x - y)
                        z[metric + "_four_only"] = len(y - x)
                    z.update(
                        any_one=len(one),
                        any_four=len(four),
                        any_one_only=len(one - four),
                        any_four_only=len(four - one),
                        metric_changed=len(flips),
                    )
                    pairs.append(z)
    write("thread_pairs", pairs)
    distinct = {(x["one"], x["four"]) for x in pairs}
    doc = [
        "# Thread-budget agreement",
        "",
        "[Report](../README.md) · [Cross-thread data](../results/thread_pairs.csv) · [Every angle](../results/columns) · [Input settings](../results/settings.json)",
        "",
        "All exact input matches from one thread to four, including independent repetitions in different blocks. Each row below is one channel. Only changes in the delivered X, a field or a gate are listed. ΔF and ΔLU compare the two complex curves using the four-thread dense peak. A gate change counts a direction once even if it changes two metrics. Pass changes use the union of the three limits.",
        "",
        f"Across {len(distinct)} run pairs ({len(pairs)} channels), {sum(z['solution_match'] for z in pairs)} channel solutions have identical fingerprints. A total of {sum(z['field_change'] == 0 for z in pairs)} channel field curves agree exactly. Changes to a metric affect {sum(z['metric_changed'] for z in pairs)} paired angles. The pass/fail union changes on {sum(z['any_one_only'] + z['any_four_only'] for z in pairs)}. These are counts over trials, including repeated geometries.",
        "",
        "| One thread | Four threads | Pol | X same | ΔF | ΔLU | Over any limit 1 → 4 | Metric changed | Pass changed |",
        "|---|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for v in pairs:
        altered = v["any_one_only"] + v["any_four_only"]
        if not v["solution_match"] or v["field_change"] or v["metric_changed"]:
            doc.append(
                f"| {v['one']} | {v['four']} | {v['pol']} | {v['solution_match']} | {fmt(v['field_change'])} | {fmt(v['dense_change'])} | {v['any_one']} → {v['any_four']} | {v['metric_changed']} | {altered} |"
            )
    save("threads", doc)
    print(doc[6])
    return pairs


if __name__ == "__main__":
    compare()
