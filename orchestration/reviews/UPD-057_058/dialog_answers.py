"""What the window "Estimate the body from its mesh" fills in and tells, in the real Assembly tab.

    dialog_answers.py CHECKOUT [coating,time]

coating: two vehicles in two folders, each with a coating file of the same name. For the vehicle that is open the window must offer its
         own file, whichever vehicle was estimated last.
time:    the time that the window tells against the run that it starts, for a winged body, bare and coated, at 1 and 41 frequencies, at
         elevations 0 and 15. Both are measured in the running window, as somebody would see them. A minute and a half.
"""
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_LOGGING_RULES", "default.warning=false")
root = Path(sys.argv.pop(1)).resolve()
parts = sys.argv.pop(1).split(",") if len(sys.argv) > 1 else ["coating", "time"]
sys.path[:0] = [str(root), str(root / "tools/GHOST"), str(Path(__file__).resolve().parent)]
from tests.test_assembly_features import box, write_stl
from tests.test_assembly_grim import PanelGuidance

sys.argv[1:] = [str(root), "none"]              # only the shapes of that script
from steps_and_time import plane

HEADER = "frequency_hz,resistance_ohm,reactance_ohm\n"
wrong = 0


class Tab(PanelGuidance):
    def runTest(self):
        pass

    def filled(self, mesh, coating, frequencies, azimuths, elevations="0"):
        dialog = self.estimate_dialog()
        dialog.mesh.set_path(str(mesh))
        dialog.mesh.editing_finished.emit()
        dialog.units.setCurrentIndex(dialog.units.findData("meters"))
        dialog.coating.set_path(str(coating or ""))
        for key, text in (("frequencies_ghz", frequencies), ("azimuths_deg", azimuths), ("elevations_deg", elevations)):
            dialog.axes[key].setText(text)
        return dialog

    def run_it(self, dialog, output):
        dialog.output.set_path(str(output))
        dialog.accept()
        assert dialog.result() == 1, dialog.error.text()
        begun = time.perf_counter()
        self.panel.start_body_estimate(dialog.settings())
        while self.panel.job_is_running():
            self.app.processEvents()
            time.sleep(0.005)
        return time.perf_counter() - begun


tab = Tab()
tab.setUp()
if "coating" in parts:
    for name, row in (("first", "5,5"), ("second", "300,100")):
        folder = tab.dir / name
        folder.mkdir()
        write_stl(folder / "body.stl", box((1.0, 3.0, 0.5)))
        (folder / "coating.csv").write_text(f"{HEADER}2e9,{row}\n4e9,{row}\n")
        tab.run_it(tab.filled(folder / "body.stl", folder / "coating.csv", "3", "0:330:30"), folder / "body_estimate.grim")
        tab.wait()
    for name in ("second", "first"):
        folder = tab.dir / name
        tab.pick(tab.panel.base_picker, folder / "body_estimate.grim")
        tab.pick(tab.panel.surface_picker, folder / "body.stl")
        offered = Path(tab.estimate_dialog().coating.path())
        good = offered == folder / "coating.csv"
        wrong += not good
        print(f"{'right' if good else 'WRONG'} with the body of the {name} vehicle open, the window offers {offered.parent.name}/{offered.name}", flush=True)

if "time" in parts:
    write_stl(tab.dir / "plane.stl", plane(5))
    coating = tab.dir / "absorber.csv"
    coating.write_text(f"{HEADER}2e9,120,150\n20e9,120,150\n")
    for number, (file, frequencies, azimuths, elevation) in enumerate((
            (None, "10", "0:359:3", "0"), (coating, "10", "0:359:3", "0"), (None, "8:12:0.1", "0:354:6", "0"),
            (coating, "8:12:0.1", "0:348:12", "0"), (None, "10", "0:359:3", "15"), (coating, "8:12:0.1", "0:348:12", "15"))):
        dialog = tab.filled(tab.dir / "plane.stl", file, frequencies, azimuths, elevation)
        dialog.show()
        while dialog._look.isActive() or dialog._survey.running():
            tab.app.processEvents()
            time.sleep(0.005)
        entries = dialog.settings()
        told = dialog._survey.speed.seconds(len(entries["azimuths_deg"]), len(entries["frequencies_ghz"]))
        took = tab.run_it(dialog, tab.dir / f"out{number}.grim")
        good = 0.6 < told / took < 1.7
        wrong += not good
        print(f"{'right' if good else 'WRONG'} {'coated' if file else 'bare  '} {len(entries['frequencies_ghz']):3d} frequencies, {len(entries['azimuths_deg']):3d} looks, elevation {elevation:>2}: "
              f"told {told:5.1f} s, took {took:5.1f} s, so {told / took:.1f} times too long" if told > took else
              f"{'right' if good else 'WRONG'} {'coated' if file else 'bare  '} {len(entries['frequencies_ghz']):3d} frequencies, {len(entries['azimuths_deg']):3d} looks, elevation {elevation:>2}: "
              f"told {told:5.1f} s, took {took:5.1f} s, so {took / told:.1f} times too short", flush=True)
tab.doCleanups()
print("ALL RIGHT" if not wrong else f"{wrong} WRONG", flush=True)
os._exit(bool(wrong))
