"""switching.py CHECKOUT [SEED] [seconds=60] [loud=1]: random clicks in GRIM's window, back and forth between PO Solver, Full Wave and other tabs.

Frequencies and coatings are entered, meshes chosen, saved anew, deleted and brought back, runs begun and canceled, the
other tab's setup taken over, the window hidden and shown, with short waits in between. All the while nothing may be tried
in a tab that is not shown, nor while a run goes on in either one. Then the window is left alone. Each tab must tell the
same, once it is shown, as one that is opened anew with the same entries, and every run must have ended by its own method.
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
HERE = Path(__file__).resolve()
sys.path[:0] = [str(tree), str(tree / "tools/GHOST"), str(tree / "GRIM_Backend/tests"), str(HERE.parents[2] / "checks"), str(HERE.parents[2] / "checks/full_wave")]
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
option = dict(each.split("=") for each in sys.argv[3:])


def main():
    from GRIM_Backend.tests import test_plot_window as W
    from PySide6.QtCore import QEvent
    from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
    from GRIM_Backend.geometry.surface import read_surface_blocks
    from GRIM_Backend.po import workspace
    from bodies import ball_mesh, write_stl
    from po_method import choose, new_page, tab_in
    assert Path(workspace.__file__).resolve().is_relative_to(tree)

    class One(W.WindowTestCase):
        def runTest(self):
            pass

    One.setUpClass()
    one = One()
    one.setUp()
    app, window = QApplication.instance(), one.window
    window.resize(1400, 860)
    QMessageBox.question = staticmethod(lambda *_args, **_more: QMessageBox.StandardButton.Yes)
    wrong, chance = [], random.Random(seed)
    QFileDialog.getOpenFileName = staticmethod(lambda *_args, **_more: (str(work / "magnetic_100mil.csv"), ""))
    sys.excepthook = lambda kind, value, trace: wrong.append(f"{kind.__name__}: {value}")
    threading.excepthook = lambda told: wrong.append(f"in a thread {told.exc_type.__name__}: {told.exc_value}")
    work = Path(tempfile.mkdtemp())
    store = work / "store"
    store.mkdir()
    write_stl(str(store / "ball.stl"), ball_mesh(4.0, 3))
    write_stl(str(store / "large_ball.stl"), ball_mesh(9.0, 4))
    write_stl(str(store / "rocket.stl"), read_surface_blocks(str(tree / "GRIM_Backend/assembly/example/rocket.stl"))[0])
    write_stl(str(store / "open_ball.stl"), ball_mesh(5.0, 2)[:-4])
    (store / "damaged.stl").write_bytes((store / "ball.stl").read_bytes()[:3000])
    shutil.copy(tree / "GRIM_Backend/po/example/magnetic_100mil.csv", work)
    names = [each.stem for each in sorted(store.glob("*.stl"))]
    meshes = [work / f"{each}.stl" for each in ("one", "two", "three")]
    for mesh in meshes:
        shutil.copy(store / "ball.stl", mesh)
    tabs = window.main_tabs
    titles = [tabs.tabText(index) for index in range(tabs.count())]
    PO, FULL = titles.index("PO Solver"), titles.index("Full Wave")
    others = [titles.index(each) for each in ("Plotting", "FREDDY", "Python")]
    page = {}

    def shown():
        return {PO: page.get("po"), FULL: page.get("full")}.get(tabs.currentIndex())

    tried = {}                                              # page: when it began to try what it must not

    def watch():
        """Nothing is tried behind another tab, nor beside a run. A trial may take a moment to end."""
        run = any(each.goes_on() for each in page.values())
        for name, each in page.items():
            survey = each._survey
            trying = survey is not None and survey.running() and (survey.blocks is not None and (
                getattr(survey, "size_of_skin", None) is not None if name == "full" else survey.round_body is not None))
            if trying and (run or not each.isVisible()):
                since = tried.setdefault(name, time.perf_counter())
                if time.perf_counter() - since > 3.0 and not survey._stop.is_set():
                    wrong.append(f"{name} tried for {time.perf_counter() - since:.1f} s {'beside a run' if run else 'behind another tab'}")
                    tried[name] = time.perf_counter() + 1e9
            else:
                tried.pop(name, None)

    def spin(seconds):
        begun = time.perf_counter()
        while time.perf_counter() - begun < seconds:
            app.processEvents()
            watch()
            time.sleep(0.002)

    def until(done, limit):
        begun = time.perf_counter()
        while not done():
            app.processEvents()
            watch()
            time.sleep(0.005)
            if time.perf_counter() - begun > limit:
                return False
        return True

    def quiet(each):
        return not (each._look.isActive() or each._thread is not None or each._waiting is not None or
                    each._survey is not None and each._survey.running()) and not [run for run in each.runs.runs if run.state not in ("Done", "Failed", "Canceled")]

    def patiently(do):
        for left in range(200, -1, -1):                     # Windows refuses while the file is open for reading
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

    def enter(each, key, text):
        each.axes[key].list.setText(text)
        each.axes[key].mode.setCurrentIndex(0)

    for index, name, text in ((PO, "po", "1"), (FULL, "full", "1.2")):
        tabs.setCurrentIndex(index)
        each = page[name] = tab_in(window, "full_wave" if name == "full" else "po").workspace
        for key, entered in zip(each.axes, (text, "90, 180, 270", "0")):
            enter(each, key, entered)
        each.mesh._choose(str(meshes[name == "full"]))
        each._choose_units("inches")

    def solve():
        if (each := shown()) is not None:
            each.output.propose(f"run_{len(each.runs.runs)}_{chance.random():.6f}", str(work))
            each.solve_button.click()

    def cancel():
        if (each := shown()) is not None and each.runs.runs:
            each.runs.select(each.runs.runs[-1])
            each.runs.remove_button.click()

    def coat():
        if (each := shown()) is not None and "" in each.materials.lines():
            choice = each.materials.choice("")
            choice.setCurrentIndex(choice.findText(chance.choice(("Material file\u2026", "Metal (PEC)"))))
            choice.activated.emit(choice.currentIndex())

    def deleted():
        if (each := shown()) is not None and (mesh := Path(each.mesh.path())).name:
            if mesh.exists():
                patiently(mesh.unlink)
            spin(chance.random() * 0.4)
            if chance.random() < 0.8:
                put(chance.choice(names), mesh)

    mimicked = []

    def mimic():
        if (each := shown()) is not None and each.mimic_button.isEnabled():
            other = page["po" if each is page["full"] else "full"]
            before = each.method.currentData(), each.advanced.bounces(), each.flip_normals.isChecked()
            there = Path(other.mesh.path()).is_file()
            each.mimic_button.click()
            if there:
                mimicked.append(1)
                for key in ("mesh", "units", "area", "materials", "looks"):
                    if each.entries()[key] != other.entries()[key]:
                        wrong.append(f"mimic left {key}: {each.entries()[key]!r} instead of {other.entries()[key]!r}")
                after = each.method.currentData(), each.advanced.bounces(), each.flip_normals.isChecked()
                if after[1:] != before[1:] or after[0] != before[0] and each.method.currentData() != "po":
                    wrong.append(f"mimic changed {before} to {after}")

    def on_shown(do):
        return lambda: do(shown()) if shown() is not None else None

    actions = {
        "the other tab": (8, lambda: tabs.setCurrentIndex(FULL if tabs.currentIndex() == PO else PO)),
        "another tab": (2, lambda: tabs.setCurrentIndex(chance.choice(others))),
        "method": (2, on_shown(lambda each: choose(each, chance.choice(("po", "po_ghost"))) if each is page["po"] else None)),
        "frequency": (3, on_shown(lambda each: enter(each, "frequencies_ghz", chance.choice(["1", "0.7", "1, 1.5", "2", "1.2", "0.5, 0.9"])))),
        "saved anew": (3, lambda: put(chance.choice(names), chance.choice(meshes))),
        "to the front": (3, lambda: [app.sendEvent(each, QEvent(QEvent.Type.WindowActivate)) for each in (window, *page.values())]),
        "another mesh": (2, on_shown(lambda each: each.mesh._choose(str(chance.choice(meshes))))),
        "coat": (1, coat),
        "deleted": (1, deleted),
        "solve": (2, solve),
        "cancel": (2, cancel),
        "mimic": (3, mimic),
        "hidden": (1, lambda: (window.hide(), spin(chance.random() * 0.3), window.show())),
        "minimized": (1, lambda: (window.showMinimized(), spin(chance.random() * 0.3), window.showNormal())),
    }
    begun, count = time.perf_counter(), {}
    while time.perf_counter() - begun < float(option.get("seconds", 60)):
        name = chance.choices(list(actions), [weight for weight, _do in actions.values()])[0]
        if option.get("loud"):
            print(f"{time.perf_counter() - begun:5.1f} {name}", flush=True)
        try:
            actions[name][1]()
        except Exception as exc:
            wrong.append(f"{name}: {type(exc).__name__}: {exc}")
        count[name] = count.get(name, 0) + 1
        spin(chance.choice([0.0, 0.01, 0.05, 0.2, 0.6, 1.5]) * chance.random())
    plain = lambda text: re.sub(r"Takes .*?(?= and [\d.,]+ GB| for )", "Takes some time", text)
    tell = lambda each: dict(size=each.mesh_size.text(), time=plain(each.run_time.text()), hint=each.mesh_hint.text() if each.mesh_hint.isVisibleTo(each) else "",
                             method=each.method.currentData(), methods=[each.method.model().item(index).isEnabled() for index in range(each.method.count())], blocks=each._block_names())
    said = []
    idle = lambda: not any(each.job_is_running() for each in page.values())
    for name, index in (("po", PO), ("full", FULL)):
        each = page[name]
        tabs.setCurrentIndex(index)
        if not idle():
            print(f"a run goes on as {name} is opened in the end; the tab tells {each.run_time.text()!r}", flush=True)
        if not until(lambda: idle() and quiet(each), 240.0):    # a run in the other tab holds back the time here
            wrong.append(f"{name} never quiet: look {each._look.isActive()}, thread {each._thread}, waiting {each._waiting}, runs {[run.state for run in each.runs.runs]}")
        if not Path(each.mesh.path()).exists():
            put("ball", Path(each.mesh.path()))
        app.sendEvent(each, QEvent(QEvent.Type.WindowActivate))
        spin(0.3)
        until(lambda: quiet(each), 60.0)
        if getattr(each, "_lost", ""):                      # "The method is now PO." stays until a choice, and a new page can't know of it
            choose(each, "po")
        here = tell(each)
        fresh = new_page("full_wave" if name == "full" else each.method.currentData())
        fresh.resize(1400, 860)
        fresh.show()
        fresh.enter(each.entries())
        fresh._look_at_files()
        until(lambda: fresh._survey is not None and not fresh._reading() and quiet(fresh), 60.0)
        spin(0.3)
        until(lambda: quiet(fresh), 60.0)
        there = tell(fresh)
        for key in here:
            if here[key] != there[key]:
                wrong.append(f"{name}, {key}: {here[key]!r} instead of {there[key]!r}")
        fresh.hide()
        for run in each.runs.runs:
            if run.state == "Failed":
                print(f"a run failed: {run.said}"[:200], flush=True)
            if run.state == "Done" and bool(run.record.get("full_wave")) != (name == "full"):
                wrong.append(f"{name} has a run by another method: {run.looks()}")
        states = [run.state for run in each.runs.runs]
        said.append(f"{name}: runs {dict((state, states.count(state)) for state in dict.fromkeys(states))}, in the end {here['size']} | {here['time']} | {here['hint'][:60]}")
    print(f"seed {seed}: {sum(count.values())} actions, {count.get('the other tab', 0)} times to the other tab, {len(mimicked)} setups taken over")
    print("   " + "\n   ".join(said))
    print("=== WRONG" if wrong else "=== right", *dict.fromkeys(wrong), sep="\n    ")
    sys.stdout.flush()
    shutil.rmtree(work, ignore_errors=True)
    os._exit(bool(wrong))


if __name__ == "__main__":
    main()
