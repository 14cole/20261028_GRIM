"""Optional replay from the original local Phase 1 B2 trace (not required to check the published extract)."""

import csv
import datetime
import json
import sys
from itertools import groupby
from pathlib import Path


def extract(b2, output):
    job = json.loads((b2 / "process.json").read_text(encoding="utf-8"))
    assert job["revision"] == "cbc136f06309194a1c2d9ae699460232b82f7b63"
    t = next(s for s in job["frequencies"] if s["ghz"] == 8)
    with (b2 / "samples.csv").open() as f:
        rows = [
            list(map(float, row))
            for row in list(csv.reader(f))[1:]
            if t["start"] <= float(row[0]) <= t["end"]
        ]
    worst = max(
        (list(g) for _, g in groupby(rows, lambda r: r[4])), key=lambda g: g[-1][0] - g[0][0]
    )
    assert len(worst) == 92
    # Process start was stamped before git preflight. Anchor instead on end minus measured duration.
    delta = datetime.timedelta
    zero = datetime.datetime.fromisoformat(job["end"]) - delta(
        seconds=job["seconds"] + job["start_timer"]
    )
    with output.open("w", encoding="utf-8", newline="") as fp:
        out = csv.writer(fp)
        out.writerow(
            [
                "utc_estimate",
                "offset_s",
                "rss_bytes",
                "high_water_bytes",
                "private_bytes",
                "cpu_s",
                "cpu_since_first_sample_s",
                "host_cpu_s",
                "available_bytes",
            ]
        )
        for r in rows:
            if worst[0][0] - 2.0 <= r[0] <= worst[-1][0] + 2.0:
                utc = (zero + delta(seconds=r[0])).astimezone(datetime.timezone.utc)
                out.writerow(
                    [
                        utc.isoformat(timespec="milliseconds"),
                        r[0] - t["start"],
                        int(r[1]),
                        int(r[2]),
                        int(r[3]),
                        r[4],
                        r[4] - rows[0][4],
                        r[5],
                        int(r[6]),
                    ]
                )


if __name__ == "__main__":
    extract(Path(sys.argv[1]), Path(sys.argv[2]))
