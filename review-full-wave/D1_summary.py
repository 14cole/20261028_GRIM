"""Check the two GUI logs and tabulate the predictions and observed resources."""

import csv
import itertools
import json
import re
from pathlib import Path

from PIL import Image

folder = Path(__file__).resolve().parent / "data/window"
rows = []
for label in ("first", "current"):
    root = folder / label
    result = json.loads((root / "results.json").read_text())
    assert result["build"] == label
    assert result["events"] == ["Running / Waiting", "Canceling…", "Running", "Done"]
    assert (
        result["canceled_file_absent"]
        and result["worker_gone_s"] >= result["to_next_s"]
    )
    assert result["assembly"] == ["queued.grim", "rocket.stl", "inches"]
    assert result["dimensions"].startswith("96 x 12.5612 x 12.5612 in")
    assert result["plot_rows"] > 0 and len(result["cuts"]) >= 2
    for screen in ("assembly", "completed", "plot", "waiting"):
        with Image.open(root / (screen + ".png")) as image:
            image.verify()
    assert [r["body"] for r in result["runs"]] == [
        "sphere",
        "canards",
        "straight",
        "rocket",
    ]
    for r in result["runs"]:
        assert r["azimuth"] == [0, 180, 1] and r["elevation"] == 0
        assert r["changes"][-1][1:] == ["Done", 100]
        pct = [v[2] for v in r["changes"]]
        assert any(0 < p < 100 for p in pct)
        match = re.fullmatch(
            r"Takes (.+) and ([\d,.]+) GB of memory for 181 looks\.", r["prediction"]
        )
        assert match
        rows.append(
            [
                label,
                r["body"],
                r["GHz"],
                r["setup_s"],
                match[1],
                r["seconds"],
                match[2],
                *(
                    round(r[k] / 1e9, 4)
                    for k in ("worker_high_water", "peak_tree_rss", "start_rss")
                ),
                sum(0 < p < 100 for p in pct),
                sum(a > b for a, b in itertools.pairwise(pct)),
            ]
        )
    print(
        label,
        result["cancel_at_percent"],
        result["to_next_s"],
        result["worker_gone_s"],
        result["dimensions"],
    )
with (folder / "summary.csv").open("w", newline="") as f:
    writer = csv.writer(f, lineterminator="\n")
    writer.writerow(
        [
            "build",
            "body",
            "GHz",
            "setup_s",
            "displayed_time",
            "measured_s",
            "displayed_GB",
            "worker_GB",
            "tree_GB",
            "initial_GUI_GB",
            "intermediate_changes",
            "regressions",
        ]
    )
    writer.writerows(rows)
