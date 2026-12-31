"""Verify saved evidence for the 27fbd6c3 survey experiment, without an application launch."""

import csv
import json
from pathlib import Path

from PIL import Image

if not __debug__:
    raise SystemExit("Use Python without -O to run the checks.")

data = Path(__file__).resolve().parent / "data/priority"
results = json.loads((data / "replacement.json").read_text())
counts = {"sphere": 320, "rocket": 9512}
for target, faces in counts.items():
    pair = results[target]
    for name, trial in pair.items():
        assert trial["stage_at_replacement"] in {"even", "measured_speed"}
        assert trial["to"] == target and trial["from"] != target
        assert trial["faces_after_solve"] == faces
        assert trial["solve"]["status"] == "Done" and trial["solve"]["looks"] == 181
        assert trial["matches_disk"] == (trial["shown_faces"] == faces)
        with Image.open(data / f"{name}-{target}.png") as screenshot:
            screenshot.verify()
    assert pair["shipped"]["solve"] == pair["prototype"]["solve"]
    assert pair["prototype"]["matches_disk"]
    print(
        target,
        "stale estimate reproduced:",
        not pair["shipped"]["matches_disk"],
        "prototype displayed current file; both solves checked",
    )
assert (
    results["sphere"]["shipped"]["solve"]["mesh_sha256"]
    != results["rocket"]["shipped"]["solve"]["mesh_sha256"]
)

events = json.loads((data / "transitions.json").read_text())
assert len(events) == 9 and all(r["elapsed_s"] >= 0 for r in events)
assert events[0]["faces"] == 2216 and events[1]["full_label_removed"]
assert events[3]["trials"] == 4 and events[5]["ghz"] == 0.91
assert events[6]["faces"] == 3068 and events[7]["faces"] == 2216
assert events[-1]["status"] == "Done" and events[-1]["looks"] == 181
print("All nine transition checks present")

with (data / "memory.csv").open(newline="") as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 6
for a, b in zip(rows[::2], rows[1::2], strict=True):
    assert (a["mode"], b["mode"]) == ("retain", "release")
    for k in ("input_faces", "remeshed_faces", "planned_bytes", "shape_buffer_bytes"):
        assert a[k] == b[k]
    assert (
        a["live_buffer_bytes"] == a["shape_buffer_bytes"]
        and int(b["live_buffer_bytes"]) == 0
    )
    for r in (a, b):
        assert int(r["peak_through_ready"]) >= max(
            int(r["ready_rss"]), int(r["peak_through_read"])
        )
    print(
        a["input_faces"],
        "faces, freed buffers in MB",
        int(a["live_buffer_bytes"]) / 1e6,
        "RSS delta in MB",
        (int(a["ready_rss"]) - int(b["ready_rss"])) / 1e6,
    )
