"""Repeat the D1.2 transitions on the patched GRIM classes."""

import hashlib
import json
import os
import tempfile
from pathlib import Path

from GRIM_Backend.po.workspace import PoSolverWorkspace
from PySide6.QtWidgets import QApplication

from D1_modes import check, exercise, phase
from D1_switch import STL, click, freq, load, mode, panel, wait


def solve_during_po(folder):
    """Start a real PO run before the deferred calibration has finished."""
    page = panel(PoSolverWorkspace)
    path = STL / "canards.stl"
    freq(page, 0.7)
    load(page, path)
    check(page, path)
    s = page._survey
    assert not s.speeds
    saved = dict(s.full_trials)
    mode(page, False)
    if page.round_body.isChecked():
        page.round_body.click()
    page.output.set_path(str(folder / "po-during-trial.grim"))
    wait(page, lambda: phase(s) == "po" and len(s.speeds) < 4, "active deferred PO")
    before = len(s.speeds)
    click(page.solve_button)
    wait(page, lambda: bool(page.runs.runs) or page.error.isVisible(), "start PO")
    assert page.runs.runs, page.error.text()
    job = page.runs.runs[0]
    assert s._held and page._survey is s
    wait(
        page,
        lambda: job.state in ("Done", "Failed") and not page.job_is_running(),
        "finish PO",
        300,
    )
    assert job.state == "Done", job.said
    record = job.record
    assert not record.get("full_wave") and not record.get("round_body")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert record["mesh_sha256"] == digest and record["mesh_units"] == "inches"
    assert len(job.axes["azimuths_deg"]) == 181
    label = check(page, path, False)
    mode(page, True)
    check(page, path)
    assert page._survey is s and s.full_trials == saved
    result = {
        "case": "Solve during deferred PO timing and resume",
        "method": "PO",
        "status": job.state,
        "looks": 181,
        "mesh_sha256": digest,
        "trials_before": before,
        "trials_after": len(s.speeds),
        "po_estimate": label,
        "reused_full_wave": True,
    }
    assert page.close()
    QApplication.processEvents()
    print(result, flush=True)
    return result


if __name__ == "__main__":
    app = QApplication(["GRIM"])
    with tempfile.TemporaryDirectory(dir=os.environ["D12_TMP"]) as d:
        events = exercise(Path(d), PoSolverWorkspace)
        events.append(solve_during_po(Path(d)))
    out = Path(__file__).resolve().parent / "data/handoff/both"
    assert len(events) == 10
    (out / "transitions.json").write_text(json.dumps(events, indent=2) + "\n")
