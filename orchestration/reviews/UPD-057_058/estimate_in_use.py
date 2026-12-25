"""An estimated body on its way through the suite: estimated, changed as a dataset, saved, and built into a vehicle.

    estimate_in_use.py CHECKOUT

UPD-052 (Plotting) keeps the mark of an estimate, UPD-043 and 053 (Assembly) write and read it. Checked with real files: whether the
mark survives saving, what the build says about the body, where it takes the nose from, whether a wing that the mesh holds is still
refused, and whether the built vehicle is marked as well. About 20 seconds.
"""
import inspect
import json
import sys
from pathlib import Path

root = Path(sys.argv.pop(1)).resolve()
sys.path[:0] = [str(root / "tools/GHOST"), str(root)]
import numpy as np

from GRIM_Backend.assembly.model import is_estimate
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.transforms import crop_dataset, offset_db, shift_dataset
from ghost_backend.assembly.mesh_estimate import estimate_body_from_mesh
from tests import test_assembly_features as shared

wrong = 0


def say(right, text):
    global wrong
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


class Vehicle(shared.BuildFiles):
    def runTest(self):
        pass


v = Vehicle()
v.setUp()
(v.dir / "wing.geo").write_text(shared.WING_GEO)
slab = shared.box((0.24, 0.12, 0.016)) + [0.31, 0.0, 0.0]                  # the wing that the mesh holds
shared.write_stl(v.dir / "box.stl", np.concatenate([shared.box(), slab]))
(v.dir / "absorber.csv").write_text("frequency_ghz,resistance_ohm,reactance_ohm\n2,120,90\n4,150,60\n")
wing = dict(name="main", sections=[dict(geometry=str(v.dir / "wing.geo"), root=[0.22, 0.0, 0.0], tip=[0.4, 0.0, 0.0], normal=[0, 0, 1])],
            geometry_units="meters")
frequencies, azimuths = [2.5, 3.0], np.arange(0.0, 360.0, 5.0)

shared.write_stl(v.dir / "front.stl", shared.box()[np.isclose(shared.box()[..., 1].min(axis=1), shared.box()[..., 1].max())])
skins = [("bare metal", None, {}), ("coated", v.dir / "absorber.csv", {})]
if "coated_area" in inspect.signature(estimate_body_from_mesh).parameters:                       # UPD-059
    skins.append(("coated in part", v.dir / "absorber.csv", dict(coated_area=v.dir / "front.stl")))
for skin, coating, more in skins:
    body = v.dir / f"{skin.replace(chr(32), chr(95))}.grim"
    estimate_body_from_mesh(v.dir / "box.stl", units="meters", output_grim=body, frequencies_ghz=frequencies,
                            azimuths_deg=azimuths, elevations_deg=[0.0, 5.0], coating=coating, **more)
    grid = RcsGrid.load(str(body))
    operations = {
        "as written": None,
        "loaded and saved": lambda g: g,
        "cropped to 3 GHz": lambda g: g.axis_crop(frequency_min=2.9, frequency_max=3.1),
        "every second azimuth": lambda g: g.axis_crop(azimuths=azimuths[::2]),
        "raised by 3 dB": lambda g: offset_db(g, 3.0),
        "turned by 90 degrees": lambda g: g.shift_azimuth(90.0),
        "added to itself": lambda g: g.coherent_add(g, metadata_attested=True),
    }
    for name, change in operations.items():
        path = body
        if change is not None:
            path = v.dir / f"{skin.replace(chr(32), chr(95))}_{name.replace(' ', '_')}.grim"
            try:
                saved = change(grid).save(str(path))
            except Exception as exc:
                say(False, f"{skin}, {name}: {type(exc).__name__}: {exc}")
                continue
            path = Path(saved) if saved else path
        marked = is_estimate(path)
        try:
            plan = v.plan(path, name=f"vehicle_{path.stem}.grim", study_frequencies_ghz=(3.0,))
            said = [str(text) for text in plan.validation_warnings]
            shared.workflow.execute_feature_assembly(plan)
            built = v.dir / f"vehicle_{path.stem}.grim"
            told = [text for text in said if "estimate" in text]
            nose = plan.provenance.get("nose_azimuth_source") if hasattr(plan, "provenance") else None
            with np.load(built, allow_pickle=False) as data:
                text = json.dumps({key: str(data[key]) for key in data.files if data[key].dtype.kind in "US"})
            say(marked and told and is_estimate(built) and ("coated as in absorber.csv" in told[0]) == (coating is not None) and ("on the area of front.stl" in told[0]) == bool(more),
                f"{skin}, {name}: marked {marked}, vehicle marked {is_estimate(built)}, nose from {nose or 'record: ' + ('assumed' if 'nose_azimuth_source' in text and 'assumed' in text else 'body file')}; says: {told[0][:120] if told else 'NOTHING'}")
            for text in said:
                if "nose" in text.lower() and "estimate from the mesh" not in text:
                    print(f"{'':10s}about the nose: {text[:170]}")
        except ValueError as exc:
            say(False, f"{skin}, {name}: build refused: {str(exc)[:200]}")
        try:
            v.plan(path, name="double.grim", wings=[wing], study_frequencies_ghz=(3.0,))
            say(False, f"{skin}, {name}: the wing that the mesh holds is counted twice")
        except ValueError as exc:
            say("twice" in str(exc) or "already" in str(exc), f"{skin}, {name}: with the wing as a part: {str(exc)[:150]}")
v.doCleanups()
print("ALL RIGHT" if not wrong else f"{wrong} WRONG")
sys.exit(bool(wrong))
