"""Audit floor, integration, grouping and bin decisions without rounded CSV percentages."""

import csv
from collections import Counter

import numpy as np
from score import DATA, HERE, NAMES, WIDTHS, db, files, power, sectors, stats


def check():
    ramp = np.arange(181, dtype=float)
    for width in WIDTHS:
        for fixed in (True, False):
            p, mid = sectors(ramp, width, fixed)
            np.testing.assert_allclose(p, mid)
            assert len(p) == (180 // width if fixed and width else 181 - width)
    examples = stats(np.array([-43, -36, -38]), np.array([-40, -40, -41]))
    assert (examples["n"], examples["good"], examples["false_up"], examples["down"]) == (2, 1, 1, 1)
    assert stats(np.arange(10) / 3, np.zeros(10))["passes"] == 1
    assert stats(np.arange(11) / 3, np.zeros(11))["passes"] == 1
    assert stats(np.arange(12) / 3, np.zeros(12))["passes"] == 0
    with (HERE / "scores.csv").open() as f:
        rows = list(csv.DictReader(f))
    with (HERE / "fixed.csv").open() as f:
        rows.extend(csv.DictReader(f))
    with (HERE / "verdicts.csv").open() as f:
        verdicts = list(csv.DictReader(f))
    totals = {}
    for r in rows:
        k = tuple(r[c] for c in ["GHz", "skin", "method", "pol", "sample", "windows", "width"])
        n, g = int(r["n"]), int(r["good"])
        assert (r["passes"] == "1") == (n > 0 and 10 * g >= 9 * n)
        for c in ["total", "good", "n", "false_up", "down"]:
            totals.setdefault((k, c), Counter())[r["group"]] += int(r[c])
    for (key, c), q in totals.items():
        assert q["angle"] == q["level"] == q["all"], (key, c, q)
        if key[4] == "build":
            assert q["all"] == sum(
                v["all"]
                for (k, h), v in totals.items()
                if c == h and k[4] in NAMES[:4] and key[:4] + key[5:] == k[:4] + k[5:]
            )
    index = {
        (
            r["GHz"],
            r["skin"],
            r["method"],
            r["pol"],
            r["group"],
            r["el"],
            r["start"],
            r["sample"],
            r["width"],
        ): r
        for r in rows
        if r["windows"] == "sliding"
    }
    for v in verdicts:
        for sample in ("build", "seven"):
            key = tuple(v[k] for k in ("GHz", "skin", "method", "pol", "group", "el", "start")) + (
                sample,
            )
            picks = [index.get(key + (str(w),), {}) for w in WIDTHS]
            v0 = next(
                (r["width"] if r["width"] != "0" else "single" for r in picks if r.get("passes") == "1"),
                None,
            )
            assert v[sample] == (v0 or ("neither" if any(int(r.get("n", 0)) for r in picks) else ""))
    for r in rows:
        if r["sample"] == "build" or r["group"] != "all" or r["windows"] != "sliding":
            continue
        p = files(r["sample"], int(r["GHz"]), r["skin"])
        w, pol = int(r["width"]), int(r["pol"] == "HH")

        def integrate(path, w=w, pol=pol):
            t = power(path)[:, :, pol]
            if not w:
                return db(t)
            return db(
                np.stack([np.trapezoid(t[:, i : i + w + 1], axis=-1) / w for i in range(181 - w)], 1)
            )

        ref, est = integrate(p[0]), integrate(p[1 + (r["method"] == "G")])
        assert int(r["good"]) == np.sum((ref >= -40) & (np.abs(est - ref) <= 3))
    # Compare the local full-wave trial for the rocket to the finer reference.
    x = db(power(DATA / "rocket_check.npz"))
    y = db(power(files("codex", 10, "bare")[0]))
    print("Rocket at 10 GHz", stats(x.ravel(), y.ravel()), "peak", abs(x - y)[y >= -40].max())
    # The independent solver writes tail first. The stored copy is already reversed.
    y = db(power(files("seven", 6, "bare")[0]))
    x = db(power(DATA / "independent.npz"))
    print(
        "Independent vs seven",
        stats(x.ravel(), y.ravel()),
        "inside 1 dB",
        np.sum((abs(x - y) <= 1) & (y >= -40)),
        "peak",
        abs(x - y)[y >= -40].max(),
        "peak over -20",
        abs(x - y)[y >= -20].max(),
    )
    for m in ("P", "G"):
        for j, p in enumerate(("VV", "HH")):
            y = power(DATA / "independent.npz")[:, :, j]
            x = power(files("seven", 6, "bare")[("P", "G").index(m) + 1])[:, :, j]
            for v in verdicts:
                if (
                    v["skin"] != "bare"
                    or v["GHz"] != "6"
                    or v["method"] != m
                    or v["pol"] != p
                    or v["transfer"] not in ("holds", "fails")
                ):
                    continue
                w = 0 if v["build"] == "single" else int(v["build"])
                a, mid = sectors(x, w)
                b = sectors(y, w)[0]
                x1, y1 = db(a), db(b)
                start = int(v["start"])
                if v["group"] == "angle":
                    sel = (np.arange(4)[:, None] * 10 == int(v["el"])) & (
                        np.minimum(mid // 30, 5) * 30 == start
                    )
                else:
                    sel = np.floor(x1 / 5) * 5 == start
                info = stats(x1[sel], y1[sel])
                if info["passes"] != int(v["transfer"] == "holds") or v["transfer"] == "fails":
                    print(
                        m, p, v["group"], v["el"], v["start"], w, v["transfer"], info["good"], info["n"]
                    )
    print(len(rows), "score rows and", len(verdicts), "verdicts checked")


if __name__ == "__main__":
    check()
