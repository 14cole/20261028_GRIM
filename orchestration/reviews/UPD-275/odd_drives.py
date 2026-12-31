"""odd_drives.py CHECKOUT slow|numbers: the PO Solver tab with a mesh on a drive that behaves oddly. Half a minute each.

slow      a network drive that takes two seconds to tell a file's date, as one that is gone or far away: for how long does the
          window stand still while nobody does anything, and while an entry is changed?
numbers   a drive that gives the file another number at each look, as some network and cloud drives do: is the mesh ever read,
          and does Solve start?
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
    from PySide6.QtWidgets import QApplication
    from GRIM_Backend.po import workspace
    from GRIM_Backend.po.tab import PoSolverTab
    from bodies import ball_mesh, write_stl
    app = QApplication.instance() or QApplication([])
    mesh = Path(tempfile.mkdtemp()) / "ball.stl"
    write_stl(str(mesh), ball_mesh(4.0, 3))
    tab = PoSolverTab()
    tab.ensure_loaded()
    tab.resize(1400, 900)
    tab.show()
    page, made, stat = tab.workspace, [], os.stat
    survey = workspace.MeshSurvey
    workspace.MeshSurvey = lambda *files, **more: made.append(1) or survey(*files, **more)

    class Numbered:
        def __init__(self, found):
            self.found = found

        def __getattr__(self, name):
            return time.perf_counter_ns() if name == "st_ino" else getattr(self.found, name)

    def odd(path, *args, **more):
        if str(path) != str(mesh):
            return stat(path, *args, **more)
        if sys.argv[2] == "slow":
            time.sleep(2.0 if slow else 0.0)
            return stat(path, *args, **more)
        return Numbered(stat(path, *args, **more))

    def until(done, limit):
        begun = time.perf_counter()
        while not done() and time.perf_counter() - begun < limit:
            app.processEvents()
            time.sleep(0.005)
        return done()

    slow, os.stat = False, odd
    for key, text in (("frequencies_ghz", "1"), ("azimuths_deg", "90, 180, 270"), ("elevations_deg", "0")):
        page.axes[key].list.setText(text)
        page.axes[key].mode.setCurrentIndex(0)
    page.mesh._choose(str(mesh))
    page._choose_units("inches")
    read = until(lambda: page._survey is not None and not page._reading() and not page._look.isActive() and not page._survey.running(), 15.0)
    if sys.argv[2] == "slow":
        slow, stood, begun = True, [], time.perf_counter()
        while time.perf_counter() - begun < 15.0:
            now = time.perf_counter()
            app.processEvents()
            stood.append(time.perf_counter() - now)
            time.sleep(0.005)
        begun = time.perf_counter()
        for number in range(5):
            page.axes["frequencies_ghz"].list.setText(f"1.{number}")
            app.processEvents()
        typed, slow = time.perf_counter() - begun, False
        print(f"nobody does anything for 15 s: the window stands still for {sum(each for each in stood if each > 0.3):.1f} s, {sum(each > 0.3 for each in stood)} times. Five changes of an entry take {typed:.1f} s")
    else:
        print(f"the mesh is {'read' if read else 'NOT READ TO THE END'} in 15 s, begun {len(made)} times")
        page.solve_button.click()
        print(f"Solve is {'done' if until(lambda: page.runs.runs and page.runs.runs[-1].state == 'Done', 15.0) else 'NOT DONE'} after 15 s; the button says {page.solve_button.text()!r}")
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
