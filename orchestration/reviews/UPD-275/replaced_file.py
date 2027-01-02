"""replaced_file.py CHECKOUT full|po ball|rocket: what does the PO Solver tab show when the mesh's file is replaced while the tab keeps the focus?

A ball and the rocket of the Assembly example take turns under one name, as by an export that ends after one has gone back to
GRIM. The file is replaced while it is read, while the tab tries looks or full wave, or after all of that. Then the size and the
time that the tab tells, the same once an entry has been changed and once the window has been activated again, and whether Solve has solved the file that is there.
Half a minute for each of the four pairs of arguments.
"""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
tree = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(tree), str(tree / "tools/GHOST"), os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../checks/full_wave")]


def main():
    import numpy as np
    from PySide6.QtCore import QEvent
    from PySide6.QtWidgets import QApplication
    from GRIM_Backend.geometry.surface import read_surface_blocks
    from GRIM_Backend.po.calculation import full_wave
    from GRIM_Backend.po.tab import PoSolverTab
    from bodies import ball_mesh, write_stl
    app = QApplication.instance() or QApplication([])
    work = Path(tempfile.mkdtemp())
    write_stl(str(work / "ball.stl"), ball_mesh(4.0, 4))
    write_stl(str(work / "rocket.stl"), read_surface_blocks(str(tree / "GRIM_Backend/assembly/example/rocket.stl"))[0])
    files = {name: (work / f"{name}.stl").read_bytes() for name in ("ball", "rocket")}
    count = {name: len(read_surface_blocks(str(work / f"{name}.stl"))[0]) for name in files}

    def put(name, path):
        new = path.with_suffix(".new")
        new.write_bytes(files[name])
        for left in range(200, -1, -1):         # Windows refuses while the file is open for reading
            try:
                return os.replace(new, path)
            except PermissionError:
                if not left:
                    raise
                time.sleep(0.02)

    for full in (sys.argv[2] == "full",):
        for first, second in ((sys.argv[3], "ball" if sys.argv[3] == "rocket" else "rocket"),):
            for moment in ("while it is read", "while looks are tried", "while full wave is tried", "after all of it"):
                if not full and "full wave" in moment:
                    continue
                folder = Path(tempfile.mkdtemp(dir=work))
                mesh = folder / "body.stl"
                put(first, mesh)
                tab = PoSolverTab()
                tab.ensure_loaded()
                tab.resize(1400, 900)
                tab.show()
                page = tab.workspace
                sys.path.insert(1, str(Path(__file__).resolve().parents[2] / "checks"))
                from po_method import with_boxes
                with_boxes(page)             # the "Method" list, since UPD-283

                def until(done, limit=60.0):
                    begun = time.perf_counter()
                    while not done():
                        app.processEvents()
                        time.sleep(0.002)
                        if time.perf_counter() - begun > limit:
                            raise SystemExit("WRONG waited too long")

                begun, even = [], full_wave.even
                full_wave.even = lambda *given: begun.append(1) or even(*given)
                still = lambda: not page._reading() and not page._look.isActive() and not page._survey.running()
                for key, text in (("frequencies_ghz", "1"), ("azimuths_deg", "90, 180, 270"), ("elevations_deg", "0")):
                    page.axes[key].list.setText(text)
                    page.axes[key].mode.setCurrentIndex(0)
                if full:
                    page.full_wave.setChecked(True)
                page.mesh._choose(str(mesh))
                page._choose_units("inches")
                survey = page._survey
                until({"while it is read": lambda: True,
                       "while looks are tried": lambda: survey.blocks is not None,
                       "while full wave is tried": lambda: begun and survey.running() and not survey.full_trials,
                       "after all of it": still}[moment])
                put(second, mesh)
                full_wave.even = even
                until(still)
                shown = page.mesh_size.text(), page.run_time.text()
                page.axes["frequencies_ghz"].list.setText("1.1")
                until(still)
                entered = page.mesh_size.text()
                event = QEvent(QEvent.Type.WindowActivate)
                app.sendEvent(page, event)
                until(still)
                after = page.mesh_size.text(), page.run_time.text()
                put(first, mesh)                # and back, for Solve without a look at it
                page.solve_button.click()
                until(lambda: page.runs.runs and page.runs.runs[-1].state == "Done" and page._thread is None, 120.0)
                with np.load(page.runs.runs[-1].path, allow_pickle=False) as saved:
                    record = json.loads(str(saved["component_provenance_json"]))
                print(f"{'full wave' if full else 'PO':9s} {first:6s} replaced by {second:6s} {moment:24s}: shows {shown[0]}, {shown[1]} | a frequency entered: {entered} | window activated: {after[0]}, {after[1]} | "
                      f"back to the {first}, Solve pressed: " + ("solved the right one" if record["triangle_count"] == count[first] else "WRONG"), flush=True)
                tab.close()
                tab.deleteLater()
                app.processEvents()
    os._exit(0)


if __name__ == "__main__":
    main()
