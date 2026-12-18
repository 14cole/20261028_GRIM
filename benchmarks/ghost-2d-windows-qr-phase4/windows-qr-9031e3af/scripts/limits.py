"""Limits of choosing between two complete fits. No selection or mixed solve."""

from collections import Counter, defaultdict

from rollup import save
from tables import read_table, write
from verify import GATES, POLS


def flags(r):
    p, e, f = [float(r[k]) > limit for k, limit in GATES.items()]
    keep = (
        float(r["retained_p"]) <= GATES["physical"] and float(r["retained_e"]) <= GATES["equilibrated"]
    )
    return (p or e or f, keep, p or e, f)


def inventory():
    runs = {r["run"]: r for r in read_table("runs")}
    stats = {(r["run"], r["pol"]): r for r in read_table("accuracy")}
    choices = defaultdict(dict)
    for (k, _), r in stats.items():
        if r["variant"] in ("t-qr", "w-qr"):
            # An independent dense reference can audit identical vectors at both budgets.
            request = (r["lu"], runs[k]["key"], runs[k]["threads"])
            assert choices[request].setdefault(r["variant"], k) == k
    out = []
    for (label, _, _), jobs in sorted(choices.items()):
        if len(jobs) != 2:
            continue
        a, b = jobs["w-qr"], jobs["t-qr"]
        assert a != b and runs[a]["quality_gate"] == runs[b]["quality_gate"] == "True"
        for prop in "block input snapshot dofs order width freq threads degree backend".split():
            assert (
                runs[a][prop] == runs[b][prop] == runs[label][prop]
                if prop != "backend"
                else runs[a][prop] == runs[b][prop]
            )
        modes = [int(runs[j]["support_qr_attempts"]) for j in (a, b)]
        table = defaultdict(dict)
        for r in read_table("columns/" + label):
            if r["run"] not in (a, b):
                continue
            k = (r["pol"], int(r["position"]), float(r["angle"]))
            assert k not in table[r["run"]]
            table[r["run"]][k] = flags(r)
        assert len(table[a]) == 722 and table[a].keys() == table[b].keys()
        for p in POLS:
            assert stats[a, p]["mesh"] == stats[b, p]["mesh"]
        counts = Counter()
        for k, (x, h, r, f) in table[a].items():
            y, j, s, g = table[b][k]
            counts.update(
                dict(
                    weighted=x,
                    tight=y,
                    both=x and y,
                    weighted_only=x and not y,
                    tight_only=y and not x,
                    weighted_hidden=x and h,
                    tight_hidden=y and j,
                    weighted_field_alone=f and not r,
                    tight_field_alone=g and not s,
                )
            )
        for tag, item in (("weighted", a), ("tight", b)):
            assert counts[tag] == sum(int(stats[item, p]["any_miss"]) for p in POLS)
        assert (
            counts["weighted"] + counts["tight"]
            == 2 * counts["both"] + counts["weighted_only"] + counts["tight_only"]
        )
        v = runs[a]
        out.append(
            dict(
                reference=label,
                w=a,
                t=b,
                block=v["block"],
                degree=v["degree"],
                case=v["case"],
                threads=v["threads"],
                freq=v["freq"],
                width=v["width"],
                order=v["order"],
                backend=v["backend"],
                w_calls=modes[0],
                t_calls=modes[1],
                active=all(modes),
                columns=len(table[a]),
                **counts,
                minimum_one_fit=min(counts["weighted"], counts["tight"]),
            )
        )
    return out


