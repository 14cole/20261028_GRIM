"""Plot-free comparison of contour counts. Read the complete angle tables only."""

from collections import defaultdict

from rollup import fmt, save
from tables import read_table, write


def grid():
    groups = defaultdict(dict)
    for r in read_table("audit_summary"):
        if r["block"] in ("33-coarsen", "39-fine", "41-boundary") or r["key"] in (
            "coatHighP3",
            "coatSkewP3",
            "coatHighP3t1",
            "coatSkewP3t1",
        ):
            groups[r["key"]][r["variant"]] = r
    moves = defaultdict(int)
    for r in read_table("transitions"):
        if r["key"] in groups and r["contrast"] in ("wQR", "wRhs"):
            for metric in ("physical", "equilibrated", "field", "any"):
                for direction in ("new", "cleared"):
                    moves[r["key"], r["contrast"], metric + "_" + direction] += int(
                        r[metric + "_" + direction]
                    )
    rows = []
    for key, items in groups.items():
        if "w-qr" not in items:
            continue
        w, t = items["w-qr"], items["t-qr"]
        assert w["degree"] == t["degree"] == "3" and float(w["freq"]) == 1 and w["lu"] == t["lu"]
        family = "coatHigh" if w["case"].startswith("coatHigh") else "coatSkew"
        assert w["case"].startswith(family)
        n = w["case"][len(family) :]
        count = int(n[1:]) if n else 120
        r = dict(
            key=key,
            lu=w["lu"],
            family=family,
            per_side=count,
            dofs=int(w["dofs"]),
            threads=int(w["threads"]),
            backend=w["backend"],
            active=w["support_qr_attempts"],
        )
        for method in ("w-off", "w-auto", "w-qr", "t-qr", "t-auto", "t-off"):
            if method not in items:
                continue
            for k in (
                "any_miss",
                "physical_miss",
                "equilibrated_miss",
                "field_miss",
                "field",
                "equilibrated",
                "physical",
            ):
                r[method + "_" + k] = items[method][k]
        for label, side in (("wQR", "w-auto"), ("wRhs", "w-off")):
            if side not in items:
                continue
            for metric in ("physical", "equilibrated", "field", "any"):
                for suffix in ("new", "cleared"):
                    r[label + "_" + metric + "_" + suffix] = moves[key, label, metric + "_" + suffix]
                assert (
                    int(w[metric + "_miss"])
                    == int(items[side][metric + "_miss"])
                    + r[label + "_" + metric + "_new"]
                    - r[label + "_" + metric + "_cleared"]
                )
        rows.append(r)
    rows.sort(key=lambda r: (r["family"], r["per_side"], -r["threads"], r["key"]))
    write("p3_grid", rows)
    doc = [
        "# P3 mesh sensitivity at 1 GHz",
        "",
        "[Findings](../COUNTEREXAMPLES.md) · [All gates, peaks and changes](../results/p3_grid.csv) · [Exact failed columns](../results/transitions.csv.gz) · [Smaller witnesses](witnesses.md)",
        "",
        "Both contours receive the same requested count. Panel generation determines the final unknown count. Each row includes VV and HH with the full 256 + 105 split. Counts use the union of P, E and F failures, once per column. W and T denote weighted and tight. New and cleared compare weighted support against weighted ordinary, using exact column membership at identical positions. The last two columns give peak normalized field discrepancies. Links go to the full comparisons. Dashes indicate an untested combination.",
        "",
        "The tile path cannot establish an H-matrix fitting effect. The QR column counts only the support reductions on the weighted run. Each row is an independent observation. Slightly changing the input can change both matrix approximation and discretization.",
        "",
    ]
    for family in ("coatHigh", "coatSkew"):
        doc.extend(
            [
                "## " + family,
                "",
                "| Count | Unknowns | Threads | Factor | QR calls | W off | W auto | W support | T support | New | Cleared | W peak F | T peak F |",
                "|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
            ]
        )
        for r in rows:
            if r["family"] != family:
                continue
            op = {"cpu_hmatrix": "H", "cpu_compressed": "Tile"}[r["backend"]]
            v = [
                r.get(k, "—")
                for k in (
                    "w-off_any_miss",
                    "w-auto_any_miss",
                    "w-qr_any_miss",
                    "t-qr_any_miss",
                    "wQR_any_new",
                    "wQR_any_cleared",
                )
            ]
            doc.append(
                f"| [{r['per_side']}](../results/columns/{r['lu']}.csv.gz) | {r['dofs']:,} | {r['threads']} | {op} | {r['active']} | "
                + " | ".join(map(str, v))
                + f" | {fmt(r['w-qr_field'], 4)} | {fmt(r['t-qr_field'], 4)} |"
            )
        doc.append("")
    save("p3-grid", doc)
    print(len(rows), "P3 comparisons")


if __name__ == "__main__":
    grid()
