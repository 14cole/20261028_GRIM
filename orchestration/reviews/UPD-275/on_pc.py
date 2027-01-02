"""on_pc.py CHECKOUT [new=1]: full wave in its tab on a real PC, about two minutes.

The example rocket at 1.5 GHz from nose to tail, in bare metal and coated all over: the levels against the ones that the
reviews found, the time and the memory against what the tab tells before; and a coated run that is canceled. With new=1 it
prints the levels to compare with. It works in a temporary folder and changes nothing in GRIM. PICTURES names the folder for
the picture.
"""
import os
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

if sys.platform != "win32":
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
tree = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(tree), str(tree / "tools/GHOST")]
AZIMUTHS = [90.0, 100.0, 120.0, 140.0, 160.0, 180.0, 200.0, 220.0, 240.0, 270.0]
# dBsm, [VV, HH] at each azimuth, as this script found them on Linux with `main` 4b2e81a6 (UPD-278 and 279)
LEVELS = {
    "bare metal": [[-6.25, -6.25], [-9.43, -7.13], [-9.69, -19.16], [-13.27, -19.23], [-16.74, -10.99], [6.64, 5.1], [-9.64, -7.67], [-14.86, -8.56], [-13.99, -11.16], [-10.61, -10.6]],
    "coated all over": [[-10.91, -10.9], [-12.73, -33.48], [-11.78, -11.44], [-12.56, -17.97], [-19.63, -13.11], [4.59, 4.67], [-17.03, -11.44], [-19.25, -10.22], [-16.16, -17.66], [-16.69, -16.67]],
}


def main():
    import multiprocessing
    import numpy as np
    import psutil
    from PySide6.QtWidgets import QApplication, QFileDialog
    from unittest import mock
    app = QApplication.instance() or QApplication([])
    from GRIM_Backend.datasets.grid import RcsGrid
    sys.path.insert(1, str(Path(__file__).resolve().parents[2] / "checks"))
    from po_method import choose, new_tab
    work = Path(tempfile.mkdtemp())
    for name in ("rocket.exo", "magnetic_100mil.csv"):
        shutil.copy(tree / "GRIM_Backend/po/example" / name, work / name)
    tab = new_tab("full_wave")           # the Full Wave tab, since UPD-284
    tab.ensure_loaded()
    tab.resize(1400, 900)
    tab.show()
    page = tab.workspace

    def until(done, limit=900.0):
        begun = time.perf_counter()
        while not done():
            app.processEvents()
            time.sleep(0.01)
            if time.perf_counter() - begun > limit:
                raise SystemExit("WRONG waited too long")
        return time.perf_counter() - begun

    ready = lambda: page._survey is not None and not page._reading() and not page._look.isActive() and not page._survey.running()
    page.mesh._choose(str(work / "rocket.exo"))
    until(ready)
    page._choose_units("inches")
    for key, text in (("frequencies_ghz", "1.5"), ("azimuths_deg", ", ".join(f"{a:g}" for a in AZIMUTHS)), ("elevations_deg", "0")):
        page.axes[key].list.setText(text)
        page.axes[key].mode.setCurrentIndex(0)
    choose(page, "full_wave")
    until(ready)

    def run(what):
        told, most, over = page.run_time.text(), [0.0], threading.Event()

        def watch():
            while not over.wait(0.05):
                for child in psutil.Process().children(recursive=True):
                    try:
                        most[0] = max(most[0], child.memory_info().rss / 1e9)
                    except psutil.Error:
                        pass

        threading.Thread(target=watch, daemon=True).start()
        page.solve_button.click()
        took = until(lambda: not page.job_is_running() and ready())
        over.set()
        run = page.runs.runs[-1]
        if run.state != "Done":
            print(f"WRONG {what}: {run.state}; {page.error.text()}")
            return
        grid = RcsGrid.load(run.path)
        level = 10 * np.log10(np.maximum(np.asarray(grid.rcs_power)[:, 0, 0, :2], 1e-30))
        if "new=1" in sys.argv:
            print(f'    "{what}": {np.round(level, 2).tolist()},')
            return
        off = np.abs(level - np.array(LEVELS[what])).max()
        print(f"{'right' if off < 0.1 else 'WRONG'} {what}: within {off:.3f} dB of the levels of the reviews; told {told!r}, took {took:.0f} s and {most[0]:.2f} GB", flush=True)

    run("bare metal")
    if (tree / "GRIM_Backend/po/example/magnetic_100mil.csv").is_file():
        for block in ("nose", "body", "fins"):
            choice = page.materials.choice(block)
            choice.setCurrentIndex(choice.findText("Material file\u2026"))
            with mock.patch.object(QFileDialog, "getOpenFileName", return_value=(str(work / "magnetic_100mil.csv"), "")):
                choice.activated.emit(choice.currentIndex())
            until(ready)
        run("coated all over")
    if "new=1" not in sys.argv:
        before = {each.name for each in work.iterdir()}
        page.solve_button.click()
        begun = time.perf_counter()
        until(lambda: time.perf_counter() - begun > 8.0)
        page.runs.select(page.runs.runs[-1])
        page.runs.remove_button.click()
        ended = until(lambda: not page.job_is_running(), 60.0)
        new = {each.name for each in work.iterdir()} - before
        until(lambda: time.perf_counter() - begun > 10.0 + ended)
        left = [each for each in multiprocessing.active_children()]
        print(f"{'right' if ended < 2.0 and not new and not left else 'WRONG'} canceled after 8 s: ended {ended:.2f} s later, new files {sorted(new)}, processes left {len(left)}")
        if os.environ.get("PICTURES"):
            page.grab().save(os.path.join(os.environ["PICTURES"], "full_wave.png"))
    tab.close()                          # and to the end as GRIM does: see UPD-284/ends_after_cancel.py
    until(lambda: not page._survey.running(), 60.0)
    shutil.rmtree(work, ignore_errors=True)
    going = sorted(each.name for each in threading.enumerate() if each is not threading.main_thread())
    print(f"the end; threads that still go on: {going}, programs: {[each.name() for each in psutil.Process().children(recursive=True)]}", flush=True)


if __name__ == "__main__":
    main()