def groups(members):
    seen = set()
    groups = [
        ("All matched requests", lambda r: True),
        ("Tiled backend", lambda r: r["backend"] == "cpu_compressed"),
        (
            "H-matrix with at least one inactive path",
            lambda r: r["backend"] == "cpu_hmatrix" and not r["active"],
        ),
        ("Both executed on an H-matrix", lambda r: r["backend"] == "cpu_hmatrix" and r["active"]),
        ("Original six, both budgets", lambda r: r["block"] in ("04-switch", "05-coats")),
        ("Lower-level 361 stress", lambda r: r["width"] == "361"),
    ]
    groups.extend(
        (
            f"P{m}, public H-matrix, both active",
            lambda r, m=m: r["degree"] == str(m)
            and r["backend"] == "cpu_hmatrix"
            and r["active"]
            and r["width"] != "361",
        )
        for m in (1, 2, 3)
    )
    for name, select in groups:
        rows = [r for r in members if select(r)]
        if not rows:
            continue
        seen.update(r["reference"] for r in rows)
        yield dict(
            group=name,
            requests=len(rows),
            w_pass=sum(not r["weighted"] for r in rows),
            t_pass=sum(not r["tight"] for r in rows),
            neither_pass=sum(r["minimum_one_fit"] > 0 for r in rows),
            exchange=sum(r["weighted_only"] > 0 and r["tight_only"] > 0 for r in rows),
            **{
                k: sum(r[k] for r in rows)
                for k in "columns weighted tight both minimum_one_fit weighted_only tight_only weighted_hidden tight_hidden weighted_field_alone tight_field_alone".split()
            },
        )
    assert len(seen) == len(members)


def compute(check=False):
    items = inventory()
    summary = list(groups(items))
    for key, values in (("fit_limits", items), ("fit_limits_summary", summary)):
        if check:
            assert list(read_table(key)) == [{k: str(v) for k, v in r.items()} for r in values]
        else:
            write(key, values)
    if check:
        print(f"Recounted {len(items)} complete two-fit comparisons.")
        return
    lines = [
        "# Limits of automatic fit selection",
        "",
        "[Report](../README.md) · [Method](../METHOD.md) · [All matched requests](../results/fit_limits.csv) · [Group counts](../results/fit_limits_summary.csv)",
        "",
        "Each row below counts complete matched requests for the weighted and tight fits with the support switch enabled. A pass requires all 722 columns to meet all three limits. Active means at least one reduced QR call in each run. Group rows overlap. Repeated thread budgets, angle permutations and confirmation runs contribute separately. Counts describe this deliberately difficult collection and have no population interpretation.",
        "",
        "| Group | Requests | Weighted pass | Tight pass | Neither passes | Losses both ways |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for s in summary:
        lines.append(
            "| "
            + " | ".join(
                str(s[k]) for k in "group requests w_pass t_pass neither_pass exchange".split()
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "Losses both ways means each fit fails at least one column that passes with the other fit on the same input. The following comparison counts failed columns, using one count per incident angle and polarization even when several limits fail. The better whole fit is a hindsight lower bound obtained by taking the smaller total failure count for each request. Shared misses count the intersection of the two sets. No solver selected a fit from the audit and no solutions were combined.",
            "",
            "| Group | Columns | Weighted misses | Tight misses | Better whole fit | Shared misses | Only weighted fails | Only tight fails |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for s in summary:
        lines.append(
            "| "
            + s["group"]
            + " | "
            + " | ".join(
                f"{s[k]:,}"
                for k in "columns weighted tight minimum_one_fit both weighted_only tight_only".split()
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## What internal checks can miss",
            "",
            "All fit calls below passed the product quality gate. Hidden counts are failures of any dense criterion despite both retained residual contributions being within their limits, evaluated with the dense denominators. Field alone means that the dense physical and equilibrated checks both passed. These categories can overlap. The normalized retained terms are an offline calculation distinct from the solver’s row sample.",
            "",
            "| Group | Weighted hidden | Tight hidden | Weighted field alone | Tight field alone |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for s in summary:
        lines.append(
            "| "
            + s["group"]
            + " | "
            + " | ".join(
                f"{s[k]:,}"
                for k in "weighted_hidden tight_hidden weighted_field_alone tight_field_alone".split()
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Requests with at least one failing fit",
            "",
            "| Reference | Degree | Threads | GHz | Weighted misses | Tight misses | Both | Only weighted fails | Only tight fails |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for r in items:
        if r["weighted"] + r["tight"]:
            label = r["reference"]
            lines.append(
                f"| [{label}](../results/columns/{label}.csv.gz) | "
                + " | ".join(
                    str(r[k])
                    for k in "degree threads freq weighted tight both weighted_only tight_only".split()
                )
                + " |"
            )
    save("fit-limits", lines)


if __name__ == "__main__":
    compute()
