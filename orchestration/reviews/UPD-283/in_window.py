"""in_window.py CHECKOUT [mouse;keys;taken;use;line;restart;anew;during]: the "Method" list of the PO Solver tab, used as a person would.

GRIM's example rocket, the same rocket with a hole, and a slab with a hole, which has no round body and, as it is open,
no full wave. The parts "use", "restart", "anew" and "during" also run on a version with the two check
boxes, to compare. Each line says what the tab shows; lines that begin with WRONG are faults.
"""
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
tree = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(tree), str(tree / "tools/GHOST"), str(Path(__file__).resolve().parents[2] / "checks"),
                str(Path(__file__).resolve().parents[2] / "checks/full_wave")]


def main():
    import numpy as np
    from PySide6.QtCore import QEvent, QPoint, QPointF, QSettings, Qt
    from PySide6.QtGui import QHelpEvent, QWheelEvent
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QToolTip
    from bodies import box, write_stl
    from po_method import choose, chosen, offered
    app = QApplication.instance() or QApplication([])
    from GRIM_Backend.geometry.surface import read_surface_blocks
    from GRIM_Backend.po import workspace
    assert Path(workspace.__file__).resolve().is_relative_to(tree), workspace.__file__
    parts = sys.argv[2].split(";") if len(sys.argv) > 2 else ["mouse", "keys", "taken", "use", "line", "restart", "anew", "during"]
    work, wrong = Path(tempfile.mkdtemp()), []
    rocket, hole, slab = work / "rocket.exo", work / "rocket_hole.stl", work / "slab.stl"
    shutil.copy(tree / "GRIM_Backend/po/example/rocket.exo", rocket)
    triangles = np.asarray(read_surface_blocks(str(rocket))[0])
    write_stl(str(hole), triangles[1:])
    write_stl(str(slab), box((0, 0, 0), (20, 6, 2))[1:])
    kept = QSettings(str(work / "kept.ini"), QSettings.Format.IniFormat)
    has_list = hasattr(workspace, "_METHODS")

    def new_page(settings=None):
        page = workspace.PoSolverWorkspace(settings=settings)
        page.resize(1400, 900)
        page.show()
        return page

    def until(done, limit=400.0):
        begun = time.perf_counter()
        while not done():
            app.processEvents()
            time.sleep(0.01)
            if time.perf_counter() - begun > limit:
                raise SystemExit("WRONG: waited too long")

    def rest(seconds):
        end = time.perf_counter() + seconds
        until(lambda: time.perf_counter() > end)

    def ready(page):
        until(lambda: page._survey is None or (not page._reading() and not page._look.isActive() and not page._survey.running()))

    def enter(page, mesh, frequencies="1", units="inches"):
        page.mesh._choose(str(mesh))
        page._choose_units(units)
        for entry, text in zip(page.axes.values(), (frequencies, "0, 45, 90", "0")):
            entry.list.setText(text)
            entry.mode.setCurrentIndex(0)
        ready(page)

    def says(page):
        return (chosen(page), page.mesh_hint.text() if page.mesh_hint.isVisible() else "",
                Path(page.output.path()).stem if page.output.path() else "",
                page.error.text() if page.error.isVisible() else "")

    def check(what, found, wanted):
        right = found == wanted
        wrong.extend([] if right else [what])
        print(f"{'ok   ' if right else 'WRONG'} {what}: {found!r}" + ("" if right else f"   wanted {wanted!r}"), flush=True)

    page = new_page(kept)
    enter(page, rocket)
    print("rocket:", says(page), "|", page.run_time.text(), "|", page.mesh_size.text())
    print("offered:", {each: offered(page, each)[0] for each in ("po", "po_ghost", "full_wave")})

    def popup(act, row, button=Qt.MouseButton.LeftButton):
        """Open the list with a click, then do this on one of its rows."""
        QTest.mouseClick(page.method, Qt.MouseButton.LeftButton)
        until(page.method.view().isVisible, 5)
        rest(1.2 * app.doubleClickInterval() / 1000)            # Qt takes a click that comes sooner for a double click
        view = page.method.view()
        place = view.visualRect(page.method.model().index(row, 0)).center()
        if act == "told":
            app.sendEvent(view.viewport(), QHelpEvent(QEvent.Type.ToolTip, place, view.viewport().mapToGlobal(place)))
            told = QToolTip.text()
            QTest.keyClick(view, Qt.Key.Key_Escape)
            return told
        QTest.mouseMove(view.viewport(), place)
        QTest.mouseClick(view.viewport(), button, pos=place)
        open_still = view.isVisible()
        if open_still:
            QTest.keyClick(view, Qt.Key.Key_Escape)
        ready(page)
        return page.method.currentData(), open_still

    if "mouse" in parts and has_list:
        print("== by mouse")
        check("entries", [page.method.itemText(i) for i in range(page.method.count())], ["PO", "PO with GHOST's round body", "Full wave"])
        for row, method in ((1, "po_ghost"), (2, "full_wave"), (0, "po"), (2, "full_wave"), (1, "po_ghost"), (0, "po")):
            check(f"click on row {row}", popup("click", row), (method, False))
            check("  the name of the file", Path(page.output.path()).stem, f"rocket_{method}")
            check("  Advanced can be opened", page.advanced.button.isEnabled(), method != "full_wave")
        for row in range(3):
            print("  tooltip", row, repr(popup("told", row)))
        enter(page, slab)
        for row in range(3):
            print("  slab, tooltip", row, offered(page, ("po", "po_ghost", "full_wave")[row])[0], repr(popup("told", row)))
        for row in (1, 2):
            check(f"slab, click on the gray row {row}", popup("click", row)[0], "po")
            check("  no word about the method", says(page)[1:], ("The mesh has holes. A closed one is safer.", "slab_po", ""))
        enter(page, rocket)

    if "keys" in parts and has_list:
        print("== by keyboard")
        page.method.setFocus()
        press = lambda key: (QTest.keyClick(page.method, key), ready(page), page.method.currentData())[-1]
        K = Qt.Key
        for key, method in ((K.Key_Down, "po_ghost"), (K.Key_Down, "full_wave"), (K.Key_Down, "full_wave"), (K.Key_Up, "po_ghost"),
                            (K.Key_Home, "po"), (K.Key_End, "full_wave"), (K.Key_PageUp, "po_ghost"), (K.Key_PageDown, "full_wave"),
                            (K.Key_P, "po"), (K.Key_F, "full_wave"), (K.Key_Home, "po")):
            check(f"{key.name}", press(key), method)
            time.sleep(0.5)                                     # letters typed close together are one word
        for mesh, offers in ((hole, None), (slab, None)):
            enter(page, mesh)
            can = [each for each in ("po", "po_ghost", "full_wave") if offered(page, each)[0]]
            page.method.setFocus()
            seen = set()
            for key in (K.Key_Down, K.Key_Down, K.Key_End, K.Key_F, K.Key_PageDown, K.Key_P, K.Key_Home, K.Key_Down, K.Key_Up):
                seen.add(press(key))
                time.sleep(0.45)
            check(f"{mesh.name}: only what can be chosen ({', '.join(can)})", seen <= set(can), True)
            choose(page, "po")
        enter(page, rocket)
        # The wheel scrolls the entries
        place = page.method.rect().center()
        for turned in (-120, 120):
            app.sendEvent(page.method, QWheelEvent(QPointF(place), QPointF(page.method.mapToGlobal(place)), QPoint(), QPoint(0, turned),
                                                   Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False))
            check(f"wheel {turned}", chosen(page), "po")

    if "taken" in parts and has_list:
        print("== another mesh takes the method away")
        for first, method, second in ((rocket, "full_wave", hole), (rocket, "po_ghost", slab), (rocket, "full_wave", slab)):
            enter(page, first)
            choose(page, method)
            ready(page)
            enter(page, second)
            line = says(page)[1]
            check(f"{method}, then {second.name}", (chosen(page), "The method is now PO." in line), ("po", True))
            print("     ", repr(line))
            page._choose_units("feet")
            ready(page)
            check("  stays with other units", "The method is now PO." in says(page)[1], True)
            print("     ", repr(says(page)[1]))
            page._choose_units("inches")
            page.axes["frequencies_ghz"].list.setText("2")
            ready(page)
            check("  stays with another frequency", says(page)[1], line)
            popup("click", 0)
            check("  ends with a click on PO", "The method is now PO." in says(page)[1], False)
            print("     ", repr(says(page)[1]))
            enter(page, first)
            check("  the first mesh again: no word, and the choice doesn't come back by itself", (chosen(page), says(page)[1]), ("po", ""))
        enter(page, rocket)
        choose(page, "full_wave")
        enter(page, hole)
        page.mesh.set_path("")
        page.mesh.editing_finished.emit()
        ready(page)
        check("without a mesh every method is offered, and nothing is said", ([offered(page, each)[0] for each in ("po", "po_ghost", "full_wave")], says(page)[1]),
              ([True] * 3, ""))

    def solve(page):
        page.solve_button.click()
        if page.error.isVisible():
            return print("WRONG: Solve says", page.error.text())
        until(lambda: not page.job_is_running())
        ready(page)

    if "use" in parts:
        print("== Use on a run while another mesh is open")
        runs = {}
        for method in ("po", "po_ghost", "full_wave"):
            enter(page, rocket)
            choose(page, method)
            solve(page)
            runs[method] = page.runs.runs[-1]
            print("  solved:", runs[method].looks(), "|", runs[method].state, "|", Path(runs[method].path).name)
        for mesh in (hole, slab):
            for method, run in runs.items():
                enter(page, mesh)
                page.runs.select(run)
                page.runs.use_button.click()
                ready(page)
                check(f"{mesh.name} open, Use on the run by {method}", (chosen(page), Path(page.mesh.path()).name), (method, "rocket.exo"))
        choose(page, "full_wave")

    if "line" in parts:
        print("== Use on a run by PO of the mesh that took the method away")
        enter(page, hole)
        choose(page, "po")
        solve(page)
        by_po = page.runs.runs[-1]
        enter(page, rocket)
        choose(page, "full_wave")
        enter(page, hole)
        check("the line stands", (chosen(page), "now PO" in page.mesh_hint.text()), ("po", True))
        page.runs.select(by_po)
        page.runs.use_button.click()
        ready(page)
        check("it ends with Use, although the list stands on PO already", (chosen(page), page.mesh_hint.text()), ("po", "The mesh has holes. A closed one is safer."))

    if "restart" in parts:
        print("== GRIM starts again")
        for method in ("po_ghost", "full_wave", "po"):
            enter(page, rocket)
            choose(page, method)
            page._remember()
            again = new_page(kept)
            ready(again)
            check(f"{method}", says(again)[:2], (method, ""))
            again.close()
            again.deleteLater()
        # The mesh has gone, or was saved anew with a hole, in between.
        choose(page, "full_wave")
        page._remember()
        data = rocket.read_bytes()
        rocket.unlink()
        again = new_page(kept)
        ready(again)
        print("  the mesh is gone:", says(again), "mesh", repr(again.mesh.path()))
        again.close()
        write_stl(str(work / "rocket.stl"), triangles)
        rocket.write_bytes(data)
        enter(page, work / "rocket.stl")
        choose(page, "full_wave")
        page._remember()
        write_stl(str(work / "rocket.stl"), triangles[1:])
        again = new_page(kept)
        ready(again)
        print("  the mesh has a hole now:", says(again))
        again.close()
        write_stl(str(work / "rocket.stl"), triangles)

    if "anew" in parts:
        print("== the mesh is saved anew while it is open")
        solid = work / "export.stl"
        write_stl(str(solid), triangles)
        enter(page, solid)
        choose(page, "full_wave")
        ready(page)
        print("  before:", says(page), "|", page.run_time.text())
        for holes, name in ((1, "with a hole"), (0, "closed again")):
            write_stl(str(solid), triangles[holes:])
            app.sendEvent(page, QEvent(QEvent.Type.WindowActivate))
            ready(page)
            print(f"  {name}:", says(page), "| full wave offered", offered(page, "full_wave")[0])
        choose(page, "full_wave")
        ready(page)
        print("  chosen again:", says(page), "|", page.run_time.text())

    if "during" in parts:
        print("== another method while a run goes on")
        enter(page, rocket, "1, 1.5")
        choose(page, "full_wave")
        page.solve_button.click()
        choose(page, "po")
        page.solve_button.click()
        choose(page, "po_ghost")
        page.solve_button.click()
        until(lambda: not page.job_is_running())
        ready(page)
        last = page.runs.runs[-3:]
        check("three runs in the order of Solve", [(run.state, bool(run.record.get("full_wave")), bool(run.record.get("round_body")), Path(run.path).stem.split("rocket_")[1].rstrip("_0123456789")) for run in last],
              [(workspace.DONE if hasattr(workspace, "DONE") else last[0].state, True, False, "full_wave"), (last[0].state, False, False, "po"), (last[0].state, False, True, "po_ghost")])
        check("the tab keeps the last choice", chosen(page), "po_ghost")

    print("=== WRONG:" if wrong else "=== all right", *wrong, sep="\n    " if wrong else " ")
    sys.stdout.flush()
    shutil.rmtree(work, ignore_errors=True)
    os._exit(bool(wrong))


if __name__ == "__main__":
    main()
