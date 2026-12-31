"""Regenerate the precision figures from saved levels."""

from report import *

for name, panels, N in [
    ("D2", [("canards", 1.5, p, ["parities"]) for p in [0, 1]], 360),
    ("B6", [(n, 1.5, 0, ["complex64"]) for n in ["sliver8", "singular", "loss"]], 181),
]:
    with open(f"data/{name}.csv") as f:
        rows = list(csv.DictReader(f))
    res = {}
    for body, fr, _, labels in panels:
        for label in labels:
            res[body, fr, label] = tuple(
                np.array(
                    [
                        float(r[k])
                        for r in rows
                        if r["body"] == body and r["run"] == label
                    ][: 2 * N]
                )
                for k in ["test_dBsm", "ref_dBsm", "ref_change_dB"]
            )
    plot(name, res, panels, np.arange(N))
