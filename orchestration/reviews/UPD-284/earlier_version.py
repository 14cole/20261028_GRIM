"""earlier_version.py [OLD] NEW: entries that an earlier version of GRIM kept, and the Mimic buttons.

Without OLD it is `main` before the two tabs, fd2fc961.
OLD enters GRIM's example rocket with a coated body by each method it has, solves one look and keeps its entries. NEW then
starts with that: the Full Wave tab is opened FIRST and takes the setup by its Mimic button, although the PO Solver tab has
not been opened yet, and solves it. Then the PO Solver tab is opened: it has the entries of OLD. At last OLD starts again
with what NEW has kept, because people also go back. Each version runs in a process of its own.
"""
import json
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
    from PySide6.QtCore import QSettings, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from po_method import choose, chosen, new_page, offered
    app = QApplication([])
    from GRIM_Backend.po import workspace
    assert Path(workspace.__file__).resolve().is_relative_to(tree), workspace.__file__
    wrong = 0

    def until(done, limit=400.0):
        begun = time.perf_counter()
        while not done():
            app.processEvents()
            time.sleep(0.005)
            if time.perf_counter() - begun > limit:
                raise SystemExit("WRONG: waited too long")

    def ready(page):
        until(lambda: page._survey is None or (not page._reading() and not page._look.isActive() and not page._survey.running()))

    def setup(page):
        entries = page.entries()
        return json.loads(json.dumps({key: entries[key] for key in ("mesh", "units", "area", "materials", "looks")}))

    def told(text, found, wanted):
        nonlocal wrong
        wrong += found != wanted
        print(f"{'ok   ' if found == wanted else 'WRONG'} {text}: {found}" + ("" if found == wanted else f"   wanted {wanted}"), flush=True)

    for method in METHODS:
        place = folder / method
        place.mkdir(exist_ok=True)
        kept = QSettings(str(place / "kept.ini"), QSettings.Format.IniFormat)
        setup_file = place / "setup.json"
        if what == "keep":
            shutil.copy(tree / "GRIM_Backend/po/example/rocket.exo", place / "rocket.exo")
            # With a table of the whole band, as the examples of an early version may not have one
            (place / "coat.csv").write_text("frequency_hz,resistance_ohm,reactance_ohm\n" + "".join(f"{f}e9,{30 + 20 * f},{60 + 30 * f}\n" for f in (0.5, 1, 2, 4, 8)))
            page = new_page(method, kept)
            page.show()
            page.mesh._choose(str(place / "rocket.exo"))
            page._choose_units("inches")
            for entry, text in zip(page.axes.values(), ("1", "80, 90", "0")):
                entry.list.setText(text)
                entry.mode.setCurrentIndex(0)
            ready(page)
            page.materials.coat(["body"], str(place / "coat.csv"))
            page._materials_changed()
            there = offered(page, method)[0] or chosen(page) == method
            if there:
                choose(page, method)
            ready(page)
            page.solve_button.click()
            until(lambda: not page.job_is_running())
            page._remember()
            kept.sync()
            setup_file.write_text(json.dumps(setup(page)))
            print(f"   kept by {tree.name}: {chosen(page)}{'' if there else f' (it has no {method})'}, {Path(page.runs.runs[-1].path).name}, "
                  f"fields {sorted(json.loads(kept.value('po-solver/entries-v1')))}", flush=True)
            continue
        before = json.loads(setup_file.read_text())
        if what == "back":                                  # OLD again, with what NEW kept
            page = new_page("po", kept)
            page.show()
            ready(page)
            told(f"{tree.name} starts again with what the newer one kept in PO Solver ({chosen(page)})", setup(page) == before, True)
            continue
        from GRIM_Backend.po.tab import Solving
        solving = Solving()
        full = new_page("full_wave", kept, solving)
        full.show()
        ready(full)
        told(f"{method}: Full Wave opened first is empty, its button works",
             (full.mesh.path(), full.mimic_button.isEnabled(), full.mimic_button.text()), ("", True, "Mimic PO tab setup"))
        QTest.mouseClick(full.mimic_button, Qt.MouseButton.LeftButton)
        ready(full)
        told("  the setup that was kept", setup(full) == before, True)
        told("  no word of a mistake, and the time", (full.error.isVisible(), full.run_time.text()[:6]), (False, "Takes "))
        QTest.mouseClick(full.solve_button, Qt.MouseButton.LeftButton)
        said = full.error.text() if full.error.isVisible() else ""
        until(lambda: not full.job_is_running())
        told("  Solve runs at once", (said, [run.state for run in full.runs.runs]), ("", ["Done"]))
        print("     ", Path(full.runs.runs[-1].path).name if full.runs.runs else "", full.runs.runs[-1].looks() if full.runs.runs else "")
        full.hide()
        po = new_page("po", kept, solving)
        po.show()
        ready(po)
        told(f"  PO Solver begins with the same ({chosen(po)})", (setup(po) == before, po.error.isVisible()), (True, False))
        po.hide()                                           # keeps its entries
        kept.sync()
    print(f"=== {wrong} WRONG" if wrong else "=== all right", flush=True)
    os._exit(0)


def main():
    *old, new = (Path(each).resolve() for each in sys.argv[1:3])
    if not old:
        old = [new.parent / "version_before"]
        if not old[0].exists():
            subprocess.run([sys.executable, str(CHECKS / "checkout.py"), str(old[0]), "commit:fd2fc961b4c70cbf3449f1b1b818e4fd41cfa8ec"], check=True)
    old, alone = old[0], {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}       # which names one version
    with tempfile.TemporaryDirectory() as folder:
        for tree, what in ((old, "keep"), (new, "open"), (old, "back")):
            print(f"== {tree.name}: {what}", flush=True)
            subprocess.run([sys.executable, "-W", "ignore", __file__, "work", tree, folder, what], check=True, env=alone)


if __name__ == "__main__":
    work(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]) if sys.argv[1] == "work" else main()
