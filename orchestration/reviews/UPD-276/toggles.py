"""toggles.py CHECKOUT SEED [seconds=40]: random clicks in the PO Solver tab while it reads meshes and tries how fast they are.

Methods are changed, frequencies and coatings entered, meshes chosen, saved anew, deleted and brought back, runs begun and
canceled, the tab hidden and shown, with short waits in between. Then the tab is left alone, comes to the front, and must tell
the same as one that is opened anew with the same entries. Prints each action with loud=1.
"""
import os
import random
import re
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
tree = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(tree), str(tree / "tools/GHOST"), os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../checks/full_wave")]
option = dict(each.split("=") for each in sys.argv[3:])


def main():
    import numpy as np
    from PySide6.QtCore import QEvent
    from PySide6.QtWidgets import QApplication, QMessageBox
    from GRIM_Backend.geometry.surface import read_surface_blocks
    from GRIM_Backend.po.tab import PoSolverTab
    from bodies import ball_mesh, write_stl
    app = QApplication.instance() or QApplication([])
    QMessageBox.question = staticmethod(lambda *_args, **_more: QMessageBox.StandardButton.Yes)
    wrong, chance = [], random.Random(int(sys.argv[2]))
    sys.excepthook = lambda kind, value, trace: wrong.append(f"{kind.__name__}: {value}")
    threading.excepthook = lambda told: wrong.append(f"in a thread {told.exc_type.__name__}: {told.exc_value}")
    work = Path(tempfile.mkdtemp())
    store = work / "store"
    store.mkdir()
    write_stl(str(store / "ball.stl"), ball_mesh(4.0, 3))
    write_stl(str(store / "large_ball.stl"), ball_mesh(9.0, 4))
    write_stl(str(store / "rocket.stl"), read_surface_blocks(str(tree / "GRIM_Backend/assembly/example/rocket.stl"))[0])
    open_ball = ball_mesh(5.0, 2)[:-4]
    write_stl(str(store / "open_ball.stl"), open_ball)
    (store / "damaged.stl").write_bytes((store / "ball.stl").read_bytes()[:3000])
    shutil.copy(tree / "GRIM_Backend/po/example/magnetic_100mil.csv", work)
    names = [each.stem for each in sorted(store.glob("*.stl"))]
    meshes = [work / "one.stl", work / "two.stl"]
    for mesh in meshes:
        shutil.copy(store / "ball.stl", mesh)

    sys.path.insert(1, str(Path(__file__).resolve().parents[2] / "checks"))
    from po_method import choose, with_boxes

    def new_tab():
        tab = PoSolverTab()
        tab.ensure_loaded()
        tab.resize(1400, 900)
        tab.show()
        return tab, with_boxes(tab.workspace)   # the "Method" list, since UPD-283

    def spin(seconds):
        begun = time.perf_counter()
        while time.perf_counter() - begun < seconds:
            app.processEvents()
            time.sleep(0.002)

    def until(done, limit):
        begun = time.perf_counter()
        while not done():
            app.processEvents()
            time.sleep(0.005)
            if time.perf_counter() - begun > limit:
                return False
        return True

    def quiet(page):
        runs = [run for run in page.runs.runs if run.state not in ("Done", "Failed", "Canceled")]
        return not (page._look.isActive() or page._thread is not None or page._waiting is not None or
                    page._survey is not None and page._survey.running()) and not [run for run in runs if "%" in run.state or run.state == "Waiting"]

    def patiently(do):
        for left in range(200, -1, -1):         # Windows refuses while the file is open for reading
            try:
                return do()
            except PermissionError:
                if not left:
                    raise
                spin(0.02)

    def put(name, mesh):
        new = mesh.with_suffix(".new")
        shutil.copyfile(store / f"{name}.stl", new)
        patiently(lambda: os.replace(new, mesh))

    entered = {"frequencies_ghz": "1", "azimuths_deg": "90, 180, 270", "elevations_deg": "0"}

    def enter(page, key, text):
        page.axes[key].list.setText(text)
        page.axes[key].mode.setCurrentIndex(0)

    tab, page = new_tab()
    for key, text in entered.items():
        enter(page, key, text)
    page.mesh._choose(str(meshes[0]))
    page._choose_units("inches")

    def solve():
        page.output.propose(f"run_{len(page.runs.runs)}_{chance.random():.6f}", str(work))
        page.solve_button.click()

    def cancel():
        if page.runs.runs:
            page.runs.select(page.runs.runs[-1])
            page.runs.remove_button.click()

    def frequency():
        entered["frequencies_ghz"] = chance.choice(["1", "0.7", "1, 1.5", "2", "1.2", "0.5, 0.9"])
        enter(page, "frequencies_ghz", entered["frequencies_ghz"])

    def coat():
        choice = page.materials.choice("")
        file = chance.choice([str(work / "magnetic_100mil.csv"), ""])
        choice.set_path(file) if hasattr(choice, "set_path") else None
        if hasattr(choice, "changed"):
            choice.changed.emit()

    def deleted():
        mesh = Path(page.mesh.path())
        if mesh.exists():
            patiently(mesh.unlink)
        spin(chance.random() * 0.4)
        if chance.random() < 0.8:
            put(chance.choice(names), mesh)

    actions = {
        "full wave": (6, lambda: page.full_wave.isEnabled() and page.full_wave.click()),
        "round body": (2, lambda: page.round_body.isEnabled() and page.round_body.click()),
        "frequency": (3, frequency),
        "saved anew": (3, lambda: put(chance.choice(names), Path(page.mesh.path()))),
        "to the front": (3, lambda: app.sendEvent(page, QEvent(QEvent.Type.WindowActivate))),
        "another mesh": (2, lambda: page.mesh._choose(str(chance.choice(meshes)))),
        "deleted": (1, deleted),
        "solve": (2, solve),
        "cancel": (2, cancel),
        "hidden": (1, lambda: (tab.hide(), spin(chance.random() * 0.3), tab.show())),
        "units": (1, lambda: page._choose_units("inches")),
    }
    begun, count = time.perf_counter(), 0
    while time.perf_counter() - begun < float(option.get("seconds", 40)):
        name = chance.choices(list(actions), [weight for weight, _do in actions.values()])[0]
        if option.get("loud"):
            print(f"{time.perf_counter() - begun:5.1f} {name}", flush=True)
        try:
            actions[name][1]()
        except Exception as exc:
            wrong.append(f"{name}: {type(exc).__name__}: {exc}")
        count += 1
        spin(chance.choice([0.0, 0.01, 0.05, 0.2, 0.6, 1.5]) * chance.random())
    if not until(lambda: quiet(page), 90.0):
        wrong.append(f"never quiet: look {page._look.isActive()}, thread {page._thread}, waiting {page._waiting}, runs {[run.state for run in page.runs.runs]}")
    if not Path(page.mesh.path()).exists():
        put("ball", Path(page.mesh.path()))
    page._choose_units("inches")
    app.sendEvent(page, QEvent(QEvent.Type.WindowActivate))
    spin(0.3)
    until(lambda: quiet(page), 60.0)
    plain = lambda text: re.sub(r"Takes .*?(?= and [\d.,]+ GB| for )", "Takes some time", text)
    tell = lambda page: dict(size=page.mesh_size.text(), time=plain(page.run_time.text()), hint=page.mesh_hint.text() if page.mesh_hint.isVisibleTo(page) else "",
                             full=(page.full_wave.isEnabled(), page.full_wave.isChecked()), round=(page.round_body.isEnabled(), page.round_body.isChecked()),
                             tip=page.full_wave.toolTip(), blocks=page._block_names())
    if getattr(page, "_lost", ""):              # "The method is now PO." stays until a choice, and a new tab can't know of it
        print("the line of the method that was lost:", page.mesh_hint.text())
        choose(page, "po")
    here = tell(page)
    fresh_tab, fresh = new_tab()
    for key, text in entered.items():
        enter(fresh, key, text)
    fresh.mesh._choose(page.mesh.path())
    fresh._choose_units("inches")
    until(lambda: fresh._survey is not None and not fresh._reading() and quiet(fresh), 60.0)
    for box in ("full_wave", "round_body"):
        if getattr(page, box).isChecked() != getattr(fresh, box).isChecked():
            getattr(fresh, box).click()
    until(lambda: quiet(fresh), 60.0)
    spin(0.3)
    until(lambda: quiet(fresh), 60.0)
    there = tell(fresh)
    for key in here:
        if here[key] != there[key]:
            wrong.append(f"{key}: {here[key]!r} instead of {there[key]!r}")
    for run in page.runs.runs:
        if run.state == "Failed":
            print(f"a run failed: {run.said}"[:300], flush=True)
    states = [run.state for run in page.runs.runs]
    print(f"seed {sys.argv[2]}: {count} actions, runs {dict((state, states.count(state)) for state in dict.fromkeys(states))}, in the end {here['size']} | {here['time']} | {here['hint'][:60]} -> " + ("right" if not wrong else "WRONG " + "; ".join(dict.fromkeys(wrong))[:700]), flush=True)
    os._exit(bool(wrong))


if __name__ == "__main__":
    main()
