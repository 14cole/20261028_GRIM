"""in_window.py CHECKOUT OUT: coatings with "Full wave" in the PO Solver tab, used as a person would, with pictures in OUT.

The example rocket: what the tab says bare, coated all over, coated on one block, with two coatings, and with a coated area;
a coating whose file does not cover the frequency; the time and the memory of each run against what was told; what the run
and the file say afterward; a coated run that is canceled; and the same settings brought back from the file.
"""
import json
import multiprocessing
import os
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

if sys.platform != "win32":
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
tree, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
sys.path[:0] = [str(tree), str(tree / "tools/GHOST")]


def main():
    import numpy as np
    import psutil
    from PySide6.QtWidgets import QApplication, QFileDialog
    from unittest import mock
    app = QApplication.instance() or QApplication([])
    from GRIM_Backend.po.tab import PoSolverTab
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp())
    tab = PoSolverTab()
    tab.ensure_loaded()
    tab.resize(1400, 900)
    tab.show()
    page = tab.workspace
    sys.path.insert(1, str(Path(__file__).resolve().parents[2] / "checks"))
    from po_method import with_boxes
    with_boxes(page)             # the "Method" list, since UPD-283

    def until(done, limit=900.0):
        begun = time.perf_counter()
        while not done():
            app.processEvents()
            time.sleep(0.01)
            if time.perf_counter() - begun > limit:
                raise SystemExit("WRONG: waited too long")
        return time.perf_counter() - begun

    ready = lambda: (page._survey is not None and not page._reading() and not page._look.isActive() and not page._survey.running())

    def says(what):
        until(ready)
        hint = page.mesh_hint.text() if page.mesh_hint.isVisible() else ""
        print(f"{what}: | {hint} | {page.run_time.text()} | {Path(page.output.path()).name if page.output.path() else ''} | "
              f"box {'checked' if page.full_wave.isChecked() else 'unchecked'} | error {page.error.text() if page.error.isVisible() else '-'}", flush=True)

    def frequency(text):
        page.axes["frequencies_ghz"].list.setText(text)
        page.axes["frequencies_ghz"].mode.setCurrentIndex(0)
        until(ready)

    def cover(row, file):
        """Choose a file, or metal, for a row of the materials."""
        choice = page.materials.choice(row)
        choice.setCurrentIndex(choice.findText("Metal (PEC)" if file is None else "Material file\u2026"))
        with mock.patch.object(QFileDialog, "getOpenFileName", return_value=(str(file), "")):
            choice.activated.emit(choice.currentIndex())
        until(ready)

    most = [0.0]

    def watch(stop):
        while not stop.wait(0.05):
            for child in psutil.Process().children(recursive=True):
                try:
                    most[0] = max(most[0], child.memory_info().rss / 1e9)
                except psutil.Error:
                    pass

    def run(name):
        until(ready)
        told, most[0], stop = page.run_time.text(), 0.0, threading.Event()
        threading.Thread(target=watch, args=(stop,), daemon=True).start()
        page.solve_button.click()
        if page.error.isVisible():
            stop.set()
            return print("   Solve says:", page.error.text(), flush=True)
        took = until(lambda: not page.job_is_running())
        stop.set()
        until(ready)
        last = page.runs.runs[-1]
        with np.load(last.path, allow_pickle=False) as file:
            record = json.loads(str(file["component_provenance_json"]))
        print(f"   told {told!r}; took {took:.1f} s, {most[0]:.2f} GB, {record['unknowns']:,} unknowns, {100 * record.get('coated_share', 0):.0f}% coated: {last.name} | {last.state} | "
              f"{last.looks()} | {last.tip()!r}", flush=True)
        tab.grab().save(str(out / f"{name}.png"))

    shutil.copy(tree / "GRIM_Backend/po/example/rocket.exo", work / "rocket.exo")
    ram, foam = (tree / f"GRIM_Backend/po/example/{name}_100mil.csv" for name in ("magnetic", "dielectric"))
    page.mesh._choose(str(work / "rocket.exo"))
    page._choose_units("inches")
    page.axes["azimuths_deg"].set_range(0.0, 359.0, 1.0)
    page.axes["elevations_deg"].list.setText("0")
    page.axes["elevations_deg"].mode.setCurrentIndex(0)
    frequency("1.5")
    rows = list(page.materials.lines())
    print("materials:", rows)
    page.full_wave.click()
    says("bare, Full wave")
    run("bare")
    for row in rows:
        cover(row, ram)
    says("coated all over")
    print("   hover text of the box:", page.full_wave.toolTip().replace("\n", " / "))
    run("all_over")
    for row in rows:
        cover(row, None)
    says("bare again")
    cover("nose", ram)
    says("nose coated")
    run("nose")
    cover("fins", foam)
    says("nose and fins, two coatings")
    run("two_coatings")
    frequency("0.5")
    says("0.5 GHz, which the files do not cover")
    run("not_covered")
    frequency("1, 2, 3, 4, 5")
    says("1 to 5 GHz, two coatings")
    for row in rows:
        cover(row, ram)
    says("1 to 5 GHz, coated all over")
    page.solve_button.click()
    says("1 to 5 GHz, coated all over, Solve pressed")
    tab.grab().save(str(out / "too_much.png"))
    if page.job_is_running():
        page.runs.select(page.runs.runs[-1])
        page.runs.remove_button.click()
        until(lambda: not page.job_is_running())
    frequency("2")
    page.error.hide()
    before = sorted(each.name for each in work.iterdir())
    page.solve_button.click()
    begun = time.perf_counter()
    until(lambda: time.perf_counter() - begun > 25 or not page.job_is_running())
    page.runs.select(page.runs.runs[-1])
    page.runs.remove_button.click()
    ended = until(lambda: not page.job_is_running())
    print(f"coated run canceled after 25 s: ended after {ended:.2f} s, new files {sorted(set(each.name for each in work.iterdir()) - set(before))}, "
          f"processes left {[each.name for each in multiprocessing.active_children()]}", flush=True)
    until(ready)
    for row in rows:
        cover(row, None)
    frequency("1")
    page.full_wave.setChecked(False)
    two = next(each for each in sorted(work.glob("*.grim")) if "two" in each.name or each.name.count("_") >= 3)
    page.open_result(str(two))
    page.runs.use_button.click()
    until(ready)
    says(f"settings of {two.name} again")
    print("   materials:", {key: Path(value).name if value else None for key, value in page.materials.materials().items()}, "| files:", sorted(each.name for each in work.iterdir()))
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
