"""Compare time to the Full wave estimate with PO timing first or on demand."""

import csv
import itertools
from pathlib import Path
from time import perf_counter

from GRIM_Backend.po.calculation.full_wave import Plan
from GRIM_Backend.po.workspace import MeshSurvey

HERE = Path(__file__).resolve().parent
INCH = 0.0254
CASES = {"sphere": 1.5, "canards": 0.7, "straight": 0.6, "rocket": 1.0}


def finish(survey):
    survey._thread.join(timeout=180)
    if survey.running() or survey.problem:
        raise RuntimeError(survey.problem or "survey timeout")


class OnDemand(MeshSurvey):
    """Leave the common survey in place. Start PO trials only on a PO request."""

    def _try_looks(self):
        # MeshSurvey._read calls this hook after all the common checks.
        pass

    def request_po(self):
        self._start(super()._try_looks)
        finish(self)


def run(name, cls):
    mesh = str(HERE / "scratch/window" / (name + ".stl"))
    start = perf_counter()
    survey = cls(mesh)
    finish(survey)
    plan = Plan(survey.full_size, [CASES[name]], 181, scale=INCH)
    top, side = plan.largest()
    key = top * INCH
    args = (side / INCH, key)
    survey.ask_full_wave(*args)
    finish(survey)
    faces, speed = survey.full_trials[args]
    plan.counted(faces, side)
    estimate, memory = plan.seconds(speed), plan.bytes()
    ready = perf_counter()
    assert estimate > 0 and memory > 0
    before = len(survey.speeds)
    if cls is OnDemand:
        assert before == 0 and survey._shape is not None
        survey.request_po()
    else:
        assert before == 4
    switched = perf_counter()
    assert set(survey.speeds) == set(itertools.product([False, True], repeat=2))
    assert survey._shape is None
    assert survey.ask_full_wave(*args) == (faces, speed) and not survey.running()
    return [
        name,
        CASES[name],
        "on_demand" if cls is OnDemand else "shipped",
        round(ready - start, 5),
        round(switched - ready, 5),
        before,
        len(survey.speeds),
        faces,
        round(memory),
        round(estimate, 5),
    ]


# Pay the one-time imports and LU calibration before either arm. Every measured
# pass uses a fresh survey. Reverse order in the second pair to reduce drift.
run("sphere", MeshSurvey)
rows = []
for pair in [1, 2]:
    order = [MeshSurvey, OnDemand] if pair == 1 else [OnDemand, MeshSurvey]
    for body in CASES:
        measurements = [run(body, cls) for cls in order]
        assert measurements[0][7:9] == measurements[1][7:9], measurements
        for row in measurements:
            print(pair, *row, flush=True)
            rows.append([pair, *row])
with (HERE / "data/window/priority.csv").open("w", newline="") as stream:
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(
        [
            "pair",
            "body",
            "GHz",
            "order",
            "full_wave_ready_s",
            "later_PO_s",
            "PO_trials_before",
            "PO_trials_after",
            "faces",
            "planned_bytes",
            "predicted_s",
        ]
    )
    writer.writerows(rows)
