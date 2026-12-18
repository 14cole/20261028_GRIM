"""Controlled full-matrix repeats after the six P3 mesh-specific findings."""

from collections import defaultdict

from rollup import save
from tables import OUT, read_table, write
from verify import GATES, unique

GRIDS = (44, 50, 51, 54, 55, 56)
VARIANTS = [f + "-" + x for x in ("off", "auto", "qr") for f in ("s", "t", "w")]


def compare():
    runs = {k[0]: v for k, v in unique("runs", "run", OUT).items()}
    batches = defaultdict(list)
    for r in read_table("batches"):
        if runs[r["run"]]["block"] in ("33-coarsen", "39-fine", "41-boundary"):
            batches[r["run"]].append(r)
    acc = unique("accuracy", "run pol", OUT)
    results = []
    replays = []
    for count in GRIDS:
        for threads in (1, 4):
            key = f"limit{count}t{threads}"
            label = key + "-lu"
            info = runs[label]
            assert (info["case"], info["degree"], info["order"], info["width"]) == (
                f"coatHighN{count}",
                "3",
                "grid",
                "256",
            )
            assert info["block"] == "41-boundary" and int(info["threads"]) == threads
            result = dict(key=key, count=count, threads=threads, dofs=info["dofs"], reference=label)
            bad = defaultdict(set)
            total = defaultdict(int)
            for r in read_table("columns/" + label):
                current = runs[r["run"]]
                v = current["variant"]
                assert v in VARIANTS and current["backend"] == "cpu_hmatrix"
                assert r["angle"] == str(int(r["position"]))
                total[v] += 1
                for g, limit in GATES.items():
                    if float(r[g]) > limit:
                        bad[v, g].add((r["pol"], r["angle"]))
                        bad[v, "any"].add((r["pol"], r["angle"]))
            for v in VARIANTS:
                sub = key + "-" + v
                entry = runs[sub]
                assert entry["input"] == info["input"] and entry["snapshot"] == info["snapshot"]
                assert total[v] == 722
                for metric in [*GATES, "any"]:
                    failures = len(bad[v, metric])
                    assert failures == sum(int(acc[sub, p][metric + "_miss"]) for p in ("VV", "HH"))
                    result[v + "_" + metric] = failures
                if v.endswith("qr"):
                    assert int(entry["support_qr_attempts"]) > 0
                    other = v[:-2] + "auto"
                    result[v + "_new"] = len(bad[v, "any"] - bad[other, "any"])
                    result[v + "_cleared"] = len(bad[other, "any"] - bad[v, "any"])
            result["combined_new"] = len(bad["w-qr", "any"] - bad["s-auto", "any"])
            result["both_fits"] = len(bad["w-qr", "any"] & bad["t-qr", "any"])
            result["better_total"] = min(result["w-qr_any"], result["t-qr_any"])
            results.append(result)
            if threads == 1 and count != 56:
                continue
            prior = f"again56t{threads}" if count == 56 else f"coatHighN{count}P3"
            for v in ["lu", *VARIANTS]:
                a, b = prior + "-" + v, key + "-" + v
                if a not in runs:
                    continue
                x, y = runs[a], runs[b]
                assert all(
                    x[j] == y[j]
                    for j in ("input", "snapshot", "backend", "dofs", "threads", "variant", "order")
                )
                rec = dict(original=a, repeat=b, fields=x["field"] == y["field"])
                assert len(batches[a]) == len(batches[b]) == 4
                for col in ("mesh", "rhs", "solution", "retained_r"):
                    rec[col] = (
                        sum(
                            i[col] == j[col] and i["pol"] == j["pol"] and i["start"] == j["start"]
                            for i, j in zip(batches[a], batches[b], strict=True)
                        )
                        if col != "retained_r" or v != "lu"
                        else ""
                    )
                assert rec["mesh"] == rec["rhs"] == 4
                replays.append(rec)
    return results, replays


def evaluate(emit=False):
    x, y = compare()
    for name, values in [("boundary", x), ("boundary_repeat", y)]:
        if emit:
            write(name, values)
        else:
            for new, original in zip(values, read_table(name), strict=True):
                assert {k: str(v) for k, v in new.items()} == original
    same = sum(t["fields"] and t["solution"] == 4 for t in y)
    print(
        len(x), "boundary comparisons.", same, "of", len(y), "repeated field and solution hashes match."
    )
    if emit:
        doc = [
            "# Repeating the six smaller coating cases",
            "",
            "[Interpretation](../COUNTEREXAMPLES.md) · [Per-gate counts](../results/boundary.csv) · [Fingerprints](../results/boundary_repeat.csv) · [All grids](p3-grid.md)",
            "",
            "Six subdivision counts were selected after finding failures in the first scan. Each repeat uses a fresh standard-potential P3 mesh and material snapshot, 1 GHz, batches of 256 and 105 and a new independent dense LU. Each triplet is in **standard / tight / weighted** order and counts columns exceeding any limit out of 722. All comparison factors are H-matrices. Both polarizations contribute. Each grid links all nine runs and individual angles.",
            "",
            "| Per side | Threads | Unknowns | Off | Ordinary | Support | Weighted QR new / cleared | Tight QR new / cleared | New vs standard ordinary using weighted support |",
            "|---:|---:|---:|---|---|---|---:|---:|---:|",
        ]
        for r in x:
            fits = " | ".join(
                " / ".join(str(r[f + "-" + route + "_any"]) for f in "stw")
                for route in ("off", "auto", "qr")
            )
            changes = " | ".join(f"{r[f + '-qr_new']} / {r[f + '-qr_cleared']}" for f in "wt")
            doc.append(
                f"| [{r['count']}](../results/columns/{r['reference']}.csv.gz) | {r['threads']} | {int(r['dofs']):,} | {fits} | {changes} | {r['combined_new']} |"
            )
        doc.extend(
            [
                "",
                "New and cleared compare matching angle and polarization positions. The QR columns hold the operator fit fixed. The last column changes both the operator fit and QR. A control that already misses every column cannot acquire another failed column, even if individual errors get worse.",
                "",
                f"The earlier scan supplied {len(y)} matching reference or candidate runs. Of these, {same} match all four solution batches and the full field digest at the original budget. Different budgets have their own independently assembled reference. These are intentionally difficult neighboring grids. Their miss counts are unsuitable for estimating the prevalence of failures on unrelated targets.",
            ]
        )
        save("boundary", doc)


if __name__ == "__main__":
    evaluate(True)
