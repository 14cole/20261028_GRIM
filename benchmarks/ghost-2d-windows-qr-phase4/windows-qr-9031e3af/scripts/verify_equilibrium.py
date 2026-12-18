"""Check the short 237-degree E screen against the retained per-row quantities."""

from collections import defaultdict
from math import fsum

from tables import OUT, read_table, write
from verify import GATES, close, recheck, unique


def verify(emit=False):
    predictions = unique("tests/e_screen", "key start width", OUT)
    vectors = defaultdict(list)
    for row in read_table("tests/e_terms"):
        vectors[row["key"]].append(row)
    assert set(vectors) == {"limit54t1", "limit54t4"}
    all_runs = unique("runs", "run", OUT)
    output = []
    for key, rows in sorted(vectors.items()):
        assert len(rows) == int(all_runs[key + "-lu",]["dofs"])
        selected = [v for (k, _, _), v in predictions.items() if key == k and v["state"] == "screened"]
        best = min(selected, key=lambda v: float(v["estimate"]))
        rr = []
        change = []
        for i, r in enumerate(rows):
            assert i == int(r["row"])
            weight = float(r["scale"])
            assert weight > 0
            total = recheck(complex(float(r["direct_re"]), float(r["direct_im"])))
            defect = recheck(complex(float(r["defect_re"]), float(r["defect_im"])))
            rr.append(abs(total) / weight)
            change.append(abs(total - defect) / weight)
        for x, m in ((rr, "direct"), (change, "estimate")):
            close(fsum(x) / float(best["denominator"]), best[m])

        def read_e(prefix, folder):
            return {
                r["run"]: float(r["equilibrated"])
                for r in read_table("columns/" + prefix + "-lu", folder)
                if r["angle"] == "237" and r["pol"] == "HH"
            }

        full = read_e(key, OUT)
        close(full[key + "-t-off"], best["direct"])
        group = f"escan{key}a{best['start']}w{best['width']}"
        short = read_e(group, OUT / "subsets")
        original = short[group + "-t-auto"]
        support = short[group + "-t-qr"]
        limit = GATES["equilibrated"]
        output.append(
            dict(
                key=key,
                short=group,
                count=len(selected),
                start=best["start"],
                width=best["width"],
                angle=237,
                direct=best["direct"],
                estimate=best["estimate"],
                full_before=full[key + "-t-auto"],
                full_after=full[key + "-t-qr"],
                actual=original,
                support=support,
                confirmed=int(original <= limit < support),
                gap=abs(original - float(best["estimate"])),
            )
        )
    if emit:
        write("tests/e_trials", output)
    else:
        for new, old in zip(output, read_table("tests/e_trials"), strict=True):
            assert {k: str(v) for k, v in new.items()} == old
    print(
        "Verified",
        len(output),
        "E estimates.",
        sum(v["confirmed"] for v in output),
        "reproduced the original crossing.",
    )


if __name__ == "__main__":
    verify(True)
