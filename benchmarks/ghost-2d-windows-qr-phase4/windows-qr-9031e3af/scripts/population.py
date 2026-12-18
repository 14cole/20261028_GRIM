"""Separate exact repeats from changes of angle order, width, materials or budget."""

from collections import defaultdict

from rollup import save
from tables import OUT, read_table, write
from transitions import COMPARISONS
from verify import GATES, POLS, unique

METRICS = (*GATES, "any")
COUNTS = [k + "_" + suffix for k in METRICS for suffix in ("A", "B", "new", "cleared", "repeat")]


def summarize(contrast, scope, items):
    control, candidate = COMPARISONS[contrast]
    result = dict(
        contrast=contrast,
        scope=scope,
        control=control,
        candidate=candidate,
        requests=len(items),
        columns=722 * len(items),
    )
    statuses = defaultdict(int)
    best = 0
    for pair in items:
        assert {r["pol"] for r in pair} == set(POLS) and len(pair) == 2
        a, b = (sum(int(r["any_" + s]) for r in pair) for s in "AB")
        statuses[a > 0, b > 0] += 1
        best += min(a, b)
    result.update(
        both_pass=statuses[False, False],
        only_B_pass=statuses[True, False],
        only_A_pass=statuses[False, True],
        neither_pass=statuses[True, True],
        minimum_whole=best,
    )
    for k in COUNTS:
        result[k] = sum(int(r[k]) for pair in items for r in pair)
    for k in METRICS:
        assert (
            result[k + "_A"] - result[k + "_cleared"]
            == result[k + "_repeat"]
            == result[k + "_B"] - result[k + "_new"]
        )
    return result


def assess(emit=False):
    runs = {k[0]: v for k, v in unique("runs", "run", OUT).items()}
    by = defaultdict(lambda: defaultdict(list))
    for v in read_table("transitions"):
        by[v["contrast"]][v["key"]].append(v)
    info = []
    mapping = []
    for contrast, items in sorted(by.items()):
        distinct = {}
        active = []
        for key, channels in sorted(items.items()):
            channels.sort(key=lambda x: x["pol"])
            assert all(int(r["columns"]) == 361 for r in channels)
            left, right = [runs[channels[0][k]] for k in ("control", "candidate")]
            assert (left["variant"], right["variant"]) == COMPARISONS[contrast]
            keys = "case snapshot degree freq order width threads dofs backend".split()
            assert all(left[f] == right[f] for f in keys)
            ident = tuple(left[f] for f in keys)
            orig = distinct.setdefault(ident, channels)
            for u, v in zip(channels, orig, strict=True):
                assert all(
                    u[k] == v[k] for k in ["pol", *COUNTS, *[m + "_new_angles" for m in METRICS]]
                )
                for k in ("control", "candidate"):
                    assert runs[u[k]]["field"] == runs[v[k]]["field"]
            applied = int(right["support_qr_attempts"]) > 0
            mapping.append(
                dict(
                    contrast=contrast,
                    key=key,
                    representative=orig[0]["key"],
                    capture_A=left["run"],
                    capture_B=right["run"],
                    active_B=int(applied),
                )
            )
            if channels is orig and applied:
                active.append(channels)
        for scope, rows in (
            ("all", list(items.values())),
            ("distinct", list(distinct.values())),
            ("distinct_active_B", active),
        ):
            if rows:
                info.append(summarize(contrast, scope, rows))
    for name, data in (("population", info), ("population_keys", mapping)):
        if emit:
            write(name, data)
        else:
            for new, old in zip(data, read_table(name), strict=True):
                assert old == {k: str(t) for k, t in new.items()}
    if emit:
        doc = [
            "# Changes of numerical status on matched requests",
            "",
            "[Decision](../README.md) · [Membership](../results/population_keys.csv) · [All counts](../results/population.csv) · [Underlying contrasts](../results/transitions.csv.gz)",
            "",
            "The two arms of a comparison always use the same input, discretization, angle sequence and budget. A request covers 722 columns. Each column is counted once if any limit is exceeded. New is a previously passing column that exceeds a limit on B. Cleared is the reverse. The P, E and F counts also include newly exceeded individual limits on columns that already failed a different test. The final two columns count entire requests that pass only with B or only with A.",
            "",
            "A distinct request uses the case, snapshot hash, polynomial order, frequency, ordered angles, batch width, thread budget, number of unknowns and backend. Before grouping, the script checks both arms' field hashes and all transition counts. The active subset requires at least one support reduction in B. The inputs deliberately include hard and repeated experiments. Comparisons with different denominators cannot be ranked by dividing these totals by the number of tests.",
        ]
        for k, heading in [
            ("distinct", "Distinct requests"),
            ("distinct_active_B", "Distinct requests with active support QR on B"),
            ("all", "All trials including repeats"),
        ]:
            doc.extend(
                [
                    "",
                    "## " + heading,
                    "",
                    "| Test | A → B | Requests | Columns over any limit | New | Cleared | New P / E / F | Only B passes | Only A passes |",
                    "|---|---|---:|---:|---:|---:|---:|---:|---:|",
                ]
            )
            for r in info:
                if r["scope"] != k:
                    continue
                gates = " / ".join(f"{r[g + '_new']:,}" for g in GATES)
                doc.append(
                    f"| {r['contrast']} | {r['control']} → {r['candidate']} | {r['requests']} | {r['any_A']:,} → {r['any_B']:,} | {r['any_new']:,} | {r['any_cleared']:,} | {gates} | {r['only_B_pass']} | {r['only_A_pass']} |"
                )
        save("population", doc)
    print(len(mapping), "whole-request contrasts,", len(info), "summaries checked.")


if __name__ == "__main__":
    assess(True)
