"""Observe the lifetime of the patched survey's actual PO shape on Linux."""

import json
import weakref
from unittest.mock import patch

from GRIM_Backend.po import workspace
from GRIM_Backend.po.calculation.full_wave import Plan

from D1_memory import HERE, ROOT, arrays, box, mem


def wait(s):
    s._thread.join(420)
    assert not s.running() and not s.problem, s.problem


def trial(n):
    path = ROOT / f"stress{n}.stl"
    box(path, n)
    original = workspace.estimate_advice.shape_of
    buffers = []
    shapes = []

    def observe(*args, **kwargs):
        shape = original(*args, **kwargs)
        shapes.append(weakref.ref(shape))
        buffers.extend(arrays(shape))
        return shape

    with patch.object(workspace.estimate_advice, "shape_of", observe):
        survey = workspace.MeshSurvey(str(path), full=True)
        wait(survey)
        assert survey.full_size and survey.count == 12 * n * n and not survey.open_parts
        plan = Plan(survey.full_size, [1.0], 181, scale=0.0254)
        freq, side = plan.largest()
        key = side / 0.0254, freq * 0.0254
        survey.ask_full_wave(*key)
        wait(survey)
        faces, speed = survey.full_trials[key]
        assert speed.pair > 0 and not survey.speeds
        rss, peak = mem()
        total = sum(b for _, b in buffers)
        retained = sum(b for r, b in buffers if r() is not None)
        assert len(shapes) == 1 and shapes[0]() is None and total > 0 and retained == 0
        return {
            "input_faces": survey.count,
            "trial_faces": faces,
            "shape_array_bytes": total,
            "retained_array_bytes": retained,
            "po_trials": len(survey.speeds),
            "rss_bytes": rss,
            "process_peak_bytes": peak,
        }


if __name__ == "__main__":
    result = trial(256)
    print(result)
    (HERE / "data/handoff/both/memory.json").write_text(
        json.dumps(result, indent=2) + "\n"
    )
