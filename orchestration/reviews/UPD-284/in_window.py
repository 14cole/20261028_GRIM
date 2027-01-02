"""in_window.py CHECKOUT [layout;surveys;runs;names;results;handover;cannot;restart;closing]: PO Solver and Full Wave in GRIM's window.

Uses both tabs as a person would, with GRIM's example rocket, and says for each step what the window shows.
Lines that begin with WRONG are faults. Every part starts with a new window, so they can also run one by one.
"""
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
tree = Path(sys.argv[1]).resolve()
HERE = Path(__file__).resolve()
sys.path[:0] = [str(tree), str(tree / "tools/GHOST"), str(tree / "GRIM_Backend/tests"),
                str(HERE.parents[2] / "checks"), str(HERE.parents[2] / "checks/full_wave")]
PARTS = "layout;surveys;runs;names;results;handover;cannot;restart;closing"


def main():
    import numpy as np
    from GRIM_Backend.tests import test_plot_window as W
    from PySide6.QtCore import QEvent, QPoint, QSettings, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QFileDialog, QGroupBox, QLabel, QMessageBox, QPushButton, QWidget
    from bodies import box, write_stl
    from GRIM_Backend.datasets.grid import RcsGrid
    from GRIM_Backend.geometry.surface import read_surface_blocks
    from GRIM_Backend.po import workspace
    assert Path(workspace.__file__).resolve().is_relative_to(tree), workspace.__file__
    work, wrong = Path(tempfile.mkdtemp()), []
    rocket, hole, slab, two = work / "rocket.exo", work / "rocket_hole.stl", work / "slab.stl", work / "touching.stl"
    shutil.copy(tree / "GRIM_Backend/po/example/rocket.exo", rocket)
    shutil.copy(tree / "GRIM_Backend/po/example/magnetic_100mil.csv", work / "magnetic.csv")
    triangles = np.asarray(read_surface_blocks(str(rocket))[0])
    write_stl(str(hole), triangles[1:])
    write_stl(str(slab), box((0, 0, 0), (10, 4, 2)))
    write_stl(str(two), np.concatenate([box((0, 0, 0), (10, 4, 2)), box((3, 1, 2), (6, 3, 4))]))

    class One(W.WindowTestCase):
        def runTest(self):
            pass

    One.setUpClass()
    app = QApplication.instance()

    def until(done, limit=400.0, what=""):
        begun = time.perf_counter()
        while not done():
            app.processEvents()
            time.sleep(0.005)
            if time.perf_counter() - begun > limit:
                print("WRONG: waited too long", what, flush=True)
                os._exit(1)
        return time.perf_counter() - begun

    def rest(seconds):
        end = time.perf_counter() + seconds
        until(lambda: time.perf_counter() > end)

    def check(what, found, wanted):
        right = found == wanted
        wrong.extend([] if right else [what])
        print(f"{'ok   ' if right else 'WRONG'} {what}: {found!r}" + ("" if right else f"   wanted {wanted!r}"), flush=True)
        return right

    class Window:
        """GRIM's window, with its two solver tabs."""
        def __init__(self, settings=None):
            self.one = One()
            self.one.setUp()
            self.window = self.one.window
            self.window.resize(1400, 860)
            if settings is not None:                        # those of a person, kept from one start to the next
                for tab in self.window.solver_tabs:
                    tab._settings = settings

        def go(self, name):
            tabs = self.window.main_tabs
            tabs.setCurrentIndex(next(i for i in range(tabs.count()) if tabs.tabText(i).startswith(name)))
            rest(0.05)
            return {"PO Solver": self.window.po_solver, "Full Wave": self.window.full_wave}[name].workspace if name in ("PO Solver", "Full Wave") else None

        def names(self):
            return [self.window.main_tabs.tabText(i) for i in range(self.window.main_tabs.count())]

        def shown(self):
            return self.window.main_tabs.tabText(self.window.main_tabs.currentIndex())

        def close(self):
            for tab in self.window.solver_tabs:
                tab.request_cancel()
            until(lambda: not any(tab.job_is_running() for tab in self.window.solver_tabs))
            self.one.tearDown() if hasattr(self.one, "tearDown") else None
            self.one.doCleanups()

    def ready(page):
        until(lambda: page._survey is None or (not page._reading() and not page._look.isActive() and not page._survey.running()), what="until the tab is ready")

    def enter(page, mesh, frequencies="1", azimuths="0, 45, 90", elevations="0", units="inches"):
        page.mesh._choose(str(mesh))
        page._choose_units(units)
        for entry, text in zip(page.axes.values(), (frequencies, azimuths, elevations)):
            entry.list.setText(text)
            entry.mode.setCurrentIndex(0)
        ready(page)

    def solve(page, wait=True):
        QTest.mouseClick(page.solve_button, Qt.MouseButton.LeftButton)
        if page.error.isVisible():
            return page.error.text()
        if wait:
            until(lambda: not page.job_is_running(), what="until the run ends")
            ready(page)
        return page.runs.runs[-1]

    def field(path):
        with np.load(path, allow_pickle=False) as held:
            return {key: held[key].tobytes() for key in held.files if key not in ("history", "component_provenance_json")}

    parts = (sys.argv[2] if len(sys.argv) > 2 else PARTS).split(";")

    if "layout" in parts:
        print("== layout")
        w = Window()
        names = w.names()
        at = names.index("PO Solver")
        check("order of the tabs", names[at - 1:at + 3], ["GHOST", "PO Solver", "Full Wave", next(n for n in names if n.startswith("Assembly"))])
        check("neither page before its tab is opened", [tab.workspace for tab in w.window.solver_tabs], [None, None])
        seen = {}
        for name in ("PO Solver", "Full Wave"):
            page = w.go(name)
            enter(page, rocket, "1, 1.5", "0:355:5")
            rest(0.5)
            groups = [(g.title(), g.geometry().getRect()[:3]) for g in page.findChildren(QGroupBox) if g.isVisible()]
            buttons = [b.text() for b in page.findChildren(QPushButton) if b.isVisible() and b.text()]
            labels = [l.text() for l in page.findChildren(QLabel) if l.isVisible() and l.text()]
            seen[name] = groups, buttons, labels
            print("  ", name, "|", page.mesh_size.text(), "|", page.run_time.text(), "|", Path(page.output.path()).stem)
            print("    groups", groups)
            print("    buttons", buttons)
            print("    labels", labels)
        a, b = seen["PO Solver"], seen["Full Wave"]
        check("the same groups, at the same places", a[0], b[0])
        check("buttons only in PO Solver", sorted(set(a[1]) - set(b[1])), ["Advanced…"])
        print("     buttons only in Full Wave:", sorted(set(b[1]) - set(a[1])))
        check("labels only in PO Solver", "Method" in a[2] and "Method" not in b[2], True)
        page = w.window.po_solver.workspace
        check("the Method list", [page.method.itemText(i) for i in range(page.method.count())], ["PO", "PO with GHOST's round body"])
        w.close()

    if "surveys" in parts:
        print("== only the tab that is shown reads and tries")
        calls = []
        start = workspace.Survey._start

        def noted(self, work_=None):
            calls.append((type(self).__name__, getattr(work_, "__name__", "read")))
            return start(self, work_) if work_ is not None else start(self)

        workspace.Survey._start = noted
        w = Window()
        po = w.go("PO Solver")
        enter(po, rocket)
        print("   PO Solver opened:", calls, "|", po.run_time.text())
        check("no page in Full Wave yet", w.window.full_wave.workspace, None)
        check("nothing of full wave tried", any("FullWave" in c for c, _ in calls), False)
        calls.clear()
        full = w.go("Full Wave")
        enter(full, rocket)
        print("   Full Wave opened:", calls, "|", full.run_time.text())
        check("nothing of PO tried", any(c.startswith("Po") for c, _ in calls), False)
        for name in ("Plotting", "PO Solver", "Full Wave", "FREDDY"):
            w.go(name)
            ready(po), ready(full)
            calls.clear()
            app.sendEvent(w.window, QEvent(QEvent.Type.WindowActivate))
            for page in (po, full):
                app.sendEvent(page, QEvent(QEvent.Type.WindowActivate))
            rest(0.5)
            check(f"window activated in {name}: nothing new", calls, [])
        # Both meshes are saved anew while another tab is shown.
        calls.clear()
        shutil.copy(slab, work / "a.stl")
        enter(w.go("PO Solver"), work / "a.stl")
        shutil.copy(slab, work / "b.stl")
        enter(w.go("Full Wave"), work / "b.stl")
        w.go("Plotting")
        calls.clear()
        rest(1.1)
        for name in ("a.stl", "b.stl"):
            write_stl(str(work / name), box((0, 0, 0), (12, 5, 3)))
        for page in (w.window, po, full):
            app.sendEvent(page, QEvent(QEvent.Type.WindowActivate))
        rest(1.0)
        check("both meshes saved anew behind another tab: nothing is read", calls, [])
        w.go("Full Wave")
        ready(full)
        check("Full Wave shows the new mesh when it is opened", (full.mesh_size.text().split(",")[0], {c for c, _ in calls}), ("12 × 5 × 3 in", {"FullWaveSurvey"}))
        calls.clear()
        w.go("PO Solver")
        ready(po)
        check("PO Solver, too", (po.mesh_size.text().split(",")[0], {c for c, _ in calls}), ("12 × 5 × 3 in", {"PoSurvey"}))
        # Left while it tries.
        for name, page, tried in (("PO Solver", po, lambda: len(po._survey.speeds)), ("Full Wave", full, lambda: len(full._survey.trials))):
            w.go(name)
            mesh = work / f"left_{name.split()[0]}.exo"
            shutil.copy(rocket, mesh)
            page.mesh._choose(str(mesh))
            until(lambda: page._survey is not None and page._survey.blocks is not None and page._survey.running())
            w.go("Plotting")
            took = until(lambda: not page._survey.running(), 60)
            had, told = tried(), page.run_time.text()
            rest(1.5)
            print(f"   {name} left while it tries: still for {took:.2f} s, tried {had}, tells {told!r}")
            check("  and nothing more until it is shown", (tried(), page._survey.running()), (had, False))
            w.go(name)
            ready(page)
            check("  then it tells the time", page.run_time.text().startswith("Takes "), True)
        w.close()
        workspace.Survey._start = start

    if "runs" in parts:
        print("== a run in each tab at the same time")
        w = Window()
        po, full = w.go("PO Solver"), None
        enter(po, rocket, "1, 2, 3", "0:180:2", "0, 10, 20")
        po.axes["azimuths_deg"].set_range(0., 180., 2.)
        ready(po)
        full = w.go("Full Wave")
        enter(full, rocket, "1, 1.5", "0", "0, 10, 20")
        full.axes["azimuths_deg"].set_range(0., 180., 2.)
        ready(full)
        alone = {}
        for name, page in (("PO Solver", po), ("Full Wave", full)):
            w.go(name)
            begun = time.perf_counter()
            run = solve(page)
            alone[name] = time.perf_counter() - begun, field(run.path)
            print(f"   {name} alone: {run.looks()}, {alone[name][0]:.1f} s, {Path(run.path).name}, {run.state}")
            page.runs.select(run)
            page.runs.remove_button.click()                 # the same settings are refused while they are in the list
            os.unlink(run.path)
        w.go("PO Solver")
        begun = time.perf_counter()
        first = solve(po, wait=False)
        w.go("Full Wave")
        second = solve(full, wait=False)
        ended = {}
        most = set()
        while len(ended) < 2:
            app.processEvents()
            time.sleep(0.01)
            most.add((po.goes_on(), full.goes_on()))
            for name, page in (("PO Solver", po), ("Full Wave", full)):
                if name not in ended and not page.job_is_running():
                    ended[name] = time.perf_counter() - begun
            if time.perf_counter() - begun > 600:
                raise SystemExit("WRONG: waited too long")
        check("both went on at once", (True, True) in most, True)
        print("   together:", {name: f"{s:.1f} s" for name, s in ended.items()})
        for name, run in (("PO Solver", first), ("Full Wave", second)):
            check(f"{name}: done, and the same as alone to the last bit", (run.state, field(run.path) == alone[name][1]), ("Done", True))
        # While one goes on, the other tab reads a new mesh but tells the time only after it.
        enter(full, rocket, "1.5, 2", "0:180:1", "0, 10, 20")
        full.axes["azimuths_deg"].set_range(0., 180., 1.)
        ready(full)
        solve(full, wait=False)
        w.go("PO Solver")
        new = work / "new.exo"
        shutil.copy(rocket, new)
        po.mesh._choose(str(new))
        until(lambda: not po._reading())
        rest(1.0)
        goes_on = full.goes_on()
        check("a new mesh in PO Solver while Full Wave solves: it is read, and no time yet",
              (goes_on, po.mesh_size.text().startswith("12.9 × 60"), po.run_time.text(), len(po._survey.speeds)), (True, True, "", 0))
        until(lambda: not full.job_is_running())
        ready(po)
        rest(0.3)
        ready(po)
        check("  the time comes by itself after the run", po.run_time.text().startswith("Takes "), True)
        w.close()

    if "names" in parts:
        print("== names of files")
        w = Window()
        po, full = w.go("PO Solver"), w.go("Full Wave")
        enter(full, rocket, "1, 1.5, 2", "0", "0")
        full.axes["azimuths_deg"].set_range(0., 180., 1.)
        ready(full)
        run = solve(full, wait=False)
        w.go("PO Solver")
        enter(po, rocket)
        check("name proposed in PO Solver", Path(po.output.path()).stem, "rocket_po")
        for typed in ("rocket_full_wave", "ROCKET_Full_Wave.grim"):
            po.output.edit.setText(typed)
            po.output.edit.editingFinished.emit()
            said = solve(po, wait=False)
            check(f"the other tab's file, typed {typed}", said, f"A run in the Full Wave tab will write {typed.removesuffix('.grim')}.grim. Enter another name.")
        po.output.edit.setText("")
        po.output.edit.editingFinished.emit()
        ready(po)
        print("   emptied:", po.output.edit.text())
        # A name that PO Solver proposes steps over one that Full Wave will write.
        until(lambda: not full.job_is_running())
        w.go("Full Wave")
        full.output.edit.setText("rocket_po")
        full.output.edit.editingFinished.emit()
        enter(full, rocket, "1, 1.5", "0", "10")
        solve(full, wait=False)
        w.go("PO Solver")
        enter(po, slab)
        enter(po, rocket)
        check("proposed beside a run that will write rocket_po", Path(po.output.path()).stem, "rocket_po_2")
        until(lambda: not full.job_is_running())
        w.close()

    if "results" in parts:
        print("== results of the other tab")
        w = Window()
        po, full = w.go("PO Solver"), w.go("Full Wave")
        w.go("PO Solver")
        enter(po, rocket, "1", "0, 30, 60, 90", "0, 10")
        po.advanced.set_bounces(2)
        po.method.setCurrentIndex(1)
        by_ghost = solve(po)
        po.method.setCurrentIndex(0)
        po.advanced.set_bounces(1)
        by_po = solve(po)
        w.go("Full Wave")
        enter(full, rocket, "1.5", "0, 20, 40", "5")
        by_full = solve(full)
        print("   files:", *(Path(run.path).name for run in (by_ghost, by_po, by_full)))
        QFileDialog.getOpenFileNames = staticmethod(lambda *a, **k: (told.append(a[1]) or [by_ghost.path, by_po.path], ""))
        told = []
        full.open_button.click()
        ready(full)
        check("opened in Full Wave", ([Path(r.path).name for r in full.runs.runs], told), ([Path(r.path).name for r in (by_full, by_ghost, by_po)], ["Open results of PO Solver and Full Wave"]))
        print("   they say:", [r.looks() for r in full.runs.runs], "|", full.runs.runs[1].tip().replace("\n", " / ")[:200])
        enter(full, slab, "2", "5", "0", "feet")
        full.runs.select(full.runs.runs[1])
        full.runs.use_button.click()
        ready(full)
        entries = full.entries()
        check("Use these settings on a run by GHOST's round body, in Full Wave",
              (Path(entries["mesh"]).name, entries["units"], [full.axes[k].list.text() for k in full.axes], entries["full_wave"], entries["round_body"], entries["bounces"], Path(full.output.path()).stem),
              ("rocket.exo", "inches", ["1", "0, 30, 60, 90", "0, 10"], True, False, None, "rocket_full_wave_2"))
        run = solve(full)
        check("it solves that in full wave", (run.state, run.looks()), ("Done", "1 GHz, el 0 to 10°, full wave"))
        w.go("PO Solver")
        po.open_result(by_full.path)
        ready(po)
        enter(po, slab, "2", "5", "0", "feet")
        po.method.setCurrentIndex(0)
        po.advanced.set_bounces(3)
        po.runs.select(po.runs.runs[-1])
        po.runs.use_button.click()
        ready(po)
        entries = po.entries()
        check("Use these settings on a run in full wave, in PO Solver: bounces and method stay",
              (Path(entries["mesh"]).name, entries["units"], [po.axes[k].list.text() for k in po.axes], po.method.currentData(), entries["bounces"], Path(po.output.path()).stem),
              ("rocket.exo", "inches", ["1.5", "0, 20, 40", "5"], "po", 3, "rocket_po_2"))
        po.method.setCurrentIndex(1)
        po.runs.select(po.runs.runs[-1])
        po.runs.use_button.click()
        ready(po)
        check("  the other method stays as well", (po.method.currentData(), po.advanced.bounces()), ("po_ghost", 3))
        po.runs.select(po.runs.runs[0])
        po.runs.use_button.click()
        ready(po)
        check("  a run of its own brings its method and bounces", (po.method.currentData(), po.advanced.bounces()), ("po_ghost", 2))
        w.close()

    if "handover" in parts:
        print("== Show in Plotting and Use as the body in Assembly")
        w = Window()
        for name, method in (("PO Solver", "po"), ("Full Wave", "full_wave")):
            page = w.go(name)
            enter(page, rocket, "1", "0, 30, 60, 90", "0")
            run = solve(page)
            before = w.window.table.rowCount()
            page.plotting_button.click()
            until(lambda: w.shown() == "Plotting", 30, "until Plotting is shown")
            rest(0.5)
            last = w.window.table.rowCount() - 1
            texts = [w.window.table.item(row, column).text() for row in range(last + 1) for column in range(w.window.table.columnCount()) if w.window.table.item(row, column)]
            check(f"{name}: Show in Plotting", (w.window.table.rowCount() - before, any(Path(run.path).stem in text for text in texts)), (1, True))
            page = w.go(name)
            page.assembly_button.click()
            until(lambda: w.shown().startswith("Assembly"), 60, "until Assembly is shown")
            rest(0.5)
            panel = w.window.feature_assembly_panel
            check(f"{name}: body of the vehicle, its mesh and units",
                  (Path(panel.base_picker.path()).name, Path(panel.surface_picker.path()).name), (Path(run.path).name, "rocket.exo"))
            print("    ", w.window.status.currentMessage(), "|", panel.body_response_summary.text()[:120].replace("\n", " "))
            QMessageBox.question = staticmethod(lambda *_a, **_k: QMessageBox.StandardButton.Yes)
        w.close()

    if "cannot" in parts:
        print("== meshes that Full Wave can't solve")
        w = Window()
        full = w.go("Full Wave")
        for mesh in (hole, two):
            enter(full, mesh)
            line = full.mesh_hint.text() if full.mesh_hint.isVisible() else ""
            print(f"   {mesh.name}: {line!r} | time {full.run_time.text()!r} | name {Path(full.output.path()).stem}")
            check("  Solve says the same, and nothing runs", (solve(full, wait=False), full.job_is_running(), len(full.runs.runs)), (line, False, 0))
        enter(full, rocket)
        check("the rocket again: no word", (full.mesh_hint.isVisible(), full.run_time.text().startswith("Takes ")), (False, True))
        # Too large for this computer
        enter(full, rocket, "60")
        line = full.mesh_hint.text()
        print("   60 GHz:", repr(line))
        check("  Solve says it as well", solve(full, wait=False) if "GB" in line else line, line)
        # Solve while the mesh is still read
        other = work / "other.stl"
        shutil.copy(hole, other)
        full.axes["frequencies_ghz"].list.setText("1")
        full.mesh._choose(str(other))
        QTest.mouseClick(full.solve_button, Qt.MouseButton.LeftButton)
        waited = full._waiting is not None
        until(lambda: full._waiting is None and not full._look.isActive())
        rest(0.3)
        print("   pressed while the mesh was read:", waited, "| error", repr(full.error.text() if full.error.isVisible() else ""), "| runs", [(r.state, r.said) for r in full.runs.runs])
        w.close()

    if "restart" in parts:
        print("== GRIM starts again")
        kept = QSettings(str(work / "kept.ini"), QSettings.Format.IniFormat)
        w = Window(kept)
        po, full = w.go("PO Solver"), w.go("Full Wave")
        w.go("PO Solver")
        enter(po, rocket, "1, 2", "0, 10", "5")
        po.method.setCurrentIndex(1)
        po.advanced.set_bounces(2)
        w.go("Full Wave")
        enter(full, slab, "1.5", "20, 40", "0", "feet")
        full.output.edit.setText("mine")
        w.go("Plotting")
        kept.sync()
        again = Window(kept)
        po, full = again.go("PO Solver"), again.go("Full Wave")
        ready(full)
        again.go("PO Solver")
        ready(po)
        tell = lambda page: (Path(page.mesh.path()).name, page.units.currentData(), [page.axes[k].list.text() for k in page.axes], page.method.currentData(), page.entries()["bounces"], [Path(m).name for m in page.mesh.recent])
        check("PO Solver has its own entries again", tell(po), ("rocket.exo", "inches", ["1, 2", "0, 10", "5"], "po_ghost", 2, ["rocket.exo"]))
        check("Full Wave, too", tell(full), ("slab.stl", "feet", ["1.5", "20, 40", "0"], "full_wave", None, ["slab.stl"]))
        again.close()
        w.close()

    if "closing" in parts:
        print("== GRIM is closed while runs go on")
        said = []
        QMessageBox.warning = staticmethod(lambda _parent, title, text, *_a, **_k: said.append((title, text)) or QMessageBox.StandardButton.Ok)
        QMessageBox.question = staticmethod(lambda *_a, **_k: QMessageBox.StandardButton.Yes)
        QMessageBox.information = staticmethod(lambda *_a, **_k: QMessageBox.StandardButton.Ok)
        for running, shown, goes_to in ((("PO Solver",), "Plotting", "PO Solver"), (("Full Wave",), "Plotting", "Full Wave"),
                                        (("PO Solver", "Full Wave"), "Plotting", "PO Solver"), (("PO Solver", "Full Wave"), "Full Wave", "Full Wave"),
                                        (("Full Wave",), "PO Solver", "Full Wave")):
            w = Window()
            w.window._confirm_python_script_close = lambda *_: True
            pages = {}
            for name in running:
                pages[name] = page = w.go(name)
                enter(page, rocket, "1, 1.5, 2", "0", "0, 10, 20, 30")
                page.axes["azimuths_deg"].set_range(0., 180., .5)
                ready(page)
                page.output.edit.setText(f"closed_{name.split()[0]}_{len(said)}")
                page.output.edit.editingFinished.emit()
                solve(page, wait=False)
            w.go(shown)
            still = [name for name in running if pages[name].job_is_running()]
            said.clear()
            closed = w.window.close()
            names = " and ".join(still)
            check(f"{names} running, {shown} shown", (closed, w.shown(), said), (False, goes_to, [(
                f"{names} Still Running", f"{names} {'were' if len(still) > 1 else 'was'} told to stop. Wait a moment, then close GRIM again. Existing output will be kept.")]))
            took = until(lambda: not any(page.job_is_running() for page in pages.values()), 60)
            states = [run.state for page in pages.values() for run in page.runs.runs]
            left = [p.name for p in work.glob("closed_*")]
            check("  both stop, no file is left", (states, left), (["Canceled"] * len(running), []))
            said.clear()
            check("  then it closes", (w.window.close(), said), (True, []))
            print(f"   stopped within {took:.2f} s")

    print("=== WRONG:" if wrong else "=== all right", *wrong, sep="\n    " if wrong else " ")
    sys.stdout.flush()
    shutil.rmtree(work, ignore_errors=True)
    os._exit(bool(wrong))


if __name__ == "__main__":
    main()
