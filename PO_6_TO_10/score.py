"""Recompute all counts from the fields saved by run.py and the named references."""

import csv
import math
import os
from pathlib import Path

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

HERE = Path(__file__).resolve().parent
DATA = HERE / "fields"
REVIEWS = Path(os.environ["BOARD"]) / "orchestration/reviews"
NAMES = ["codex", "canards", "cruise", "cruciform", "seven"]
WIDTHS = (0, 5, 10, 30)
METHODS = ("P", "G")
POL = ("VV", "HH")
FLOOR = -40


def files(name, ghz, skin):
    tag = f"{name}_{ghz}" + ("_coated" if skin == "coated" else "")
    ref = REVIEWS / "po_6_to_10_ghz" / f"{tag}.npz"
    if tag == "seven_6":
        ref = REVIEWS / "codex_full_wave/one_mirror/pec_6.npz"
    if tag == "codex_10" and not ref.exists():
        ref = REVIEWS / "full_wave_efficiency/answers/rocket_10.npz"
    if (DATA / f"{tag}_reference.npz").exists():
        ref = DATA / f"{tag}_reference.npz"
    return [ref, *(DATA / f"{tag}_{m}.npz" for m in METHODS)]


def power(path):
    f = np.load(path)["F"]
    assert f.shape == (724, 2) and np.isfinite(f).all()
    return 4 * np.pi * abs(f.reshape(4, 181, 2)) ** 2


def sectors(power_grid, width, fixed=False):
    # Per degree integral of the piecewise linear power, by trapezoids.
    if not width:
        return power_grid, np.arange(181)
    intervals = (power_grid[..., 1:] + power_grid[..., :-1]) * 0.5
    mean = sliding_window_view(intervals, width, axis=-1).mean(-1)
    mid = np.arange(181 - width) + width / 2
    step = width if fixed else 1
    return mean[..., ::step], mid[::step]


def db(p):
    return 10 * np.log10(np.maximum(p, 1e-100))


def stats(x, y):
    # x is predicted, y reference. No clipping or dropping predicted fades.
    above = y >= FLOOR
    err = x[above] - y[above]
    a = np.sort(abs(err))
    n = len(a)
    good = int((a <= 3).sum())
    false = int(((x >= FLOOR) & ~above).sum())
    misses = int(((x < FLOOR) & above).sum())
    row = {
        "total": len(x),
        "n": n,
        "good": good,
        "false_up": false,
        "down": misses,
        "pct": 100 * good / n if n else "",
        "p90": a[math.ceil(0.9 * n) - 1] if n else "",
        "worst10_mean": a[-math.ceil(0.1 * n) :].mean() if n else "",
        "median_signed": np.median(err) if n else "",
        "pct_with_false": 100 * good / (n + false) if n + false else "",
        "passes": int(10 * good >= 9 * n) if n else "",
    }
    return row


def groups(pred, truth, mid):
    for i in range(4):
        for j in range(6):
            mask = np.minimum(mid // 30, 5) == j
            yield "angle", 10 * i, 30 * j, pred[:, i, mask], truth[:, i, mask]
    labels = 5 * np.floor(pred / 5).astype(int)
    for low in range(int(labels.min()), int(labels.max()) + 1, 5):
        take = labels == low
        yield "level", "", low, pred[take], truth[take]
    yield "all", "", "", pred, truth


def count(freq, skin, names, stack):
    # axes of stack: vehicle, source, elevation, azimuth, polarization
    for m, method in enumerate(METHODS, 1):
        for j, pol in enumerate(POL):
            for width in WIDTHS:
                for fixed in [False, True] if width else [False]:
                    p, mid = sectors(stack[:, :, :, :, j], width, fixed)
                    x, y = db(p[:, m]), db(p[:, 0])
                    sets = [(name, slice(k, k + 1)) for k, name in enumerate(names)]
                    if len(names) > 1:
                        sets.append(("build", slice(0, 4)))
                    for vehicle, sl in sets:
                        for key, el, low, xx, yy in groups(x[sl], y[sl], mid):
                            yield dict(
                                GHz=freq,
                                skin=skin,
                                method=method,
                                pol=pol,
                                sample=vehicle,
                                windows="fixed" if fixed else "sliding",
                                group=key,
                                el=el,
                                start=low,
                                width=width,
                                **stats(xx.ravel(), yy.ravel()),
                            )


def write(path, rows):
    with (HERE / path).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        for row in rows:
            w.writerow(
                {
                    k: round(float(v), 4) if isinstance(v, (float, np.floating)) else v
                    for k, v in row.items()
                }
            )


def verdicts(rows):
    table = {}
    for row in rows:
        if row["windows"] != "sliding" or row["group"] == "all":
            continue
        k = tuple(row[c] for c in ("GHz", "skin", "method", "pol", "group", "el", "start"))
        table.setdefault(k, {}).setdefault(row["sample"], {})[row["width"]] = row
    for key, data in sorted(table.items()):
        if "build" not in data:
            continue
        result = dict(zip(("GHz", "skin", "method", "pol", "group", "el", "start"), key))
        for name in ("build", "seven"):
            sample = data.get(name, {})
            scored = [width for width in WIDTHS if sample.get(width, {}).get("n")]
            passed = [width for width in scored if sample[width]["passes"]]
            choice = (
                ("single" if passed[0] == 0 else str(passed[0]))
                if passed
                else ("neither" if scored else "")
            )
            result[name] = choice
            if name == "build":
                selected = passed[0] if passed else None
            r = sample.get(selected, {})
            result[name + "_good"] = r.get("good", "")
            result[name + "_n"] = r.get("n", "")
        if result["build_n"]:
            n = result["seven_n"]
            flag = ("holds" if 10 * result["seven_good"] >= 9 * n else "fails") if n else "untested"
        else:
            flag = ""
        result["transfer"] = flag
        yield result


def main():
    rows = []
    for freq in [6, 10]:
        for skin in ["bare", "coated"]:
            names = [name for name in NAMES if files(name, freq, skin)[0].exists()]
            if not names:
                continue
            print(freq, skin, names)
            stack = np.array([[power(p) for p in files(name, freq, skin)] for name in names])
            rows.extend(count(freq, skin, names, stack))
    write("scores.csv", [r for r in rows if r["windows"] == "sliding"])
    write("fixed.csv", [r for r in rows if r["windows"] == "fixed"])
    write("verdicts.csv", list(verdicts(rows)))


if __name__ == "__main__":
    main()
