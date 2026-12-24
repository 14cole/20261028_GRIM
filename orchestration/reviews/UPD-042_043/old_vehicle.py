"""Does a vehicle saved by an older GRIM keep its result when its line CSV is chosen again?

    old_vehicle.py CHECKOUT

A version 9 vehicle has a seam, seen 3 degrees above the skin. Its fade of 10 degrees was the default then and stood nowhere in the
file. Compared: opened and built; built after choosing the CSV again; and a new vehicle opened afterwards, which must not inherit
anything. About 10 seconds.
"""
import json
import os
import shutil
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
root = Path(sys.argv.pop(1)).resolve()
sys.path[:0] = [str(root), str(root / "tools/GHOST")]
import numpy as np

from tests import test_assembly_grim as shared
from tests.test_assembly_features import amplitude, load


class Window(shared.PanelGuidance):
    def runTest(self):
        pass


def opened():
    w = Window()
    w.wing = dict(name="Main", geometry_units="meters",
                  sections=[dict(geometry="wing.geo", root=[0.22, 0, 0], tip=[0.4, 0, 0], normal=[0, 0, 1])])
    w.setUp()
    w.low = w.body("low.grim", np.arange(0.0, 360.0, 30.0), (3.0,))
    return w


def vehicle(w, name, version, settings):
    values = shared.WingRecipes.values(w, wings=[], base_grim="low.grim")
    path = shared.write_feature_assembly_recipe(values, w.dir / name, name="study", variant="a")
    saved = json.loads(path.read_text())
    saved["version"] = version
    saved["values"]["line_response_settings"] = settings
    path.write_text(json.dumps(saved))
    return path


def seam(w):
    """Mean level of what the parts add, dBsm, and what the window says about a fade."""
    if not all(w.panel.line_mapping.mapping().values()):
        w.panel.line_mapping.set_path("seam", str(w.dir / "seam.grim"))
        w.wait()
    for old in w.dir.glob("out*.grim"):
        old.unlink()                    # GRIM would ask before it replaces them
    w.panel.build_button.click()
    w.wait()
    added = amplitude(load(w.panel.output_picker.path())) - amplitude(load(w.dir / "low.grim"))
    told = "weakened" in w.panel.validation_warning_label.text()
    return 10.0 * np.log10(4.0 * np.pi * np.mean(np.abs(added[..., :2]) ** 2)), told


w = opened()
older = vehicle(w, "older.assembly.json", 9, {})
w.panel.load_recipe_path(older)
w.wait()
first = seam(w)
(w.dir / "moved").mkdir()
shutil.copy(w.dir / "lines.csv", w.dir / "moved" / "lines.csv")
w.pick(w.panel.line_csv_picker, w.dir / "moved" / "lines.csv")
again = seam(w)
w.panel.load_recipe_path(vehicle(w, "next.assembly.json", 9, {"seam": {"grazing_taper_deg": 0.0}}))
w.wait()
other = seam(w)
w.doCleanups()
for name, (level, told) in (("opened and built", first), ("its line CSV chosen again", again), ("another vehicle without a fade, opened next", other)):
    print(f"{name:45s} {level:7.2f} dBsm, {'says' if told else 'says nothing'} about a fade")
kept, own = abs(first[0] - again[0]) < 0.01, other[0] - first[0] > 5.0
print("ALL RIGHT" if kept and own else "WRONG: " + ("the result changed without a word" if not kept else "the next vehicle inherits the fade"))
sys.exit(not (kept and own))
