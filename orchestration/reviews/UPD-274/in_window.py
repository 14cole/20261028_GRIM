"""in_window.py CHECKOUT OUT [texts;cancel;meshes]: the check box "Full wave" of the PO Solver tab, used as a person would, with pictures in OUT.

The example rocket: what the tab says before the box is checked and after, a run by physical optics and one in full wave
with the time they take, frequencies that need too much memory, a coating, a mesh with a hole, a run that is canceled
while its matrix is filled and one while it is solved, and what is left in the folder and of processes.
"""
import multiprocessing
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
tree, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
sys.path[:0] = [str(tree), str(tree / "tools/GHOST"), str(Path(__file__).resolve().parents[2] / "checks/full_wave")]


def main():
    from PySide6.QtWidgets import QApplication, QFileDialog
    from unittest import mock
    from bodies import odd_meshes, write_stl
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

    def until(done, limit=600.0):
        begun = time.perf_counter()
        while not done():
            app.processEvents()
            time.sleep(0.01)
            if time.perf_counter() - begun > limit:
                raise SystemExit("WRONG: waited too long")
        return time.perf_counter() - begun

    ready = lambda: (page._survey is not None and not page._reading() and not page._look.isActive() and not page._survey.running())

    def enter(frequencies, azimuths="0:359:1", elevations="0"):
        for entry, text in zip(page.axes.values(), (frequencies, azimuths, elevations)):
            if ":" in text:
                entry.set_range(*map(float, text.split(":")))
            else:
                entry.list.setText(text)
                entry.mode.setCurrentIndex(0)
        until(ready)

    def says(what):
        until(ready)
        hint = page.mesh_hint.text() if page.mesh_hint.isVisible() else ""
        print(f"{what}: | {page.mesh_size.text()} | {hint} | {page.run_time.text()} | {Path(page.output.path()).name if page.output.path() else ''} | "
              f"box {'on' if page.full_wave.isEnabled() else 'off'} {'checked' if page.full_wave.isChecked() else 'unchecked'}, GHOST "
              f"{'on' if page.round_body.isEnabled() else 'off'} {'checked' if page.round_body.isChecked() else 'unchecked'}, bounces "
              f"{'on' if page.advanced.button.isEnabled() else 'off'} | error {page.error.text() if page.error.isVisible() else '-'}", flush=True)

    def picture(name):
        until(ready)
        tab.grab().save(str(out / f"{name}.png"))

    def run():
        page.solve_button.click()
        if page.error.isVisible():
            return print("   Solve says:", page.error.text(), flush=True)
        took = until(lambda: not page.job_is_running())
        until(ready)
        last = page.runs.runs[-1]
        print(f"   run took {took:.1f} s: {last.name} | {last.state} | {last.looks()} | {last.tip()!r}", flush=True)

    parts = sys.argv[3].split(";") if len(sys.argv) > 3 else ["texts", "cancel", "meshes"]
    shutil.copy(tree / "GRIM_Backend/po/example/rocket.exo", work / "rocket.exo")
    page.mesh._choose(str(work / "rocket.exo"))
    page._choose_units("inches")
    if "texts" in parts:
        enter("2")
        says("rocket, 2 GHz")
        run()
        page.full_wave.click()
        says("Full wave checked")
        print("   tooltip:", page.full_wave.toolTip().replace("\n", " / "))
        picture("checked")
        run()
        picture("solved")
        for row in range(page.runs.table.rowCount()):                       # both beside each other
            page.runs.table.item(row, 0).setCheckState(type(page.runs.table.item(row, 0).checkState()).Checked)
        until(ready)
        picture("both")
        for text in ("4", "6", "1:3:0.5", "20", "9", "0.3"):
            enter(text)
            says(f"{text} GHz")
        page.solve_button.click()
        picture("small")
        until(lambda: not page.job_is_running())
        enter("20")
        page.solve_button.click()
        says("20 GHz, Solve pressed")
        picture("too_much")
        enter("2")
        page.round_body.click()
        says("GHOST checked instead")
        page.full_wave.click()
        says("Full wave again")
        ram = tree / "GRIM_Backend/po/example/magnetic_100mil.csv"
        choice = page.materials.choice(list(page.materials.lines())[0])
        choice.setCurrentIndex(choice.findText("Material file\u2026"))
        with mock.patch.object(QFileDialog, "getOpenFileName", return_value=(str(ram), "")):
            choice.activated.emit(choice.currentIndex())
        until(ready)
        page.solve_button.click()
        says("coated, Solve pressed")
        choice = page.materials.choice(list(page.materials.lines())[0])
        choice.setCurrentIndex(choice.findText("Metal (PEC)"))
        choice.activated.emit(choice.currentIndex())
        until(ready)
    if "cancel" in parts:
        page.full_wave.setChecked(False)
        page.full_wave.click()
        until(ready)
        processes = lambda: [each.name for each in multiprocessing.active_children() if each.name == "grim-full-wave"]
        for name, ghz, wait in (("while it starts", "6", 0.5), ("the matrix is filled", "6", 25.0), ("the factors are made", "6", 110.0)):
            enter(ghz)
            before = sorted(each.name for each in work.iterdir())
            page.solve_button.click()
            begun = time.perf_counter()
            until(processes, 60)
            if name.endswith("starts"):                                 # a second one that waits
                enter("2")
                page.solve_button.click()
                says("2 GHz while 6 GHz goes on")
                print("   runs:", [(run.name, run.state) for run in page.runs.runs])
                page.runs.select(page.runs.runs[-1])
                page.runs.remove_button.click()
                print("   the waiting one canceled:", [(run.name, run.state) for run in page.runs.runs])
            while time.perf_counter() - begun < wait and page.job_is_running():
                app.processEvents()
                time.sleep(0.01)
            run_now = page.runs.runs[-1]
            page.runs.select(run_now)
            shown = page.runs.table.item(page.runs.runs.index(run_now), 4).text()
            picture_name = "running_" + name.split()[-1]
            tab.grab().save(str(out / f"{picture_name}.png"))
            page.runs.remove_button.click()
            ended = until(lambda: not page.job_is_running())
            until(ready)
            print(f"canceled ({name}, after {time.perf_counter() - begun - ended:.0f} s): State {shown}, ended after {ended:.2f} s, runs left "
                  f"{[(run.name, run.state) for run in page.runs.runs]}, new files {sorted(set(each.name for each in work.iterdir()) - set(before))}, "
                  f"processes left {processes()}", flush=True)
    if "meshes" in parts:
        for name in ("can_without_lid", "fins_go_into_can", "two_balls_apart"):
            write_stl(work / f"{name}.stl", odd_meshes()[name])
            page.mesh._choose(str(work / f"{name}.stl"))
            page._choose_units("meters")
            says(name)
            print("   tooltip:", page.full_wave.toolTip().replace("\n", " / "))
        page.open_result(str(work / "rocket_full_wave.grim"))
        page.runs.use_button.click()
        says("entries of the full-wave result again")
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
