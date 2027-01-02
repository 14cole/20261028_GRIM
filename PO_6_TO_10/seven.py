"""Use the same mesher for the holdout, omitting the +x aft fin before the CAD union."""

import os
import runpy
import sys
from pathlib import Path

reviews = Path(os.environ["BOARD"]) / "orchestration/reviews"
sys.path.insert(0, str(reviews / "PO_full_wave_trial"))
import cad

build = cad.build


def seven(name):
    assert name == "seven"
    line, fins = build("canards")
    aft = [f for f in fins if f[..., 0].mean() > 1 and f[..., 2].max() < 25]
    assert len(aft) == 1
    return line, [f for f in fins if f is not aft[0]]


cad.build = seven
runpy.run_path(str(reviews / "accuracy_goal/by_frequency/meshes.py"), run_name="__main__")
