"""Deduplicate overlapping regression labels. Emit auditable scope and group tables."""

from collections import defaultdict
from tables import write, read_table, OUT


def markdown(names, rows):
    def fmt(x):
        return "| " + " | ".join(map(str, x)) + " |"

    return (
        "\n".join([fmt(names), fmt(["---"] * len(names)), *(fmt(x) for x in rows)])
        + "\n"
    )


def coverage(groups):
    data = []
    for request in ("full", "shortest", "active"):
        for category in ("all", "priority", "over limit", "new vs ordinary"):
            sample = [
                g
                for g in groups
                if g["request"] == request
                and (
                    category == "all"
                    or (category == "priority" and g["priority"] == "True")
                    or g["classification"] == category
                )
            ]
            if not sample:
                continue
            x = dict(
                request=request,
                category=category,
                labels=len(sample),
                requests=len({g["key"] for g in sample}),
                fits=len({(g["key"], g["fit"]) for g in sample}),
            )
            for name in ("Q_hash_equal", "Q_mask_equal"):
                x[name] = sum(g[name] == "True" for g in sample)
            for arm in ("Q", "R"):

                def overlap(g):
                    return int(g[arm + "_reproduced"])

                x[arm + "_any"] = sum(overlap(g) > 0 for g in sample)
                x[arm + "_equal_count"] = sum(
                    overlap(g) == int(g["historical_reproduced"]) for g in sample
                )
                x[arm + "_absent"] = [g["id"] for g in sample if overlap(g) == 0]
                x[arm + "_changed"] = [
                    g["id"]
                    for g in sample
                    if overlap(g) != int(g["historical_reproduced"])
                ]
            x["R_mask_equal_Q"] = sum(g["R_mask"] == g["Q_mask"] for g in sample)
            data.append(x)
    return data


def summarize(groups):
    selected = defaultdict(set)
    for g in groups:
        if g["request"] == "full":
            f = (g["key"], g["fit"])
            selected["archive"].add(f)
            if g["priority"] == "True":
                selected["priority"].add(f)
    triples = list(read_table("triples"))
    lookup = {(x["key"], x["mode"][0]): x for x in triples if x["rhs"] == "auto"}
    assert len(lookup) == sum(x["rhs"] == "auto" for x in triples)
    labels = {x["run"]: x for x in read_table("runs")}
    for k, m in lookup:
        r = labels[k + "-R" + m]
        n = r["phase"][:2]
        if n in ("01", "07", "11", "15"):
            scope = {
                "01": "primary",
                "07": "controls",
                "11": "airfoil",
                "15": "large tiles",
            }[n]
            selected[scope].add((k, m))
        elif n in ("02", "04"):
            if (
                m == "w"
                and not k.startswith("tiled")
                or m == "s"
                and k.startswith("tiled")
            ):
                selected["anchors including diagnostic"].add((k, m))
                if n != "04":
                    selected["eligible anchors"].add((k, m))
            if m == "s" and not k.startswith("tiled") and n == "02":
                selected["other standard H anchors"].add((k, m))
    events = defaultdict(list)
    for r in read_table("transitions"):
        k = r["candidate"]
        code = r["control"].rsplit("-", 1)[1]
        if code[0] in "BQ" and len(code) == 2:
            events[k, code[0]].append(r)
    counts = []
    cohorts = []
    for scope, keys in sorted(selected.items()):
        buckets = defaultdict(list)
        for key, mode in sorted(keys):
            row = lookup[key, mode]
            label = key + "-R" + mode
            cohorts.append(
                dict(scope=scope, key=key, fit=mode, threads=row["threads"], run=label)
            )
            for t in (row["threads"], "both"):
                for fit in ("all", mode):
                    buckets[t, fit].append((label, row))
        for (t, fit), block in sorted(buckets.items()):
            report = dict(
                scope=scope,
                threads=t,
                fit=fit,
                configs=len(block),
                columns=sum(int(x["columns"]) for k, x in block),
            )
            for arm in "BQR":
                for k in (
                    "physical_miss",
                    "equilibrated_miss",
                    "numerical_miss",
                    "field_miss",
                    "any_miss",
                    "fallback_columns",
                    "retained_corrected_columns",
                ):
                    report[arm + "_" + k] = sum(
                        int(x[arm + "_" + k] or 0) for label, x in block
                    )
                for k in ("accepted", "gate"):
                    report[arm + "_" + k] = sum(
                        x[arm + "_" + k] == "True" for label, x in block
                    )
            for control in "BQ":
                ev = [r for label, x in block for r in events[label, control]]
                assert len(ev) == 2 * len(block), (scope, t, fit, len(ev), len(block))
                assert sum(int(r["columns"]) for r in ev) == report["columns"]
                stem = "R_vs_" + control + "_"
                for k in (
                    "introduced",
                    "resolved",
                    "physical_added",
                    "physical_resolved",
                    "equilibrated_added",
                    "equilibrated_resolved",
                    "field_added",
                    "field_resolved",
                ):
                    report[stem + k] = sum(int(r[k]) for r in ev)
                assert (
                    report["R_any_miss"] - report[control + "_any_miss"]
                    == report[stem + "introduced"] - report[stem + "resolved"]
                )
                report[stem + "same_solution"] = sum(
                    x["R_same_solution_" + control] == "True" for label, x in block
                )
                report[stem + "same_field"] = sum(
                    x["R_same_field_" + control] == "True" for label, x in block
                )
                for a, b, kind in ((control, "R", "lost"), ("R", control, "gained")):
                    report[stem + kind] = [
                        label
                        for label, x in block
                        if x[a + "_accepted"] == "True" and x[b + "_accepted"] != "True"
                    ]
            counts.append(report)
    write("scope_members", cohorts)
    return counts


