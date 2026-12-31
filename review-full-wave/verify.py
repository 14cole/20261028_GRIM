"""Check stored look-level data, scope and signed differences."""

import csv
from pathlib import Path
from math import isfinite
from collections import defaultdict
from PIL import Image

for path in sorted(Path("data").glob("*.csv")):
    with open(path) as f:
        reader = csv.DictReader(f)
        if "diff_dB" not in reader.fieldnames:
            continue
        runs = defaultdict(set)
        peaks = {}
        for row in reader:
            key = row["body"], row["GHz"], row["run"]
            view = row["az_deg"], row["el_deg"], row["pol"]
            assert view not in runs[key]
            runs[key].add(view)
            a, b, d, depth, u = map(
                float,
                [
                    row[k]
                    for k in [
                        "test_dBsm",
                        "ref_dBsm",
                        "diff_dB",
                        "below_peak_dB",
                        "ref_change_dB",
                    ]
                ],
            )
            assert all(isfinite(x) for x in (a, b, d, depth, u))
            assert abs(a - b - d) < 2.0e-8 and (abs(d) > 3) == bool(int(row["miss"]))
            assert u >= 0 and depth >= 0
            assert abs(peaks.setdefault(key, b + depth) - b - depth) < 2.0e-8
        n = {"A2": 1448, "roots": 1448, "D2": 2880}.get(path.stem, 362)
        assert runs and all(len(v) == n for v in runs.values())
        print(path, len(runs) * n, "looks checked")
for path in Path("data").glob("*.png"):
    with Image.open(path) as im:
        im.verify()
