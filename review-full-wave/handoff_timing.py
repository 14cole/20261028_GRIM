"""Side-by-side measurement of patch 01 and patches 01 + 02 together.
The runner saves an exact copy of workspace.py after applying 01 as after_refresh.py.
"""

import csv
from itertools import product
from pathlib import Path
from time import perf_counter

from after_refresh import MeshSurvey as Eager
from GRIM_Backend.po.calculation.full_wave import Plan
from GRIM_Backend.po.workspace import MeshSurvey as Deferred

HERE = Path(__file__).resolve().parent
INCH = 0.0254
CASES = {"sphere": 1.5, "canards": 0.7, "straight": 0.6, "rocket": 1.0}


def finish(s):
    s._thread.join(180)
    assert not s.running() and not s.problem, s.problem


def measure(name, cls):
    path = str(HERE / "scratch/window" / (name + ".stl"))
    start = perf_counter()
    survey = cls(path, full=True) if cls is Deferred else cls(path)
    finish(survey)
    plan = Plan(survey.full_size, [CASES[name]], 181, scale=INCH)
    freq, side = plan.largest()
    key = side / INCH, freq * INCH
    survey.ask_full_wave(*key)
    finish(survey)
    faces, speed = survey.full_trials[key]
    plan.counted(faces, side)
    duration, memory = plan.seconds(speed), plan.bytes()
    ready = perf_counter()
    assert duration > 0 and memory > 0
    before = len(survey.speeds)
    if cls is Deferred:
        assert before == 0
        survey.select(False)
        survey.ask_po()
        finish(survey)
        survey.select(True)
    else:
        assert before == 4
    end = perf_counter()
    assert set(survey.speeds) == set(product((False, True), repeat=2))
    assert survey.ask_full_wave(*key) == (faces, speed) and not survey.running()
    return [
        name,
        CASES[name],
        "both" if cls is Deferred else "stale",
        round(ready - start, 5),
        round(end - ready, 5),
        before,
        len(survey.speeds),
        faces,
        round(memory),
    ]


def run():
    measure("sphere", Eager)
    measure("sphere", Deferred)
    data = []
    for pair, order in enumerate(((Eager, Deferred), (Deferred, Eager)), 1):
        for name in CASES:
            rows = [measure(name, cls) for cls in order]
            assert rows[0][-2:] == rows[1][-2:]
            for row in rows:
                print(pair, *row, flush=True)
                data.append([pair, *row])
    with (HERE / "data/handoff/both/timing.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "pair",
                "body",
                "GHz",
                "patches",
                "ready_s",
                "later_PO_s",
                "PO_trials_before",
                "PO_trials_after",
                "faces",
                "planned_bytes",
            ]
        )
        w.writerows(data)


if __name__ == "__main__":
    run()
