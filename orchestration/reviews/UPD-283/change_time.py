"""change_time.py CHECKOUT MESH [MESH …]: what a change of the method costs the window, on meshes of any size.

The processor time of the window's own thread from the choice until the tab has told everything again, without what the
trial looks take in the background. Works with the "Method" list and with the two check boxes before it.
"""
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
tree = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(tree), str(tree / "tools/GHOST"), str(Path(__file__).resolve().parents[2] / "checks")]


def main():
    from PySide6.QtWidgets import QApplication
    from po_method import choose, chosen
    app = QApplication([])
    from GRIM_Backend.po import workspace
    page = workspace.PoSolverWorkspace()
    page.resize(1400, 900)
    page.show()

    def until(done, limit=600.0):
        begun = time.perf_counter()
        while not done():
            app.processEvents()
            time.sleep(0.002)
            if time.perf_counter() - begun > limit:
                raise SystemExit("WRONG: waited too long")

    def ready():
        until(lambda: page._survey is not None and not page._reading() and not page._look.isActive() and not page._survey.running())

    for mesh in sys.argv[2:]:
        page.mesh._choose(str(Path(mesh).resolve()))
        page._choose_units("inches")
        page.axes["frequencies_ghz"].list.setText("1")
        page.axes["frequencies_ghz"].mode.setCurrentIndex(0)
        ready()
        for method in ("full_wave", "po"):                      # the first time the trial looks are made
            choose(page, method)
            ready()
        took = {}
        for _ in range(12):
            for method in ("po_ghost", "full_wave", "po"):
                begun = time.thread_time()
                if choose(page, method) != method:
                    continue
                took.setdefault(method, []).append(1000 * (time.thread_time() - begun))
                ready()
        print(f"{Path(mesh).name}, {page._survey.count:,} triangles, now {chosen(page)}: the change itself, middle of 12: "
              + ", ".join(f"to {method} {sorted(each)[len(each) // 2]:.1f} ms" for method, each in took.items()), flush=True)
    os._exit(0)


if __name__ == "__main__":
    main()
