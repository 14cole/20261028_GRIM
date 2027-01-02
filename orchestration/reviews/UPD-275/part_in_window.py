"""part_in_window.py CHECKOUT OUT: "Coat only a part" with "Full wave" in the PO Solver tab.

A box of one solid, without blocks, whose front face is coated by way of a second mesh: what the tab tells, a run, its file
against the same body with the face as a block, a part that covers nothing, and a part that lies beside the skin.
"""
import os
import sys
import tempfile
import time
from pathlib import Path

if sys.platform != "win32":
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
HERE = Path(__file__).resolve().parent
tree, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
sys.path[:0] = [str(tree), str(tree / "tools/GHOST"), str(HERE), str(HERE.parent / "UPD-274"), str(HERE.parent.parent / "checks/full_wave")]


def main():
    import numpy as np
    from PySide6.QtWidgets import QApplication, QFileDialog
    from unittest import mock
    app = QApplication.instance() or QApplication([])
    from bodies import box, write_stl
    from coated_round import coating, write_blocks
    from known import db, solved
    from GRIM_Backend.po.tab import PoSolverTab
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp())
    body = box((-0.1, -0.2, -0.03), (0.1, 0.2, 0.03))
    front = np.isclose(body[:, :, 1].min(axis=1), 0.2)
    write_stl(work / "body.stl", body)
    write_stl(work / "face.stl", body[front])
    write_stl(work / "beside.stl", body[front] + [0.0, 0.05, 0.0])
    ram = coating(str(work), "60+90j")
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

    surveys = lambda: [each for each in (page._survey, page._area_survey) if each is not None]
    ready = lambda: page._survey is not None and not page._reading() and not page._look.isActive() and not any(each.running() for each in surveys())

    def says(what):
        until(ready)
        print(f"{what}: | {page.area_hint.text() if page.area_hint.isVisible() else ''} | {page.run_time.text()} | {Path(page.output.path()).name if page.output.path() else ''} | "
              f"error {page.error.text() if page.error.isVisible() else '-'}", flush=True)

    def part(name):
        with mock.patch.object(QFileDialog, "getOpenFileName", return_value=(str(work / name), "")):
            page.part_button.click()
        until(ready)

    def cover(row, file):
        choice = page.materials.choice(row)
        choice.setCurrentIndex(choice.findText("Material file\u2026"))
        with mock.patch.object(QFileDialog, "getOpenFileName", return_value=(str(file), "")):
            choice.activated.emit(choice.currentIndex())
        until(ready)

    page.mesh._choose(str(work / "body.stl"))
    until(ready)
    page._choose_units("meters")
    for key, text in (("frequencies_ghz", "1.5"), ("azimuths_deg", "0, 30, 60, 90, 120, 150, 180"), ("elevations_deg", "0, 20")):
        page.axes[key].list.setText(text)
        page.axes[key].mode.setCurrentIndex(0)
    until(ready)
    page.full_wave.click()
    says("bare")
    part("face.stl")
    says("a part chosen, not coated yet")
    cover("", ram)
    says("the part coated")
    print("   lines:", page.materials.lines(), "| share", page._full_wave_plan()[0].size.coated)
    page.grab().save(str(out / "part.png"))
    page.solve_button.click()
    until(lambda: not page.job_is_running() and ready())
    run = page.runs.runs[-1]
    print("   run:", run.name, "|", run.state, "|", run.about())
    from GRIM_Backend.datasets.grid import RcsGrid
    grid = RcsGrid.load(run.path)
    mine = grid.rcs[:, :, 0, :2] / np.sqrt(4 * np.pi)       # the grid holds the root of sigma, the file the field in meters
    write_blocks(work / "blocks.exo", body, front.astype(int), ["rest", "face"])
    az, el = [0.0, 30.0, 60.0, 90.0, 120.0, 150.0, 180.0], [0.0, 20.0]
    block = solved(str(work / "blocks.exo"), [1.5], az, el, units="m", block_coatings={"rest": None, "face": ram})[0][:, :, 0, :2]
    bare = solved(str(work / "body.stl"), [1.5], az, el, units="m")[0][:, :, 0, :2]
    off, level = np.abs(db(mine) - db(block)), db(block) - db(block).max()
    where = np.unravel_index(off.argmax(), off.shape)
    print(f"   against the face as a block: {off.max():.2f} dB at most, at azimuth {az[where[0]]:g}, elevation {el[where[1]]:g}, {'VV HH'.split()[where[2]]}, {-level[where]:.0f} dB below the peak; "
          f"within 30 dB of the peak {off[level > -30].max():.2f} dB, field {np.abs(mine - block).max() / np.abs(block).max():.2%} of the strongest; against bare metal {np.abs(db(mine) - db(bare)).max():.1f} dB, field {np.abs(mine - bare).max() / np.abs(block).max():.0%}")
    part("beside.stl")
    says("a part beside the skin")
    page.solve_button.click()
    until(lambda: not page.job_is_running() and ready())
    says("and Solve pressed")
    part("gone.stl")
    says("a part whose file is gone")
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
