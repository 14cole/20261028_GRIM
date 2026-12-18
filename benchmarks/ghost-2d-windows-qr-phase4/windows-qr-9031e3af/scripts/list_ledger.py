"""Aggregate retained bytes and matched storage-route changes across both channels."""

from collections import defaultdict

from rollup import save
from tables import OUT, read_table, write

MIB = 2**20


def ledger(create=False):
    root = OUT / "interaction_lists"
    operators = defaultdict(list)
    for v in read_table("storage", root):
        operators[v["run"]].append(v)
    changes = list(read_table("changes", root))
    table = []
    for k in [*(f"air{i}t4" for i in range(1, 11)), "switch1", "switch4"]:
        before = operators[k + "-s-qr"]
        for v in ("t", "w") if k.startswith("switch") else ("w",):
            alt = v + "-qr"
            after = operators[k + "-" + alt]
            assert len(before) == len(after) == 2
            z = [a for a in changes if a["key"] == k and a["alternative"] == alt]
            assert z
            row = dict(key=k, baseline="s-qr", alternative=alt)
            for metric in (
                "all_lists",
                "dense",
                "direct_svd",
                "near_only",
                "dense_far",
                "compressed_far",
                "other",
                "total",
                "far_coefficients",
            ):
                u, b = [sum(int(i[metric]) for i in x) for x in (before, after)]
                if metric == "far_coefficients":
                    assert all(t[0][metric] == t[1][metric] for t in (before, after))
                    u //= 2
                    b //= 2
                row.update({metric + "_A": u, metric + "_B": b, metric + "_delta": b - u})
            assert (
                row["all_lists_delta"] == 0 and row["near_only_delta"] == 0 and row["other_delta"] == 0
            )
            assert sum(int(a["delta_bytes"]) for a in z) == row["total_delta"]
            tocap = [a for a in z if a["before"] != "direct_cap" and a["after"] == "direct_cap"]
            fromcap = [a for a in z if a["before"] == "direct_cap" and a["after"] != "direct_cap"]
            row.update(
                new_exact=sum(int(i["blocks"]) for i in tocap),
                new_exact_bytes=sum(int(i["delta_bytes"]) for i in tocap),
                left_exact=sum(int(i["blocks"]) for i in fromcap),
                left_exact_bytes=sum(int(i["delta_bytes"]) for i in fromcap),
            )
            table.append(row)
    if create:
        write("ledger", table, root)
    assert [{k: str(v) for k, v in r.items()} for r in table] == list(read_table("ledger", root))
    if not create:
        return
    lines = [
        "# Memory cost of changes in far interactions",
        "",
        "[Analysis](../STORAGE.md) · [Bytes and request counts](../results/interaction_lists/ledger.csv) · [Rank calibration](../results/interaction_lists/levels.csv) · [Individual blocks](../results/interaction_lists/waves.csv.gz) · [Paired changes](../results/interaction_lists/changes.csv)",
        "",
        "Every comparison fixes support QR and starts with the standard fit. Airfoil labels give GHz and thread count. Switch1 and switch4 use the original large coating at the two budgets. The table adds storage across both polarizations and counts shared geometry requests once. Memory is in MiB. All captures reproduce the corresponding solution and field hashes.",
        "",
        "Exact counts include all dense far lists. The cap column counts blocks changing to exact storage because a directly evaluated list exceeded the local SVD size cap. The adjacent change column is the net storage change for those blocks only. A block that stays dense in both fits contributes zero there. Changes in rank and other route changes explain the rest. The final column counts only the requests attributed to far lists.",
        "",
        "| Input | Fit B | Far lists | Dense A → B | New via cap | Change via cap | Dense change | Factored change | Operator A → B | Total change | Far requests change |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for v in table:
        lines.append(
            f"| {v['key']} | {v['alternative']} | {v['all_lists_A']} | {v['dense_A']} → {v['dense_B']} | {v['new_exact']} | {v['new_exact_bytes'] / MIB:+.2f} | {v['dense_far_delta'] / MIB:+.2f} | {v['compressed_far_delta'] / MIB:+.2f} | {v['total_A'] / MIB:.2f} → {v['total_B'] / MIB:.2f} | {v['total_delta'] / MIB:+.2f} | {v['far_coefficients_delta']:+,} |"
        )
    save("list-storage", lines)
    print(len(table), "storage contrasts checked.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    ledger(True)
