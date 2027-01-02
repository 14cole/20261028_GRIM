"""pictures.py CHECKOUT OUT [THEME;THEME]: the PO Solver tab in the main window with the "Method" list open, in each theme.

For each theme two pictures: GRIM's example rocket with Full wave chosen, and the left side at its narrowest with the
same rocket after it lost a triangle, so that Full wave is gray and the line under the units says what has changed.
The open list is a window of its own, which a grab of the main window leaves out: it is painted where it stood.
"""
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
tree, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
sys.path[:0] = [str(tree), str(tree / "tools/GHOST"), str(tree / "GRIM_Backend/tests"),
                str(Path(__file__).resolve().parents[2] / "checks"), str(Path(__file__).resolve().parents[2] / "checks/full_wave")]
THEMES = ("Dark", "Colorful", "Neutral Dark", "Windows Classic")


def main():
    import numpy as np
    from GRIM_Backend.tests import test_plot_window as W
    from GRIM_Backend.geometry.surface import read_surface_blocks
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtGui import QPainter
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QSplitter
    from bodies import write_stl
    from po_method import choose, chosen

    class One(W.WindowTestCase):
        def runTest(self):
            pass

    one = One()
    One.setUpClass()
    one.setUp()
    app, window = QApplication.instance(), one.window
    window.resize(1400, 860)
    out.mkdir(parents=True, exist_ok=True)
    names = [window.main_tabs.tabText(i) for i in range(window.main_tabs.count())]
    window.main_tabs.setCurrentIndex(names.index("PO Solver"))

    def until(done, limit=300.0):
        begun = time.perf_counter()
        while not done():
            app.processEvents()
            time.sleep(0.01)
            if time.perf_counter() - begun > limit:
                raise SystemExit("WRONG: waited too long")

    def rest(seconds):
        end = time.perf_counter() + seconds
        until(lambda: time.perf_counter() > end)

    until(lambda: getattr(window.po_solver, "workspace", None) is not None)
    page = window.po_solver.workspace
    work = Path(tempfile.mkdtemp())
    rocket, hole = work / "rocket.exo", work / "rocket.stl"
    shutil.copy(tree / "GRIM_Backend/po/example/rocket.exo", rocket)
    write_stl(str(hole), np.asarray(read_surface_blocks(str(rocket))[0])[1:])

    def ready():
        until(lambda: page._survey is not None and not page._reading() and not page._look.isActive() and not page._survey.running())
        rest(1.5)

    def grab(name, row):
        """The window with the open list; the pointer rests on this row."""
        QTest.mouseClick(page.method, Qt.MouseButton.LeftButton)
        view = page.method.view()
        until(view.isVisible, 5)
        place = view.visualRect(page.method.model().index(row, 0)).center()
        QTest.mouseMove(view.viewport(), place)
        rest(0.6)
        listed = view.window()
        whole, piece = window.grab(), listed.grab()
        at = window.mapFromGlobal(listed.mapToGlobal(QPoint(0, 0)))
        painter = QPainter(whole)
        painter.drawPixmap(at, piece)
        painter.end()
        whole.save(str(out / f"{name}.png"))
        QTest.keyClick(view, Qt.Key.Key_Escape)
        rest(0.3)
        left = page.findChild(QSplitter).sizes() if page.findChild(QSplitter) else ""
        print(f"{name}: method {chosen(page)}, list {page.method.width()} px wide, its entries {listed.width()} px, left side {left}, "
              f"line {page.mesh_hint.text() if page.mesh_hint.isVisible() else ''!r}", flush=True)

    for theme in (sys.argv[3].split(";") if len(sys.argv) > 3 else THEMES):
        window._apply_application_palette(theme, persist=False)
        page.mesh._choose(str(rocket))
        page._choose_units("inches")
        for entry, text in zip(page.axes.values(), ("1, 1.5", "0:359:1", "0, 10")):
            if ":" in text:
                entry.set_range(*map(float, text.split(":")))
            else:
                entry.list.setText(text)
                entry.mode.setCurrentIndex(0)
        choose(page, "full_wave")
        ready()
        short = theme.replace(" ", "_")
        grab(f"{short}_rocket", 2)
        page.mesh._choose(str(hole))
        ready()
        splitter = page.findChild(QSplitter)
        before = splitter.sizes()
        splitter.setSizes([1, sum(before) - 1])
        ready()
        grab(f"{short}_narrow", 2)
        splitter.setSizes(before)
    sys.stdout.flush()
    shutil.rmtree(work, ignore_errors=True)
    os._exit(0)


if __name__ == "__main__":
    main()
