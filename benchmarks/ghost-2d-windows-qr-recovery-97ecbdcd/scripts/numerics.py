"""Generate an arm-by-arm table from compact accuracy rows. Pure standard library."""

from collections import defaultdict
from tables import OUT, read_table


def num(x):
    return f"{float(x):.4g}"


def main():
    by_run = defaultdict(dict)
    for r in read_table("accuracy"):
        by_run[r["run"]][r["pol"]] = r
    selection = defaultdict(list)
    for r in read_table("scope_members"):
        selection[r["scope"]].append(r["run"])
    channels = [name for name in by_run if "-R" in name]
    lines = [
        "# Windows numerical comparisons",
        "",
        "Each failure count has a denominator of 361 angles per polarization. Each B, Q and R cell gives **physical / equilibrated / field** misses. A dash means that arm was not measured at this exact setting. The last three columns give R’s peak values. **Pass** means the native and dense gates and all three independent limits passed on this polarization. A complete request needs both polarizations. Diagnostic rows were rejected by the strict condition guard. They cannot pass.",
        "",
        "Run keys identify the R capture. Substitute B for the baseline and Q for Phase 4. The s, w and t suffixes mean standard, weighted and tight. D means direct RHS. H is cpu_hmatrix and T is cpu_compressed. A fit label on T has no effect. N is the unknown count. Use [accuracy.csv](accuracy.csv) for individual masks, maxima and the split into retained and operator errors. [All triples](triples.csv) include the reduced and sensitivity requests. [Catalogue](CATALOGUE.md) lists the other Phase 4 labels.",
        "",
    ]

    def table(title, detail, choices):
        if not choices:
            return
        lines.extend(
            [
                "## " + title,
                "",
                detail,
                "",
                "| Run | N | Path | Pol | B | Q | R | R physical | R equilibrated | R field | R verdict |",
                "|---|---:|:---:|:---:|---:|---:|---:|---:|---:|---:|---|",
            ]
        )
        for candidate in choices:
            for pol in ("VV", "HH"):
                v = by_run[candidate][pol]
                assert int(v["columns"]) == 361
                path = {"cpu_hmatrix": "H", "cpu_compressed": "T"}[v["backend"]]
                data = [candidate, v["n"], path, pol]
                for arm in "BQR":
                    name = candidate.replace("-R", "-" + arm)
                    if name not in by_run:
                        data.append("—")
                        continue
                    x = by_run[name][pol]
                    assert all(
                        x[k] == v[k]
                        for k in (
                            "mesh",
                            "lu",
                            "mode",
                            "rhs",
                            "threads",
                            "width",
                            "freq",
                            "backend",
                            "columns",
                        )
                    )
                    data.append(
                        "/".join(
                            x[k + "_miss"]
                            for k in ("physical", "equilibrated", "field")
                        )
                    )
                data.extend(num(v[k]) for k in ("physical", "equilibrated", "field"))
                data.append(
                    "Rejected"
                    if v["diagnostic"] == "True"
                    else ("Pass" if v["accepted"] == "True" else "Fail")
                )
                lines.append("| " + " | ".join(data) + " |")
        lines.append("")

    table(
        "coatLarge P1",
        "1 GHz, width 256, one and four threads. Includes the direct RHS captures.",
        sorted(n for n in channels if n.startswith("primary")),
    )
    table(
        "Five Linux examples",
        "One and four threads. The 0.5 GHz half cases use width 128. Tiled uses the actual compressed tile backend. The εᵣ 400 rows are diagnostic.",
        selection["anchors including diagnostic"],
    )
    table(
        "Other fits on the Linux inputs",
        "The standard H-matrix controls and the nominal weighted tile control use the same inputs.",
        sorted(
            n
            for n in channels
            if n.startswith(("half", "nested", "tiled"))
            and n not in selection["anchors including diagnostic"]
        ),
    )
    table(
        "Direct solves on the Linux inputs",
        "Angular compression disabled. The new retained checks still apply.",
        sorted(n for n in channels if n.startswith("off")),
    )
    priority = {name.split("-")[0] for name in selection["priority"]}
    table(
        "Priority coatings",
        "The numeric key is the earliest shared F label. All captured fits on those seven full requests are included. F020–023 share full020. F053–055 and F093–098 share full053 and full093 respectively.",
        sorted(n for n in channels if n.split("-")[0] in priority),
    )
    table(
        "Body, coating and tile controls",
        "The 472- and 832-unknown cases route to tiles. The larger 1,216-unknown control routes to H-matrix. Names starting with tiles use a forced tile control.",
        selection["controls"],
    )
    table(
        "Larger forced-tile requests",
        "Four threads. Automatic and available direct results on the same grids.",
        sorted(n for n in channels if n.startswith("wide")),
    )
    table(
        "Airfoil",
        "Step frequency in GHz follows app. The four-thread dense solve for that frequency serves both thread budgets after checking identical RHS and mesh.",
        sorted(
            selection["airfoil"],
            key=lambda name: (
                int(by_run[name]["VV"]["threads"]),
                name[-1],
                float(by_run[name]["VV"]["freq"]),
            ),
        ),
    )
    target = OUT / "NUMERICS.md"
    target.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(
        "Wrote",
        sum(s.startswith("| ") and not s.startswith("| Run") for s in lines),
        "polarization comparisons",
    )


if __name__ == "__main__":
    main()
