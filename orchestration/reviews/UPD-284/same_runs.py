"""same_runs.py OLD NEW [entries=200] [runs=no]: the tabs ask for the same runs and write the same files in two versions.

In each version, in a process of its own: random entries (method, mesh, units, looks, bounces, normals, coatings), for
each what the tab hands to the solver, or the words with which it refuses; then real runs of GRIM's example rocket by
each method, bare and with its fins coated, through the tab. Two pages get the entries, one for the two methods of PO
and one for full wave. In OLD both may be pages of the PO Solver tab, in NEW the second one is the Full Wave tab.
Compared: every one of those entries, every array of the files to the last bit, the files' names and the words of the
run list. For the random entries both versions are told the same free memory, which the tab names for full wave.
Where full wave can't solve the mesh, OLD takes PO and NEW refuses; those entries are counted apart.
"""
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
CHECKS = Path(__file__).resolve().parents[2] / "checks"


def make(tree, work, count, runs):
    sys.path[:0] = [str(tree), str(tree / "tools/GHOST"), str(CHECKS), str(CHECKS / "full_wave")]
    import numpy as np
    from unittest import mock
    from PySide6.QtWidgets import QApplication, QFileDialog
    from bodies import box, write_stl
    from po_method import choose, chosen, new_page
    app = QApplication([])
    from GRIM_Backend.geometry.surface import read_surface_blocks
    from GRIM_Backend.po import workspace
    from GRIM_Backend.po.calculation import full_wave
    assert Path(workspace.__file__).resolve().is_relative_to(tree), workspace.__file__
    os.chdir(work)                                      # both versions see the same short names
    shutil.copy(tree / "GRIM_Backend/po/example/rocket.exo", "rocket.exo")
    shutil.copy(tree / "GRIM_Backend/po/example/magnetic_100mil.csv", "magnetic.csv")
    triangles = np.asarray(read_surface_blocks("rocket.exo")[0])
    write_stl("rocket.stl", triangles)
    write_stl("hole.stl", triangles[1:])
    write_stl("slab.stl", box((0, 0, 0), (20, 6, 2)))
    pages = {False: new_page("po"), True: new_page("full_wave")}
    page = pages[False]
    for each in pages.values():
        each.resize(1400, 900)
        each.show()

    def until(done, limit=600.0):
        begun = time.perf_counter()
        while not done():
            app.processEvents()
            time.sleep(0.002)
            if time.perf_counter() - begun > limit:
                raise SystemExit("WRONG: waited too long")

    def ready():
        until(lambda: page._survey is not None and not page._reading() and not page._look.isActive() and not page._survey.running())

    def coat(key, file):
        choice = page.materials.choice(key)
        if file:
            choice.setCurrentIndex(choice.findText("Material file\u2026"))
            with mock.patch.object(QFileDialog, "getOpenFileName", return_value=(str(Path(file).resolve()), "")):
                choice.activated.emit(choice.currentIndex())
        else:
            choice.setCurrentIndex(choice.findText("Metal (PEC)"))
            choice.activated.emit(choice.currentIndex())

    def looks(frequencies, azimuths, elevations):
        for entry, text in zip(page.axes.values(), (frequencies, azimuths, elevations)):
            entry.list.setText(text)
            entry.mode.setCurrentIndex(0)

    def plain(found):
        return json.loads(json.dumps(found, default=lambda each: each.tolist() if hasattr(each, "tolist") else str(each)).replace(str(Path(work).resolve()), "."))

    memory = full_wave.psutil.virtual_memory
    full_wave.psutil.virtual_memory = lambda: mock.Mock(total=16 << 30, available=14 << 30)
    chance, told = random.Random(283), []
    for page in pages.values():
        page.mesh._choose(str(Path("rocket.exo").resolve()))
        page._choose_units("inches")
        ready()
        looks("1", "0, 90, 180", "0")
    for _ in range(count):
        what = chance.choice(("mesh", "method", "method", "method", "units", "looks", "bounces", "normals", "coating"))
        page = pages[chance.random() < 0.5]
        full = page is pages[True]
        if what == "mesh":
            page.mesh._choose(str(Path(chance.choice(("rocket.exo", "rocket.exo", "rocket.stl", "rocket.stl", "hole.stl", "slab.stl"))).resolve()))
        elif what == "units":
            page._choose_units(chance.choice(("inches", "inches", "feet", "meters", "millimeters")))
        elif what == "looks":
            looks(chance.choice(("1", "0.5, 2", "3", "0.7", "1.2, 2.5", "")), chance.choice(("0", "0, 90, 180", "10, 20")), chance.choice(("0", "-10, 30")))
        elif what == "bounces":
            page.advanced.set_bounces(chance.choice((None, 1, 2, 3)))
        elif what == "normals":
            page.flip_normals.setChecked(chance.random() < 0.5 and not full)    # the Full Wave tab has no such row
        if page.mesh.path():
            ready()
        if what == "method" or full:
            choose(page, "full_wave" if full else chance.choice(("po", "po_ghost")))
        elif what == "coating" and page.mesh.path():
            coat(chance.choice(list(page.materials.lines())), chance.choice((None, "magnetic.csv")))
        if page.mesh.path():
            ready()
        try:
            found = page.settings()
        except ValueError as exc:
            found = str(exc)
        told.append([what, chosen(page), plain(found), Path(page.output.path()).name if page.output.path() else "",
                     page.mesh_size.text(), plain(page.entries()), full])
    Path("entries.json").write_text(json.dumps(told))
    full_wave.psutil.virtual_memory = memory
    if not runs:
        Path("runs.json").write_text("[]")
        sys.stdout.flush()
        os._exit(0)

    for page in pages.values():
        page.mesh._choose(str(Path("rocket.exo").resolve()))
        page._choose_units("inches")
        page.flip_normals.setChecked(False)
        page.advanced.set_bounces(None)
        ready()
        looks("1, 1.5", "0, 20, 45, 90, 130, 180", "0, 15")
    said = []
    for coated in (None, "magnetic.csv"):
        for method in ("po", "po_ghost", "full_wave"):
            page = pages[method == "full_wave"]
            for key in page.materials.lines():
                coat(key, coated if "fin" in str(key).lower() else None)
            ready()
            choose(page, method)
            ready()
            page.solve_button.click()
            assert not page.error.isVisible(), page.error.text()
            until(lambda: not page.job_is_running())
            ready()
            run = page.runs.runs[-1]
            said.append(plain([method, Path(run.path).name, run.state, run.looks(), run.tip().split("Solved in")[0]]))
    Path("runs.json").write_text(json.dumps(said))
    sys.stdout.flush()
    os._exit(0)


