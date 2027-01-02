"""picture_on_windows.py CHECKOUT [FOLDER] [THEME]: the PO Solver tab with its "Method" list open, photographed from the screen.

GRIM's example rocket in the maximized main window, solved once by PO with GHOST's round body. One picture with the list
open and one with it closed. They go to FOLDER, or into the log as base64. Meant for a runner: it sets the screen to
1920 x 1080 and draws GRIM at one and a quarter of its size.
"""
import base64
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

if sys.platform == "win32":
    os.environ["QT_QPA_PLATFORM"] = "windows"            # the tests' helper would take "offscreen"
    done = subprocess.run(["powershell", "-NoProfile", "-Command", "Set-DisplayResolution -Width 1920 -Height 1080 -Force"], capture_output=True, text=True)
    print("screen set:", done.returncode, done.stdout.strip()[-200:], done.stderr.strip()[:300])
    time.sleep(3)
os.environ["QT_SCALE_FACTOR"] = "1.25"
tree = Path(sys.argv[1]).resolve()
folder = Path(sys.argv[2]) if len(sys.argv) > 2 else None
here = Path(__file__).resolve()
sys.path[:0] = [str(tree), str(tree / "tools/GHOST"), str(tree / "GRIM_Backend/tests"), str(here.parents[2] / "checks")]


def main():
    from GRIM_Backend.tests import test_plot_window as W
    from PySide6.QtCore import QPoint, QSysInfo, Qt
    from PySide6.QtGui import QCursor
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from po_method import choose

    class One(W.WindowTestCase):
        def runTest(self):
            pass

    one = One()
    One.setUpClass()
    one.setUp()
    app, window = QApplication.instance(), one.window

    def until(ready, limit=300.0):
        end = time.monotonic() + limit
        while not ready() and time.monotonic() < end:
            app.processEvents()
            time.sleep(0.01)
        return ready()

    def rest(seconds):
        end = time.monotonic() + seconds
        until(lambda: time.monotonic() > end)

    window._apply_application_palette(sys.argv[3] if len(sys.argv) > 3 else "Dark", persist=False)
    window.move(0, 0)
    window.resize(app.primaryScreen().availableGeometry().size())       # for a screen without a window manager
    window.showMaximized()
    names = [window.main_tabs.tabText(i) for i in range(window.main_tabs.count())]
    window.main_tabs.setCurrentIndex(names.index("PO Solver"))
    until(lambda: getattr(window.po_solver, "workspace", None) is not None)
    page = window.po_solver.workspace
    print(QSysInfo.prettyProductName(), "| style", app.style().name(), "| screen", app.primaryScreen().size().toTuple(), "x", app.devicePixelRatio())
    rocket = Path(tempfile.mkdtemp()) / "rocket.exo"
    shutil.copy(tree / "GRIM_Backend/po/example/rocket.exo", rocket)
    os.chdir(rocket.parent)
    page.mesh._choose(str(rocket))
    page._choose_units("inches")
    for entry, text in zip(page.axes.values(), ("3", None, "0")):
        entry.mode.setCurrentIndex(1 if text is None else 0)
        entry.set_range(0, 180, 1) if text is None else entry.list.setText(text)

    def ready():
        return (page._survey is not None and not page._reading() and not page._look.isActive()
                and page._survey.good_to_ghz is not None and not page._survey.running())

    print("ready:", until(ready), "|", page.mesh_size.text(), "|", page.mesh_hint.text())
    print("method:", choose(page, "po_ghost"))
    until(ready)
    page.solve_button.click()
    print("error:", page.error.isVisible() and page.error.text(), "| solved:", until(lambda: not page.job_is_running(), 600.0), [(run.state, run.looks()) for run in page.runs.runs])
    until(ready)
    rest(2.0)
    print("window:", window.geometry().getRect(), "at least", window.minimumSizeHint().toTuple(), "| free on the screen:", app.primaryScreen().availableGeometry().getRect())
    for name in ("open", "closed"):
        if name == "open":
            QCursor.setPos(page.method.mapToGlobal(QPoint(page.method.width() // 2, page.method.height() // 2)))
            QTest.mouseClick(page.method, Qt.MouseButton.LeftButton)
            rest(1.5)
            print("open:", page.method.view().isVisible())
        else:
            QTest.keyClick(page.method.view(), Qt.Key.Key_Escape)
            QCursor.setPos(window.mapToGlobal(QPoint(window.width() // 2, 8)))
            rest(1.5)
        shot = app.primaryScreen().grabWindow(0)
        target = (folder or Path(tempfile.gettempdir())) / f"method_{name}.png"
        target.parent.mkdir(parents=True, exist_ok=True)
        shot.save(str(target))
        print(target.name, shot.size().toTuple(), target.stat().st_size, "bytes")
        if not folder:
            print(f"PICTURE {target.name}")
            text = base64.b64encode(target.read_bytes()).decode()
            for at in range(0, len(text), 900):
                print("B64 " + text[at:at + 900])
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
