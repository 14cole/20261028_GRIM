"""Exercise the actual patched tab and worker. No survey or widget override."""

import json
import os
import sys
import tempfile
from pathlib import Path

from GRIM_Backend.po import workspace
from PySide6.QtWidgets import QApplication

import D1_switch as swap


def run(stage):
    out = Path(__file__).resolve().parent / "data/handoff" / stage
    out.mkdir(parents=True, exist_ok=True)
    swap.OUT = out
    results = {}
    baseline = json.loads((swap.HERE / "data/priority/replacement.json").read_text())
    with tempfile.TemporaryDirectory(dir=os.environ["D12_TMP"]) as d:
        for source, target in [("rocket", "sphere"), ("sphere", "rocket")]:
            trial = swap.same_path(
                target, workspace.PoSolverWorkspace, Path(d), source, target
            )
            expected = baseline[target]["prototype"]
            assert trial["matches_disk"]
            for key in ("shown_faces", "shown_size", "faces_after_solve", "solve"):
                assert trial[key] == expected[key], (key, trial[key], expected[key])
            assert (
                trial["shown_estimate"].split(" and ")[1]
                == expected["shown_estimate"].split(" and ")[1]
            )
            results[target] = trial
            (out / "swap.json").write_text(json.dumps(results, indent=2) + "\n")
            print("Verified", target, trial["solve"], flush=True)


if __name__ == "__main__":
    app = QApplication(["GRIM"])
    run(sys.argv[1])
