"""Verify the saved patch evidence with the standard library. Summarize each pair."""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "data/handoff"


def read(name):
    return json.loads((ROOT / name).read_text())


def check():
    suites = []
    for stage, count in [("stale", 69), ("both", 91)]:
        title, _, *tests = (ROOT / stage / "tests.txt").read_text().splitlines()
        assert len(set(tests)) == len(tests) == count and title.endswith("| OK")
        suites.append(set(tests))
        print(title)
    assert suites[0] < suites[1]
    swaps = read("stale/swap.json"), read("both/swap.json")
    before = read("../priority/replacement.json")
    for body in ("sphere", "rocket"):
        assert not before[body]["shipped"]["matches_disk"]
        for x in swaps:
            trial = x[body]
            assert trial["matches_disk"] and trial["to"] == body
            assert trial["solve"] == before[body]["shipped"]["solve"]
            assert (
                trial["shown_faces"]
                == trial["faces_after_solve"]
                == before[body]["prototype"]["shown_faces"]
            )
            assert trial["shown_size"] == before[body]["prototype"]["shown_size"]
            assert (
                trial["shown_estimate"].split(" and ")[1]
                == before[body]["prototype"]["shown_estimate"].split(" and ")[1]
            )
    events = read("both/transitions.json")
    assert len({e["case"] for e in events}) == 10
    fw, po = events[-2:]
    assert fw["method"] == "Full wave" and po["method"] == "PO"
    assert (
        fw["status"] == po["status"] == "Done"
        and po["mesh_sha256"] == fw["mesh_sha256"]
    )
    assert po["trials_before"] < po["trials_after"] == 4 and po["reused_full_wave"]
    memory = read("both/memory.json")
    assert memory["input_faces"] == 786432 and memory["shape_array_bytes"] > 0
    assert memory["retained_array_bytes"] == memory["po_trials"] == 0
    with (ROOT / "both/timing.csv").open() as f:
        rows = list(csv.DictReader(f))
    results = {(r["body"], r["pair"], r["patches"]): r for r in rows}
    assert len(rows) == len(results) == 16
    print("body pair GHz 01_s both_s saved_s later_PO_s")
    for body in ["sphere", "canards", "straight", "rocket"]:
        for pair in ["1", "2"]:
            a, b = (results[body, pair, stage] for stage in ("stale", "both"))
            assert all(a[k] == b[k] for k in ("GHz", "faces", "planned_bytes"))
            assert (
                a["PO_trials_before"]
                == a["PO_trials_after"]
                == b["PO_trials_after"]
                == "4"
            )
            assert b["PO_trials_before"] == "0"
            first, second = float(a["ready_s"]), float(b["ready_s"])
            print(
                body,
                pair,
                a["GHz"],
                *(
                    f"{s:.2f}"
                    for s in (first, second, first - second, float(b["later_PO_s"]))
                ),
            )


if __name__ == "__main__":
    check()
