"""Time the unmodified survey stages separately from the GUI tests, follow-up build."""

import csv
import os
from pathlib import Path
from time import perf_counter

from GRIM_Backend.po.calculation.full_wave import Plan
from GRIM_Backend.po.workspace import MeshSurvey

root = Path(__file__).resolve().parent
scale = 0.0254


class TimedSurvey(MeshSurvey):
    def _try_looks(self):
        self.po_start = perf_counter()
        super()._try_looks()
        self.po_end = perf_counter()

    def finish(self):
        self._thread.join(timeout=150)
        assert not self.running() and not self.problem, self.problem


rows = []
for name, ghz in [
    ("sphere", 1.5),
    ("canards", 0.7),
    ("straight", 0.6),
    ("rocket", 1.0),
]:
    start = perf_counter()
    survey = TimedSurvey(str(root / "scratch/window" / (name + ".stl")))
    survey.finish()
    assert len(survey.speeds) == 4
    top, side = Plan(survey.full_size, [ghz], 181, scale=scale).largest()
    args = side / scale, top * scale
    t = perf_counter()
    survey.ask_full_wave(*args)
    survey.finish()
    end = perf_counter()
    faces, speed = survey.full_trials[args]
    assert faces > 0 and speed.pair > 0
    row = [
        os.environ["BUILD_SHA"],
        name,
        ghz,
        faces,
        round(survey.po_start - start, 4),
        round(survey.po_end - survey.po_start, 4),
        round(end - t, 4),
    ]
    print(row, flush=True)
    rows.append(row)
with (root / "data/window/survey.csv").open("w", newline="") as f:
    writer = csv.writer(f, lineterminator="\n")
    writer.writerow(
        [
            "build",
            "body",
            "GHz",
            "remeshed_triangles",
            "before_PO_s",
            "four_PO_calibrations_s",
            "full_wave_calibration_s",
        ]
    )
    writer.writerows(rows)