def main():
    import numpy as np
    old, new = (Path(each).resolve() for each in sys.argv[1:3])
    count = next((int(each.split("=")[1]) for each in sys.argv if each.startswith("entries=")), 200)
    with tempfile.TemporaryDirectory() as folder:
        folders = [Path(folder, "a"), Path(folder, "b")]
        for tree, work in zip((old, new), folders):                 # one after the other, as each uses all the cores
            work.mkdir()
            subprocess.run([sys.executable, "-W", "ignore", __file__, "make", tree, work, str(count), "no" if "runs=no" in sys.argv else "yes"], check=True)
        a, b = (json.loads((each / "entries.json").read_text()) for each in folders)
        gone = [(x, y) for x, y in zip(a, b) if y[6] and x[1] != "full_wave"]
        print(f"{len(gone)} entries that full wave can't solve: NEW refuses {sum(isinstance(y[2], str) for _x, y in gone)} of them, with the words")
        for words in sorted({str(y[2])[:200] for _x, y in gone}):
            print("    ", words)
        wrong = [(x, y) for x, y in zip(a, b) if x != y and not (y[6] and x[1] != "full_wave" and isinstance(y[2], str))]
        ways = {}
        for each in b:
            kind = "refused" if isinstance(each[2], str) else each[1]
            ways[kind] = ways.get(kind, 0) + 1
        print(f"{len(b)} random entries, {len(wrong)} with another order to the solver, name or size; they ask for {ways}")
        for x, y in wrong[:5]:
            print("   OLD", x, "\n   NEW", y)
        a, b = (json.loads((each / "runs.json").read_text()) for each in folders)
        for x, y in zip(a, b):
            print("same words" if x == y else f"WRONG {x}", y)
            wrong += [] if x == y else [x]
        for name in sorted({each[1] for each in b}):
            with np.load(folders[0] / name, allow_pickle=False) as p, np.load(folders[1] / name, allow_pickle=False) as q:
                other = [key for key in sorted(set(p.files) | set(q.files)) if key not in p.files or key not in q.files or p[key].tobytes() != q[key].tobytes()]
                print(f"{name}: {len(q.files)} arrays, different: {other or 'none'}")
                for key in other:
                    print("    ", key, str(p[key])[:160] if key in p.files else "-", "|", str(q[key])[:160] if key in q.files else "-")
                wrong += other
        print("=== all the same" if not wrong else f"=== {len(wrong)} WRONG")


if __name__ == "__main__":
    make(Path(sys.argv[2]).resolve(), sys.argv[3], int(sys.argv[4]), sys.argv[5] == "yes") if sys.argv[1] == "make" else main()
