"""Train on four and test the fifth at each width, including the reverse splits."""

import csv
from collections import defaultdict

import numpy as np
from score import HERE, METHODS, NAMES, POL, WIDTHS, write


def passes(c):
    return c[0] > 0 and 10 * c[1] >= 9 * c[0]


def evaluate(data, group, hold):
    test = data[hold]
    train = defaultdict(lambda: np.zeros(3, int))
    for name in NAMES:
        if name != hold:
            for key, c in data[name].items():
                train[key] += c
    threshold = None
    if group == "threshold":
        # Lowest passing 5 dB cut pooling all levels at or above it.
        for _, lo in sorted(train):
            if passes(sum(c for (_, k), c in train.items() if k >= lo)):
                threshold = lo
                break
        take = {k for k in test if threshold is not None and k[1] >= threshold}
        build = [c for (_, k), c in train.items() if threshold is not None and k >= threshold]
    else:
        take = {k for k, c in train.items() if passes(c)}
        build = [train[k] for k in take]
    counts = [test[k] for k in take if k in test]
    eligible = [c for c in counts if c[0]]
    n, good, false = sum(counts, np.zeros(3, int))
    n0, g0, _ = sum(build, np.zeros(3, int))
    total = sum(v[0] for v in test.values())
    return {
        "threshold": threshold if threshold is not None else "",
        "build_n": n0,
        "build_good": g0,
        "bins_tested": len(eligible) if group != "threshold" else "",
        "bins_failed": sum(not passes(c) for c in eligible) if group != "threshold" else "",
        "all_n": total,
        "selected": n,
        "good": good,
        "false_up": false,
        "coverage": 100 * n / total,
        "pct": 100 * good / n if n else "",
        "pct_with_false": 100 * good / (n + false) if n + false else "",
    }


def summary(rows):
    index = defaultdict(lambda: defaultdict(dict))
    for r in rows:
        if (
            r["GHz"] == "6"
            and r["skin"] == "bare"
            and r["sample"] in NAMES
            and r["windows"] == "sliding"
            and r["group"] != "all"
        ):
            data = index[r["method"], r["pol"], int(r["width"]), r["group"]]
            data[r["sample"]][r["el"], int(r["start"])] = np.array(
                [int(r["n"]), int(r["good"]), int(r["false_up"])]
            )
    for hold in reversed(NAMES):
        for method in METHODS:
            for pol in POL:
                for width in WIDTHS:
                    for group in ("angle", "level", "threshold"):
                        data = index[method, pol, width, "angle" if group == "angle" else "level"]
                        yield dict(
                            hold=hold,
                            method=method,
                            pol=pol,
                            width=width,
                            rule=group,
                            **evaluate(data, group, hold),
                        )


if __name__ == "__main__":
    with (HERE / "scores.csv").open() as f:
        write("transfer.csv", list(summary(csv.DictReader(f))))
