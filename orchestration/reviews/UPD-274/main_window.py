"""main_window.py CHECKOUT OUT [coated]: a full-wave result in the rest of GRIM, with pictures in OUT.

The example rocket solved in full wave in the PO Solver tab of the main window; then "Use these settings" of the finished
run, the file opened again, the same file as the body in Assembly with the words there, "Show in Plotting", all four
themes, and a run by physical optics afterward with the settings that came back. With "coated" the fins get a coating.
"""
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
tree, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
sys.path[:0] = [str(tree), str(tree / "tools/GHOST"), str(tree / "GRIM_Backend/tests")]


def main():
    from GRIM_Backend.tests import test_plot_window as W
    from PySide6.QtWidgets import QApplication, QFileDialog, QLabel, QPushButton
    from unittest import mock

    class One(W.WindowTestCase):
        def runTest(self):
            pass

    one = One()
    One.setUpClass()
    one.setUp()
    app, window = QApplication.instance(), one.window
    window.resize(1500, 950)
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp())
    names = [window.main_tabs.tabText(i) for i in range(window.main_tabs.count())]
    print("tabs:", names)
    window.main_tabs.setCurrentIndex(names.index("PO Solver"))

    def until(done, limit=300.0):
        begun = time.perf_counter()
        while not done():
            app.processEvents()
            time.sleep(0.01)
            if time.perf_counter() - begun > limit:
                raise SystemExit("WRONG: waited too long")

    def rest(seconds=1.2):
        end = time.perf_counter() + seconds
        until(lambda: time.perf_counter() > end)

    until(lambda: getattr(window.po_solver, "workspace", None) is not None)
    page = window.po_solver.workspace
    sys.path.insert(1, str(Path(__file__).resolve().parents[2] / "checks"))
    from po_method import with_boxes
    with_boxes(page)             # the "Method" list, since UPD-283
    ready = lambda: (page._survey is not None and not page._reading() and not page._look.isActive() and not page._survey.running())
    shutil.copy(tree / "GRIM_Backend/po/example/rocket.exo", work / "rocket.exo")
    page.mesh._choose(str(work / "rocket.exo"))
    page._choose_units("inches")
    page.axes["frequencies_ghz"].list.setText("1, 1.5")
    page.axes["azimuths_deg"].set_range(0.0, 359.0, 1.0)
    page.axes["elevations_deg"].list.setText("0, 10")
    for key in ("frequencies_ghz", "elevations_deg"):
        page.axes[key].mode.setCurrentIndex(0)
    until(ready)
    page.full_wave.click()
    if "coated" in sys.argv[3:]:
        choice = page.materials.choice("fins")
        choice.setCurrentIndex(choice.findText("Material file\u2026"))
        with mock.patch.object(QFileDialog, "getOpenFileName", return_value=(str(tree / "GRIM_Backend/po/example/magnetic_100mil.csv"), "")):
            choice.activated.emit(choice.currentIndex())
    until(ready)
    print("before:", page.run_time.text(), "|", Path(page.output.path()).name)
    page.solve_button.click()
    print("error:", page.error.text() if page.error.isVisible() else "-")
    until(lambda: not page.job_is_running())
    until(ready)
    run = page.runs.runs[-1]
    print("run:", run.name, "|", run.state, "|", run.path)
    print("details:", repr(run.tip()))
    made = Path(run.path)

    page.full_wave.setChecked(False)
    page.axes["frequencies_ghz"].list.setText("3")
    until(ready)
    page.runs.select(run)
    page.runs.use_button.click()
    until(ready)
    print("Use these settings: full wave", page.full_wave.isChecked(), "| frequencies", page._entered("frequencies_ghz"), "| name", Path(page.output.path()).name)

    page.full_wave.setChecked(False)
    page.open_result(str(made))
    until(ready)
    opened = page.runs.runs[-1]
    print("opened:", len(page.runs.runs), "runs;", opened.name, "|", opened.state)
    page.runs.select(opened)
    page.runs.use_button.click()
    until(ready)
    print("its settings: full wave", page.full_wave.isChecked(), "GHOST", page.round_body.isChecked(), "| frequencies", page._entered("frequencies_ghz"))

    page.runs.select(opened)
    page.plotting_button.click()
    rest(2.0)
    print("Show in Plotting: now on tab", names[window.main_tabs.currentIndex()], "| datasets",
          [window.table.item(row, 0).text() for row in range(window.table.rowCount())], "|", window.status.currentMessage())
    window.grab().save(str(out / "plotting.png"))
    window.main_tabs.setCurrentIndex(names.index("PO Solver"))
    rest(0.5)

    for theme in ("Colorful", "Dark", "Neutral Dark", "Windows Classic"):
        window._apply_application_palette(theme, persist=False)
        rest()
        window.grab().save(str(out / f"tab_{theme.replace(' ', '_')}.png"))
    window._apply_application_palette("Dark", persist=False)

    print("buttons:", [button.text() for button in page.findChildren(QPushButton) if button.text() and button.isVisible()])
    page.runs.select(opened)
    page.assembly_button.click()
    rest()
    print("now on tab:", names[window.main_tabs.currentIndex()])
    panel = window.feature_assembly_panel
    words = sorted({label.text() for label in panel.findChildren(QLabel) if "olved" in label.text() or "stimate" in label.text() or "full wave" in label.text().lower()}
                   | {each.toolTip() for each in panel.findChildren(QLabel) if "olved" in each.toolTip() or "full wave" in each.toolTip().lower()})
    print("Assembly says:", words)
    window.grab().save(str(out / "assembly.png"))
    for button in panel.findChildren(QPushButton):
        if button.text().startswith("Build"):
            print("  ", button.text(), "enabled", button.isEnabled())
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
