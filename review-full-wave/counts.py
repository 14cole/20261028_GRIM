"""A2 sectors by 3D angle to +x, all and conditional on two-mesh agreement."""

import csv
import numpy as np
from pathlib import Path

with open("data/coverage.csv", "w") as f:
    wr = csv.writer(f, lineterminator="\n")
    wr.writerow("body sample sector n miss fraction_within weak_n weak_miss".split())
    for name in ["canards", "straight", "rocket"]:
        if not Path(f"data/{name}_0.2_1.txt").exists():
            continue
        a, b, r = [np.loadtxt(f"data/{name}_{h}_1.txt") for h in [0.3, 0.24, 0.2]]
        az = np.repeat(np.tile(np.arange(181), 4), 2)
        el = np.repeat([0, 10, 20, 30], 362)
        theta = np.degrees(np.arccos(np.cos(np.radians(az)) * np.cos(np.radians(el))))
        weak = r < r.max() - 20
        miss = abs(a - r) > 3
        for label, keep in [
            ("all", np.ones_like(weak)),
            ("conditional", abs(b - r) <= 0.5),
        ]:
            i = np.argmax(abs(a - r) * keep)
            print(
                name,
                label,
                az[i],
                el[i],
                ["HH", "VV"][i % 2],
                a[i],
                r[i],
                a[i] - r[i],
                r.max() - r[i],
                abs(r[i] - b[i]),
            )
            for sector, q in [
                ("total", keep),
                ("nose", theta <= 30 + 1.0e-8),
                ("mid", (theta > 30 + 1.0e-8) & (theta < 150 - 1.0e-8)),
                ("tail", theta >= 150 - 1.0e-8),
                ("HH", np.arange(len(az)) % 2 == 0),
                ("VV", np.arange(len(az)) % 2 == 1),
            ]:
                t = q & keep
                wr.writerow(
                    [
                        name,
                        label,
                        sector,
                        t.sum(),
                        (t & miss).sum(),
                        1 - (t & miss).mean() / t.mean(),
                        (weak & t).sum(),
                        (t & weak & miss).sum(),
                    ]
                )
