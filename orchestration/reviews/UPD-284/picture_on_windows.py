"""picture_on_windows.py CHECKOUT [FOLDER] [THEME]: both solver tabs of GRIM, photographed from the screen.

GRIM's example rocket in the maximized main window, its fins coated. It is entered and solved in the PO Solver tab, by PO
with GHOST's round body. Then the Full Wave tab is opened, its button "Mimic PO tab setup" is clicked with the mouse, and
Solve. One picture of either tab. They go to FOLDER, or into the log as base64. Meant for a runner: it sets the screen to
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
    from PySide6.QtWidgets import QApplication, QFileDialog
    from po_method import choose, tab_in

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
    tabs = window.main_tabs
    names = [tabs.tabText(i) for i in range(tabs.count())]
    print(QSysInfo.prettyProductName(), "| style", app.style().name(), "| screen", app.primaryScreen().size().toTuple(), "x", app.devicePixelRatio(), "| tabs", names)
    work = Path(tempfile.mkdtemp())
    for name in ("rocket.exo", "magnetic_100mil.csv"):
        shutil.copy(tree / "GRIM_Backend/po/example" / name, work / name)
    os.chdir(work)
    QFileDialog.getOpenFileName = staticmethod(lambda *_a, **_k: (str(work / "magnetic_100mil.csv"), ""))

    def go(name):
        """Click the tab with the mouse, as a person does."""
        QTest.mouseClick(tabs.tabBar(), Qt.MouseButton.LeftButton, pos=tabs.tabBar().tabRect(names.index(name)).center())
        rest(0.3)
        print("tab:", tabs.tabText(tabs.currentIndex()))
        return tab_in(window, "full_wave" if name == "Full Wave" else "po").workspace

    def ready(page):
        return (page._survey is not None and not page._reading() and not page._look.isActive()
                and page._survey.good_to_ghz is not None and not page._survey.running())

    def solve(page):
        print("ready:", until(lambda: ready(page)), "|", page.mesh_size.text(), "|", page.mesh_hint.text(), "|", page.run_time.text())
        begun = time.monotonic()
        QTest.mouseClick(page.solve_button, Qt.MouseButton.LeftButton)
        print("error:", page.error.isVisible() and page.error.text(), "| solved:", until(lambda: not page.job_is_running(), 900.0),
              [(run.name, run.state, run.looks()) for run in page.runs.runs], f"{time.monotonic() - begun:.0f} s")
        until(lambda: ready(page))

    def photograph(name):
        QCursor.setPos(window.mapToGlobal(QPoint(window.width() // 2, 8)))
        rest(2.0)
        shot = app.primaryScreen().grabWindow(0)
        target = (folder or Path(tempfile.gettempdir())) / f"{name}.png"
        target.parent.mkdir(parents=True, exist_ok=True)
        shot.save(str(target))
        print(target.name, shot.size().toTuple(), target.stat().st_size, "bytes")
        if not folder:
            print(f"PICTURE {target.name}")
            text = base64.b64encode(target.read_bytes()).decode()
            for at in range(0, len(text), 900):
                print("B64 " + text[at:at + 900])

    page = go("PO Solver")
    page.mesh._choose(str(work / "rocket.exo"))
    page._choose_units("inches")
    for entry, text in zip(page.axes.values(), ("2", None, "0")):
        entry.mode.setCurrentIndex(1 if text is None else 0)
        entry.set_range(0, 360, 1) if text is None else entry.list.setText(text)
    until(lambda: ready(page))
    choice = page.materials.choice("fins")
    choice.setCurrentIndex(choice.findText("Material file…"))
    choice.activated.emit(choice.currentIndex())
    print("method:", choose(page, "po_ghost"))
    solve(page)
    photograph("po_solver_tab")
    page = go("Full Wave")
    print("button:", page.mimic_button.text(), page.mimic_button.isEnabled())
    QTest.mouseClick(page.mimic_button, Qt.MouseButton.LeftButton)
    solve(page)
    photograph("full_wave_tab")
    print("window:", window.geometry().getRect(), "at least", window.minimumSizeHint().toTuple(), "| free on the screen:", app.primaryScreen().availableGeometry().getRect())
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
