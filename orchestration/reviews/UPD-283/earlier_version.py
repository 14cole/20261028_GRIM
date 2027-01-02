"""earlier_version.py OLD NEW: what OLD kept of the method is understood by NEW, and the other way around.

In OLD: each method is chosen for GRIM's example rocket, GRIM keeps its entries and solves one look. In NEW: the tab starts
with these entries, opens the result and takes its settings. Then the same with the versions exchanged, because people also
go back. Each version runs in a process of its own.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
CHECKS = Path(__file__).resolve().parents[2] / "checks"
METHODS = ("po", "po_ghost", "full_wave")


def work(tree, folder, what):
    sys.path[:0] = [str(tree), str(tree / "tools/GHOST"), str(CHECKS)]
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QApplication
    from po_method import choose, chosen
    app = QApplication([])
    from GRIM_Backend.po import workspace
    assert Path(workspace.__file__).resolve().is_relative_to(tree), workspace.__file__

    def until(done, limit=400.0):
        begun = time.perf_counter()
        while not done():
            app.processEvents()
            time.sleep(0.005)
            if time.perf_counter() - begun > limit:
                raise SystemExit("WRONG: waited too long")

    def ready(page):
        until(lambda: page._survey is None or (not page._reading() and not page._look.isActive() and not page._survey.running()))

    for method in METHODS:
        place = folder / method
        place.mkdir(exist_ok=True)
        kept = QSettings(str(place / "kept.ini"), QSettings.Format.IniFormat)
        page = workspace.PoSolverWorkspace(settings=kept)
        page.show()
        if what == "keep":
            shutil.copy(tree / "GRIM_Backend/po/example/rocket.exo", place / "rocket.exo")
            page.mesh._choose(str(place / "rocket.exo"))
            page._choose_units("inches")
            for entry, text in zip(page.axes.values(), ("1", "90", "0")):
                entry.list.setText(text)
                entry.mode.setCurrentIndex(0)
            ready(page)
            choose(page, method)
            ready(page)
            page.solve_button.click()
            until(lambda: not page.job_is_running())
            page._remember()
            kept.sync()
            print(f"   kept by {tree.name}: {chosen(page)}, {Path(page.runs.runs[-1].path).name}", flush=True)
            continue
        ready(page)
        started = chosen(page)
        fresh = workspace.PoSolverWorkspace(settings=QSettings(str(place / "fresh.ini"), QSettings.Format.IniFormat))
        fresh.show()
        fresh.open_result(str(next(place.glob("*.grim"))))
        until(lambda: bool(fresh.runs.runs))
        run = fresh.runs.runs[-1]
        fresh.runs.select(run)
        fresh.runs.use_button.click()
        ready(fresh)
        right = started == method and chosen(fresh) == method
        print(f"{'ok   ' if right else 'WRONG'} {tree.name} starts with {started}; opens {Path(run.path).name} ({run.looks()}), Use brings {chosen(fresh)}", flush=True)
    sys.stdout.flush()
    os._exit(0)


def main():
    old, new = (Path(each).resolve() for each in sys.argv[1:3])
    for first, second in ((old, new), (new, old)):
        with tempfile.TemporaryDirectory() as folder:
            for tree, what in ((first, "keep"), (second, "open")):
                subprocess.run([sys.executable, "-W", "ignore", __file__, "work", tree, folder, what], check=True)


if __name__ == "__main__":
    work(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]) if sys.argv[1] == "work" else main()
