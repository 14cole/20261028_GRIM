"""Live PO Solver widget and worker tests, with and without the review subclass."""

import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from time import monotonic, sleep

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox

from priority_survey import SelectedWorkspace, ui

HERE = Path(__file__).resolve().parent
STL = HERE / "scratch/window"
OUT = HERE / "data/priority"


def detail(p):
    s = p._survey
    return [
        getattr(s, "phase", "original"),
        s.count,
        s.running(),
        s.problem,
        s.no_full_wave,
        p.mesh_size.text(),
        p.run_time.text(),
        p.error.text(),
    ]


def wait(p, test, name, timeout=100):
    t = monotonic()
    while True:
        QApplication.processEvents()
        box = QApplication.activeModalWidget()
        if isinstance(box, QMessageBox):
            raise RuntimeError((box.windowTitle(), box.text()))  # noqa: TRY004
        if test():
            return
        if monotonic() - t > timeout or p._survey.problem:
            raise RuntimeError((name, detail(p)))
        sleep(0.008)


def click(button):
    assert button.isEnabled() and button.isVisible()
    QTest.mouseClick(button, Qt.LeftButton)


def mode(p, full):
    if p.full_wave.isChecked() != full:
        assert p.full_wave.isEnabled()
        p.full_wave.click()
    assert p.full_wave.isChecked() == full


def freq(p, value):
    f = p.axes["frequencies_ghz"]
    f.mode.setCurrentIndex(0)
    f.list.setText(str(value))


def panel(cls):
    p = cls()
    p.resize(1410, 910)
    p.show()
    QApplication.processEvents()
    p.units.setCurrentIndex(p.units.findData("inches"))
    for entry, text in zip(p.axes.values(), ["1.0", "", "0"]):
        if text:
            entry.mode.setCurrentIndex(0)
            entry.list.setText(text)
        else:
            entry.set_range(0, 180, 1)
    mode(p, True)
    return p


def load(p, file):
    p.mesh._choose(str(file))
    p.units.setCurrentIndex(p.units.findData("inches"))
    assert Path(p.mesh.path()) == file


def replace(name, dest):
    new = dest.with_suffix(".new")
    shutil.copyfile(STL / (name + ".stl"), new)
    os.replace(new, dest)


def ready(p, full=True):
    def done():
        s = p._survey
        return (
            not s.running()
            and p.full_wave.isChecked() == full
            and "Takes" in p.run_time.text()
            and ("GB" in p.run_time.text()) == full
            and (bool(s.full_trials) if full else len(s.speeds) == 4)
            and not p._look.isActive()
        )

    wait(p, done, "estimated")
    return p.run_time.text()


def solve(p, dest, source):
    assert p.output.path() == str(dest)
    click(p.solve_button)
    wait(p, lambda: bool(p.runs.runs) or p.error.isVisible(), "add run")
    assert p.runs.runs, p.error.text()
    run = p.runs.runs[0]
    wait(
        p,
        lambda: run.state in ("Done", "Failed") and not p.job_is_running(),
        "solve",
        300,
    )
    assert run.state == "Done", run.said
    record = run.record
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    assert record["mesh_sha256"] == digest and record["full_wave"]
    assert record["mesh_units"] == "inches" and len(run.axes["azimuths_deg"]) == 181
    return {
        "mesh_sha256": digest,
        "unknowns": int(record["unknowns"]),
        "looks": 181,
        "method": "Full wave",
        "status": run.state,
    }


def in_trial(s):
    # Observe a real running native remesh or speed calibration. No worker gates.
    f = sys._current_frames().get(s._thread.ident)
    while f:
        if f.f_code.co_name in (
            "even",
            "measured_speed",
        ) and f.f_code.co_filename.endswith("full_wave.py"):
            return f.f_code.co_name
        f = f.f_back
    return None


def same_path(label, cls, tmp, source, target):
    p = panel(cls)
    dest = tmp / (label + ".stl")
    output = dest.with_suffix(".grim")
    replace(source, dest)
    load(p, dest)
    p.output.set_path(str(output))
    s = p._survey
    pending = dest.with_suffix(".pending")
    shutil.copyfile(STL / (target + ".stl"), pending)
    stage = []

    def active():
        name = in_trial(s)
        if name:
            stage.append(name)
            return True
        return False

    wait(p, active, "active Full wave calibration")
    start = monotonic()
    # No new file selection, tab activation, or foreground focus change.
    os.replace(pending, dest)
    assert not s.is_of(*s.files)
    prediction = ready(p)
    report = {
        "stage_at_replacement": stage[0],
        "from": source,
        "to": target,
        "shown_faces": p._survey.count,
        "shown_size": p.mesh_size.text(),
        "shown_estimate": prediction,
        "matches_disk": p._survey.is_of(*p._survey.files),
        "after_replace_s": round(monotonic() - start, 3),
    }
    assert p.grab().save(str(OUT / (label + ".png")))
    print(label, report, flush=True)
    report["solve"] = solve(p, output, dest)
    report["faces_after_solve"] = p._survey.count
    assert report["faces_after_solve"] == {"sphere": 320, "rocket": 9512}[target]
    assert p.close()
    QApplication.processEvents()
    return report


if __name__ == "__main__":
    app = QApplication(["GRIM"])
    results = {}
    with tempfile.TemporaryDirectory(dir=os.environ["D12_TMP"]) as d:
        for source, target in [("rocket", "sphere"), ("sphere", "rocket")]:
            result = results[target] = {}
            for name, cls in [
                ("shipped", ui.PoSolverWorkspace),
                ("prototype", SelectedWorkspace),
            ]:
                result[name] = same_path(
                    name + "-" + target, cls, Path(d), source, target
                )
                (OUT / "replacement.json").write_text(
                    json.dumps(results, indent=2) + "\n"
                )
            assert result["prototype"]["matches_disk"]
            assert result["shipped"]["solve"] == result["prototype"]["solve"]
