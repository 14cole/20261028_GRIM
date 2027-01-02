"""first_estimate.py CHECKOUT MESH.npy…: how long until the PO Solver tab tells the time of a run, for triangles in meters.

Full wave is checked first and the mesh chosen then; after that PO, and Full wave again. Also with Full wave checked just after
the mesh has been read. Half a minute for two vehicles.
"""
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
    from PySide6.QtWidgets import QApplication
    from GRIM_Backend.po.tab import PoSolverTab
    from bodies import write_stl
    app = QApplication.instance() or QApplication([])
    work = Path(tempfile.mkdtemp())

    def until(done, limit=60.0):
        begun = time.perf_counter()
        while not done():
            app.processEvents()
            time.sleep(0.005)
            if time.perf_counter() - begun > limit:
                raise SystemExit("WRONG waited too long")
        return time.perf_counter() - begun

    for name in sys.argv[2:]:
        mesh = work / (Path(name).stem + ".stl")
        write_stl(str(mesh), np.load(name))
        for first in (True, False):
            tab = PoSolverTab()
            tab.ensure_loaded()
            tab.resize(1400, 900)
            tab.show()
            page = tab.workspace
            sys.path.insert(1, str(Path(__file__).resolve().parents[2] / "checks"))
            from po_method import with_boxes
            with_boxes(page)             # the "Method" list, since UPD-283
            page._choose_units("meters")
            for key, text in (("frequencies_ghz", "1.5"), ("azimuths_deg", ", ".join(map(str, range(90, 271)))), ("elevations_deg", "0")):
                page.axes[key].list.setText(text)
                page.axes[key].mode.setCurrentIndex(0)
            told = lambda: page.run_time.text().startswith("Takes") and ("GB" in page.run_time.text()) == page.full_wave.isChecked()
            page.full_wave.setChecked(first)
            page.mesh._choose(str(mesh))
            page._choose_units("meters")
            if first:
                times = [until(told)]
                said = [page.run_time.text()]
                for _ in range(2):
                    page.full_wave.click()
                    times.append(until(told))
                    said.append(page.run_time.text())
                print(f"{mesh.stem:16s} Full wave checked before the mesh: {times[0]:.1f} s, then PO after {times[1]:.1f} s, Full wave again after {times[2]:.1f} s | " + " | ".join(said), flush=True)
            else:
                read = until(lambda: page._survey is not None and page._survey.full_size is not None)
                page.full_wave.click()
                print(f"{mesh.stem:16s} mesh read after {read:.1f} s, Full wave checked then: {until(told):.1f} s more", flush=True)
            tab.close()
            app.processEvents()
    os._exit(0)


if __name__ == "__main__":
    main()