def group_report(groups, counts):
    index = {(g["id"], g["request"]): g for g in groups}
    text = [
        "# Earlier Windows failure catalogue",
        "",
        "The 136 Phase 4 labels can share a source mesh, solve and angle. A row counts one channel and one metric. See [failure_groups.csv](failure_groups.csv) for all masks and [scope_members.csv](scope_members.csv) for the unique configurations in each summary. The [interactive review](../REVIEW.html) displays full requests. The [original configurations](../requests.json) retain the reduced examples.",
        "",
        "## Replication by label",
        "",
        "Full requests have 361 angles. Shortest requests preserve the earlier short grid. Active requests also need an accepted support-reduced QR proposal at a failed angle. A field reproduction must fail with both the short and full channel peak. A regression must fail at an original target angle that still passes on B under both normalizations. The Q and R columns count labels with at least one qualifying angle. Mask match compares the requested metric at every returned angle. The field hash spans both polarizations, so hashes can differ despite matching masks.",
        "",
        markdown(
            [
                "Request",
                "Scope",
                "Labels",
                "Keys",
                "Key × fit",
                "Q",
                "R",
                "Q hash vs archive",
                "Q mask vs archive",
                "R mask vs Q",
            ],
            [
                [
                    r[k]
                    for k in [
                        "request",
                        "category",
                        "labels",
                        "requests",
                        "fits",
                        "Q_any",
                        "R_any",
                        "Q_hash_equal",
                        "Q_mask_equal",
                        "R_mask_equal_Q",
                    ]
                ]
                for r in counts
            ],
        ),
        "## Full requests",
        "",
        "P and E denote physical and equilibrated backward error. F denotes complex field. S, T and W denote standard, tight and weighted. A plus sign marks a regression relative to B. B, Q and R show total channel misses for that metric. Introduced and resolved compare R with B on all 361 angles. The retained count covers only the original target angles meeting the classification on R. Totals across rows would double-count shared failures.",
        "",
    ]
    for priority, title in (
        ("True", "Priority set"),
        ("False", "Additional archived cases"),
    ):
        table = []
        for group, req in sorted(index):
            g = index[group, req]
            if req != "full" or g["priority"] != priority:
                continue
            code = dict(physical="P", equilibrated="E", field="F")[g["metric"]]
            if g["classification"] == "new vs ordinary":
                code += "+"
            tag = f"{g['fit'].upper()} {g['pol']} {code}"
            table.append(
                [
                    group,
                    g["case"],
                    f"{float(g['freq']):g} / P{g['degree']} / {g['threads']}T",
                    tag,
                    g["B_miss"],
                    g["Q_miss"],
                    g["R_miss"],
                    g["R_vs_B_new"],
                    g["R_vs_B_fixed"],
                    g["R_reproduced"],
                    f"{float(g['R_peak']):.5g} @ {g['R_at']}°",
                ]
            )
        if table:
            text.extend(
                [
                    "### " + title,
                    "",
                    markdown(
                        [
                            "ID",
                            "Input",
                            "GHz / order / threads",
                            "Test",
                            "B",
                            "Q",
                            "R",
                            "New",
                            "Cleared",
                            "Retained",
                            "R peak",
                        ],
                        table,
                    ),
                ]
            )
    grid = []
    for group, req in sorted(index):
        if req != "full" or index[group, req]["priority"] != "True":
            continue
        for kind in ("shortest", "active"):
            r = index.get((group, kind))
            if r is None:
                continue
            first, n = int(r["start"]), int(r["count"])
            grid.append(
                [
                    group,
                    kind,
                    str(first) if n == 1 else f"{first}…{first + n - 1}",
                    r["width"],
                    r["R_narrowed_angles"],
                    r["Q_reproduced"],
                    r["R_reproduced"],
                    r["R_reproduced_mask"] or "—",
                ]
            )
    if grid:
        text.extend(
            [
                "## Priority reductions",
                "",
                "Narrowed counts angles on accepted R batches where the QR input omitted at least one zero row. Q and R count qualifying target angles.",
                "",
                markdown(
                    [
                        "ID",
                        "Request",
                        "Angles (°)",
                        "Batch",
                        "Narrowed",
                        "Q",
                        "R",
                        "R overlap (°)",
                    ],
                    grid,
                ),
            ]
        )
    (OUT / "CATALOGUE.md").write_text("\n".join(text), encoding="utf8", newline="\n")


if __name__ == "__main__":
    g = list(read_table("failure_groups"))
    c = coverage(g)
    write("replication", c)
    group_report(g, c)
    data = summarize(g)
    write("scope_comparisons", data)
    print(len(g), "claims", len(data), "cohort summaries")
