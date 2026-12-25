"""The window "Estimate the body from its mesh" while its trial looks run: closed, changed, typed into, and used for a run.

    dialog_use.py CHECKOUT

Closing the window or choosing another mesh must stop the trial looks soon, typing must stay smooth, and what the window says must be
that of the mesh that is chosen now. About a minute.
"""
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_LOGGING_RULES", "default.warning=false")
root = Path(sys.argv.pop(1)).resolve()
sys.path[:0] = [str(root), str(root / "tools/GHOST"), str(Path(__file__).resolve().parent)]
import numpy as np
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

app = QApplication.instance() or QApplication([])
from GRIM_Backend.assembly import body_estimate
from tests.test_assembly_features import box, write_stl

sys.argv[1:] = [str(root), "none"]              # only the shapes of that script
from GRIM_Backend.assembly.panel import _PathPicker as picker
from steps_and_time import ellipsoid, plane

folder = Path(tempfile.mkdtemp())
write_stl(folder / "plane.stl", plane(5))
write_stl(folder / "ball.stl", ellipsoid([0.5, 1.5, 0.5], 6))
write_stl(folder / "box.stl", box((1.0, 3.0, 0.5)))
wrong = 0


def say(right, text):
    global wrong
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


def opened(mesh, **options):
    dialog = body_estimate.BodyEstimateDialog(picker, mesh=str(folder / mesh) if mesh else "", units="meters",
                                              axes=dict(frequencies_ghz="3", azimuths_deg="0:359:1", elevations_deg="0"), **options)
    dialog.show()
    return dialog


def pause(milliseconds):
    """Let the window work. QTest.qWait would hold up the threads that try the looks, which exec() in the application doesn't."""
    end = time.perf_counter() + milliseconds / 1e3
    while time.perf_counter() < end:
        app.processEvents()
        time.sleep(0.002)


def wait(until, seconds):
    end = time.perf_counter() + seconds
    while time.perf_counter() < end and not until():
        pause(20)
    return until()


# What it says, and the button.
dialog = opened("box.stl")
say(wait(lambda: "Takes about" in dialog.run_time.text(), 30), f"box: {dialog.advice.text()} | {dialog.run_time.text()} | {dialog.use_step.text()}")
dialog.use_step.click()
say(dialog.axes["azimuths_deg"].text() == "0:359.1:0.9", f"button enters {dialog.axes['azimuths_deg'].text()}; then {dialog.advice.text()} {'(button gone)' if not dialog.use_step.isVisible() else '(button still there)'}")
for entry, expected in (("-180:180:1", "-180:179.1:0.9"), ("0:180:1", "0:180:0.9"), ("30:60:1", "30:59.7:0.9"), ("", None)):
    dialog.axes["azimuths_deg"].setText(entry)
    if dialog.use_step.isVisible():
        dialog.use_step.click()
    got = dialog.axes["azimuths_deg"].text()
    say(expected is None or got == expected, f"entry {entry!r:14} becomes {got!r}")
for entry in ("-30:30", "0:21:1, 100:121:1", "0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 30, 90"):
    # One even sweep can't stand for what is entered, or it can't be read yet: nothing to offer.
    dialog.axes["azimuths_deg"].setText(entry)
    offered = dialog.use_step.isVisible()
    if offered:
        dialog.use_step.click()
    say(not offered, f"entry {entry!r} {'becomes ' + repr(dialog.axes['azimuths_deg'].text()) if offered else 'stays, no button'}")
dialog.axes["azimuths_deg"].setText("0:359:1")
for key, entry in (("frequencies_ghz", "0"), ("frequencies_ghz", "-3"), ("frequencies_ghz", "3e400"), ("frequencies_ghz", "1e-9"), ("frequencies_ghz", "5000"),
                   ("elevations_deg", "90"), ("elevations_deg", "-90, 90"), ("azimuths_deg", "0:360:0.004"), ("azimuths_deg", "10"), ("azimuths_deg", "0,1,1")):
    before = dialog.axes[key].text()
    try:
        dialog.axes[key].setText(entry)
        say(True, f"{key} {entry!r}: {dialog.advice.text()!r} | {dialog.run_time.text()!r}")
    except Exception as exc:
        say(False, f"{key} {entry!r}: {type(exc).__name__}: {exc}")
    dialog.axes[key].setText(before)
dialog.reject()

# Closed while the trial looks run.
for mesh in ("plane.stl", "ball.stl"):
    dialog = opened(mesh)
    survey = dialog._survey
    pause(700)
    running, begun = survey.running(), time.perf_counter()
    dialog.reject()
    while survey.running() and time.perf_counter() - begun < 60:
        time.sleep(0.01)
    say(time.perf_counter() - begun < 3.0, f"{mesh}: closed {'while the trial looks ran' if running else 'after they ended'}, they stopped {time.perf_counter() - begun:.2f} s later")

# Another mesh chosen meanwhile: what is said must be its own.
dialog = opened("plane.stl")
pause(300)
first = dialog._survey
dialog.mesh.set_path(str(folder / "box.stl"))
dialog.mesh.editing_finished.emit()
say(wait(lambda: "Takes about" in dialog.run_time.text(), 60) and "3.16 m" in dialog.advice.text(), f"other mesh: {dialog.advice.text()}")
wait(lambda: not first.running(), 30)
pause(400)
say("3.16 m" in dialog.advice.text(), f"after the first survey ended: {dialog.advice.text()}")
dialog.mesh.set_path(str(folder / "missing.stl"))
dialog.mesh.editing_finished.emit()
pause(300)
say(not dialog.advice.isVisible() and "Takes" not in dialog.run_time.text(), f"a mesh that is not there: {dialog.advice.text()!r} | {dialog.run_time.text()!r}")
(folder / "broken.stl").write_bytes(b"solid nothing\nendsolid\n")
dialog.mesh.set_path(str(folder / "broken.stl"))
dialog.mesh.editing_finished.emit()
pause(500)
say("cannot be used" in dialog.advice.text(), f"a broken mesh: {dialog.advice.text()!r}")
dialog.reject()

# How long the window stands still while the trial looks run.
dialog = opened("plane.stl")
longest, last = 0.0, time.perf_counter()


def tick():
    global longest, last
    now = time.perf_counter()
    longest, last = max(longest, now - last), now


timer = QTimer()
timer.timeout.connect(tick)
timer.start(10)
wait(lambda: not dialog._survey.running(), 90)
timer.stop()
surveyed = getattr(dialog._survey, "files", None) or (dialog._survey.mesh,)       # its name since UPD-059
say(longest < 0.5, f"the window stood still for at most {1e3 * longest:.0f} ms while {Path(surveyed[0]).name} was surveyed: {dialog.run_time.text()}")
dialog.reject()
print("threads left:", [thread.name for thread in threading.enumerate() if thread is not threading.main_thread()])
print("ALL RIGHT" if not wrong else f"{wrong} WRONG")
sys.exit(bool(wrong))
