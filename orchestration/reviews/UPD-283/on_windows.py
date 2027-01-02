"""on_windows.py CHECKOUT [FOLDER] [THEME;THEME]: how the open lists of the PO Solver tab look on a real screen.

GRIM's example rocket in the main window; "Mesh units", which GRIM had before, and "Method" are opened with a click, the
pointer rests on the second entry, and the screen itself is photographed. Pictures go to FOLDER, or into the log as base64.
"""
import base64
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

if sys.platform == "win32":
    os.environ["QT_QPA_PLATFORM"] = "windows"            # the tests' helper would take "offscreen"
tree = Path(sys.argv[1]).resolve()
folder = Path(sys.argv[2]) if len(sys.argv) > 2 else None
here = Path(__file__).resolve()
sys.path[:0] = [str(tree), str(tree / "tools/GHOST"), str(tree / "GRIM_Backend/tests"), str(here.parents[2] / "checks")]


def main():
    from GRIM_Backend.tests import test_plot_window as W
    from PySide6.QtCore import QSysInfo, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication

    class One(W.WindowTestCase):
        def runTest(self):
            pass

    one = One()
    One.setUpClass()
    one.setUp()
    app, window = QApplication.instance(), one.window
    window.resize(1000, 700)
    window.move(0, 0)
    window.show()
    names = [window.main_tabs.tabText(i) for i in range(window.main_tabs.count())]
    window.main_tabs.setCurrentIndex(names.index("PO Solver"))
    print(QSysInfo.prettyProductName(), "| style", app.style().name(), "| platform", app.platformName(), "| screen", app.primaryScreen().size().toTuple())

    def rest(seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            app.processEvents()
            time.sleep(0.01)

    while getattr(window.po_solver, "workspace", None) is None:
        rest(0.05)
    page = window.po_solver.workspace
    rocket = Path(tempfile.mkdtemp()) / "rocket.exo"
    shutil.copy(tree / "GRIM_Backend/po/example/rocket.exo", rocket)
    page.mesh._choose(str(rocket))
    while page._survey is None or page._reading() or page._survey.running():
        rest(0.1)
    for theme in (sys.argv[3] if len(sys.argv) > 3 else "Dark;Colorful;Neutral Dark;Windows Classic").split(";"):
        window._apply_application_palette(theme, persist=False)
        rest(1.5)
        for name, box in (("units", page.units), ("method", getattr(page, "method", None))):
            if box is None:
                continue
            QTest.mouseClick(box, Qt.MouseButton.LeftButton)
            rest(0.8)
            view = box.view()
            QTest.mouseMove(view.viewport(), view.visualRect(box.model().index(1, 0)).center())
            rest(0.6)
            shot = app.primaryScreen().grabWindow(0, 0, 0, 600, 420)
            print(theme, name, "open" if view.isVisible() else "NOT OPEN", "| the entry under the pointer is the current one:", view.currentIndex().row() == 1)
            title = f"{theme.replace(' ', '_')}_{name}.png"
            target = (folder or Path(tempfile.gettempdir())) / title
            target.parent.mkdir(parents=True, exist_ok=True)
            shot.save(str(target))
            if not folder:
                print(f"PICTURE {title}")
                text = base64.b64encode(target.read_bytes()).decode()
                for at in range(0, len(text), 900):
                    print("B64 " + text[at:at + 900])
            QTest.keyClick(view, Qt.Key.Key_Escape)
            rest(0.5)
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
