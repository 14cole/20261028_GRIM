"""Drive tab transitions while real mesh and timing workers are active."""

import gc
import json
import os
import sys
import tempfile
import weakref
from pathlib import Path
from time import monotonic

from PySide6.QtWidgets import QApplication

from D1_switch import (
    OUT,
    STL,
    freq,
    in_trial,
    load,
    mode,
    panel,
    ready,
    replace,
    solve,
    wait,
)
from priority_survey import SelectedWorkspace


def phase(s):
    """Use prototype labels when present, otherwise sample the actual worker stack."""
    if hasattr(s, "phase"):
        return s.phase
    if not s.running():
        return "idle"
    f = sys._current_frames().get(s._thread.ident)
    while f:
        if f.f_code.co_filename.endswith("estimate_advice.py") and f.f_code.co_name in {
            "measured_speed",
            "tried_edges",
        }:
            return "po"
        if f.f_code.co_filename.endswith("workspace.py"):
            if f.f_code.co_name == "_try_looks":
                return "reload" if f.f_locals.get("shape") is None else "po"
            if f.f_code.co_name == "_read":
                return "read"
        f = f.f_back
    return "active"


def check(p, file, full=True):
    label = ready(p, full)
    s = p._survey
    assert (
        s.is_of(str(file)) and getattr(s, "_shape", None) is None and phase(s) == "idle"
    )
    assert (
        p.full_wave.isChecked() == getattr(s, "full", getattr(s, "_full", None)) == full
        and not s._held
    )
    if full:
        plan, speed, problem = p._full_wave_plan()
        assert not problem and speed and f"{plan.bytes() / 1e9:,.1f} GB" in label
        key = (plan.largest()[1] / 0.0254, plan.largest()[0] * 0.0254)
        assert s.full_trials[key][1] == speed
    else:
        assert len(s.speeds) == 4 and "GB" not in label
    return label


def exercise(folder, workspace=SelectedWorkspace):
    p = panel(workspace)
    events = []

    def note(case, start, **details):
        record = {"case": case, "elapsed_s": round(monotonic() - start, 3), **details}
        print(record, flush=True)
        events.append(record)

    def enter(name):
        load(p, STL / (name + ".stl"))

    def retired(ref):
        QApplication.processEvents()
        gc.collect()
        assert ref() is None, "old survey still reachable"

    freq(p, 0.7)
    enter("rocket")
    wait(
        p,
        lambda: (
            p._survey.count == 9512
            and phase(p._survey) == "read"
            and not p._survey.full_size
        ),
        "read",
    )
    old = weakref.ref(p._survey)
    t = monotonic()
    enter("canards")
    label = check(p, STL / "canards.stl")
    assert p._survey.count == 2216 and not p._survey.speeds
    retired(old)
    note("replace while reading", t, faces=p._survey.count, estimate=label)

    s = p._survey
    freq(p, 0.81)
    wait(p, lambda: in_trial(s), "Full wave in progress")
    t = monotonic()
    mode(p, False)
    wait(p, lambda: phase(s) == "po" and s.running(), "started PO")
    note("Full wave to active PO", t, full_label_removed="GB" not in p.run_time.text())
    assert "GB" not in p.run_time.text()
    t = monotonic()
    mode(p, True)
    label = check(p, STL / "canards.stl")
    note("PO back to Full wave", t, estimate=label)
    saved = dict(s.full_trials)

    t = monotonic()
    mode(p, False)
    label = check(p, STL / "canards.stl", False)
    note("PO after releasing shape", t, trials=len(s.speeds), estimate=label)
    t = monotonic()
    mode(p, True)
    label = check(p, STL / "canards.stl")
    assert s.full_trials == saved
    note("cached Full wave", t, estimate=label)

    freq(p, 0.85)
    wait(p, lambda: in_trial(s), "second Full wave in progress")
    t = monotonic()
    for _ in range(5):
        mode(p, False)
        mode(p, True)
    freq(p, 0.91)
    label = check(p, STL / "canards.stl")
    note("ten toggles and new frequency", t, estimate=label, ghz=0.91)
    s = None

    mode(p, False)
    enter("rocket")
    wait(
        p,
        lambda: phase(p._survey) == "po" and p._survey.running(),
        "active PO before replacement",
    )
    old = weakref.ref(p._survey)
    t = monotonic()
    enter("straight")
    mode(p, True)
    label = check(p, STL / "straight.stl")
    assert p._survey.count == 3068
    retired(old)
    note("replace while PO active", t, faces=p._survey.count, estimate=label)

    current = folder / "active.stl"
    replace("rocket", current)
    freq(p, 0.55)
    load(p, current)
    check(p, current)
    old = weakref.ref(p._survey)
    mode(p, False)
    wait(p, lambda: phase(p._survey) == "reload", "deferred PO reread")
    t = monotonic()
    replace("canards", current)
    label = check(p, current, False)
    assert p._survey.count == 2216
    retired(old)
    note(
        "same path rewritten during PO reread", t, faces=p._survey.count, estimate=label
    )

    mode(p, True)
    output = folder / "interrupted-timing.grim"
    p.output.set_path(str(output))
    freq(p, 0.60)
    wait(p, lambda: in_trial(p._survey), "active before Solve")
    t = monotonic()
    response = solve(p, output, current)
    label = check(p, current)
    note("Solve during timing and resume", t, estimate=label, **response)
    assert p.close()
    QApplication.processEvents()
    return events


if __name__ == "__main__":
    app = QApplication(["GRIM"])
    with tempfile.TemporaryDirectory(dir=os.environ["D12_TMP"]) as d:
        events = exercise(Path(d))
    (OUT / "transitions.json").write_text(json.dumps(events, indent=2) + "\n")
