"""pictures.py CHECKOUT OUT [THEME;THEME] [WIDExTALL]: PO Solver and Full Wave in the main window with GRIM's example rocket.

For each theme a picture of either tab, with the same mesh, materials and looks and a finished run, and one of either tab
with the left side at its narrowest. Says how wide the tab bar and the left side are, and which texts are cut off.
"""
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
tree, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
HERE = Path(__file__).resolve()
sys.path[:0] = [str(tree), str(tree / "tools/GHOST"), str(tree / "GRIM_Backend/tests"), str(HERE.parents[2] / "checks")]
THEMES = ("Dark", "Colorful", "Neutral Dark", "Windows Classic")
WIDE, TALL = map(int, (sys.argv[4] if len(sys.argv) > 4 else "1400x900").split("x"))


def main():
    from GRIM_Backend.tests import test_plot_window as W
    from PySide6.QtGui import QFontMetrics
    from PySide6.QtWidgets import QApplication, QFileDialog, QPushButton, QSplitter
    from po_method import choose, tab_in

    class One(W.WindowTestCase):
        def runTest(self):
            pass

    One.setUpClass()
    one = One()
    one.setUp()
    app, window = QApplication.instance(), one.window
    window.resize(WIDE, TALL)
    out.mkdir(parents=True, exist_ok=True)
    titles = [window.main_tabs.tabText(i) for i in range(window.main_tabs.count())]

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

    work = Path(tempfile.mkdtemp())
    rocket = work / "rocket.exo"
    shutil.copy(tree / "GRIM_Backend/po/example/rocket.exo", rocket)
    shutil.copy(tree / "GRIM_Backend/po/example/magnetic_100mil.csv", work / "magnetic_100mil.csv")
    QFileDialog.getOpenFileName = staticmethod(lambda *_a, **_k: (str(work / "magnetic_100mil.csv"), ""))

    def ready(page):
        until(lambda: page._survey is not None and not page._reading() and not page._look.isActive() and not page._survey.running())

    def go(name):
        window.main_tabs.setCurrentIndex(titles.index(name))
        rest(0.1)
        return tab_in(window, "full_wave" if name == "Full Wave" else "po").workspace

    def solve(page):
        ready(page)
        page.solve_button.click()
        assert not page.error.isVisible(), page.error.text()
        until(lambda: not page.job_is_running())
        ready(page)

    page = go("PO Solver")
    page.mesh._choose(str(rocket))
    page._choose_units("inches")
    for entry, text in zip(page.axes.values(), ("1, 1.5, 2", "", "0, 10")):
        if text:
            entry.list.setText(text)
            entry.mode.setCurrentIndex(0)
        else:
            entry.set_range(0.0, 359.0, 1.0)
    ready(page)
    choice = page.materials.choice("fins")
    choice.setCurrentIndex(choice.findText("Material file…"))
    choice.activated.emit(choice.currentIndex())
    choose(page, "po_ghost")
    solve(page)
    full = go("Full Wave")
    full.mimic_button.click()
    solve(full)
    for theme in (sys.argv[3].split(";") if len(sys.argv) > 3 and sys.argv[3] else THEMES):
        window._apply_application_palette(theme, persist=False)
        short = theme.replace(" ", "_")
        bar = window.main_tabs.tabBar()
        last = bar.tabRect(bar.count() - 1)
        for name in ("PO Solver", "Full Wave"):
            page = go(name)
            page.canvas.axes.figure.canvas.draw_idle() if hasattr(page.canvas.axes, "figure") else None
            splitter = page.findChild(QSplitter)
            wide = splitter.sizes()
            for narrow in (False, True):
                splitter.setSizes([1, sum(wide) - 1] if narrow else wide)
                rest(1.2)
                window.grab().save(str(out / f"{short}_{name.replace(' ', '_')}{'_narrow' if narrow else ''}.png"))
                cut = [b.text() for b in page.findChildren(QPushButton) if b.isVisible() and b.text() and b.width() < QFontMetrics(b.font()).horizontalAdvance(b.text()) + 6]
                print(f"{theme}, {name}{', narrow' if narrow else ''}: tab bar {last.right() + 1} px of {bar.width()}, left side {splitter.sizes()}, "
                      f"buttons cut off: {cut or 'none'}, {page.run_time.text()}", flush=True)
            splitter.setSizes(wide)
    shutil.rmtree(work, ignore_errors=True)
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
