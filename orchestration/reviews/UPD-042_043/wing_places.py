"""Is a wing part recognized when the body mesh already holds that wing, a little off its place? And only then?

    wing_places.py CHECKOUT

A wing 12 cm wide, 16 mm thick and 40 cm long on a 40 x 100 x 20 cm box, 3 GHz. "Kept" is the wing's own level with that mesh
against the same wing with a mesh that has none, in dB. About 15 seconds.
"""
import os
import sys
import warnings
from pathlib import Path

root = Path(sys.argv.pop(1)).resolve()
sys.path[:0] = [str(root), str(root / "tools/GHOST")]
import numpy as np

from ghost_backend.assembly import mesh_estimate, workflow
from tests import test_assembly_features as shared
from tests.test_assembly_features import amplitude, box, load, write_stl

warnings.filterwarnings("ignore")
WIDE, HIGH, ROOT, TIP, UP = 0.12, 0.016, (0.2, 0.0, 0.0), (0.6, 0.0, 0.0), (0.0, 0.0, 1.0)
SECTION = [(-WIDE / 2, 0.0), (0.0, HIGH / 2), (WIDE / 2, 0.0), (0.0, -HIGH / 2)]
GRID = dict(frequencies_ghz=[3.0], azimuths_deg=np.arange(0.0, 360.0, 15.0), elevations_deg=[-35.0, -10.0, 4.0, 25.0, 60.0])


class Files(shared.BuildFiles):
    def runTest(self):
        pass


def wing_mesh(up=0.0, tilt=0.0, along=0.0, end=0.6):
    """The same wing as triangles: moved up, tilted by so many degrees, moved along the body, or ending earlier."""
    turn = np.radians(tilt)
    x, normal = np.array([0.0, np.cos(turn), -np.sin(turn)]), np.array([0.0, np.sin(turn), np.cos(turn)])
    ends = [np.array([at, along, up]) + np.array([a * x + b * normal for a, b in SECTION]) for at in (0.2, end)]
    sides = [t for i in range(4) for j in [(i + 1) % 4] for t in ([ends[0][i], ends[1][i], ends[1][j]], [ends[0][i], ends[1][j], ends[0][j]])]
    mesh = np.array(sides + [[e[0], e[i], e[i + 1]] for e in ends for i in (1, 2)])
    out = np.einsum("ij,ij->i", mesh[:, 0] - mesh.mean((0, 1)), np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0])).sum()
    return mesh if out > 0 else mesh[:, ::-1]


def level(field):
    return 10.0 * np.log10(4.0 * np.pi * np.mean(np.abs(field[..., :2]) ** 2) + 1e-30)


files = Files()
files.setUp()
folder = files.dir
body = files.body("body.grim", GRID["azimuths_deg"], GRID["elevations_deg"])
text = "title: w\nsegment: loop\nproperties: 2 -20 0 0 0\n" + "".join(
    f"{a} {b} {c} {d}\n" for (a, b), (c, d) in zip(SECTION, SECTION[1:] + SECTION[:1]))
(folder / "wing.geo").write_text(text)
PART = dict(name="main", geometry_units="meters", sections=[dict(geometry=str(folder / "wing.geo"), root=ROOT, tip=TIP, normal=UP)])


def build(base, mesh, units="meters"):
    """The wing's own field and what the check says about it; a text instead of a field when it is refused."""
    write_stl(folder / "skin.stl", mesh)
    for old in folder.glob("vehicle*.grim"):
        old.unlink()
    try:
        plan = files.plan(base, "vehicle.grim", surface_mesh=str(folder / "skin.stl"), wings=[PART], line_locations_csv=None,
                          line_datasets={}, coordinate_units=units)
    except ValueError as refused:
        return str(refused), []
    workflow.execute_feature_assembly(plan)
    return amplitude(load(folder / "vehicle.grim")) - amplitude(load(base)), [t for t in plan.validation_warnings if "ing 'main'" in t]


bad, true = 0, build(body, box())[0]
print("A body response without the wing; the mesh holds it:")
for name, moved in (("in its place", {}), ("3 mm higher", dict(up=0.003)), ("4.5 mm higher", dict(up=0.0045)), ("7.5 mm higher", dict(up=0.0075)),
                    ("tilted by 6 degrees", dict(tilt=6.0)), ("2 cm further back", dict(along=-0.02)), ("ends 11 cm earlier", dict(end=0.49))):
    found, said = build(body, np.concatenate([box(), wing_mesh(**moved)]))
    kept = level(found) - level(true)
    wrong = abs(kept) > 0.5 and not said
    bad += wrong
    print(f"  {'WRONG' if wrong else 'right'}  {name:21s} kept {kept:+7.1f} dB; {said[0][:60] + '...' if said else 'not a word'}")
print("A body response estimated from the mesh that holds the wing; the part would count twice:")
for up in (0.0, 0.004, 0.0075, 0.012):
    skin = np.concatenate([box(), wing_mesh(up=up)])
    write_stl(folder / "estimate.stl", skin)
    estimate = mesh_estimate.estimate_body_from_mesh(folder / "estimate.stl", units="meters", output_grim=folder / f"e{up}.grim", **GRID)["output"]
    found, said = build(estimate, skin)
    wrong = not isinstance(found, str) and not said
    bad += wrong
    print(f"  {'WRONG' if wrong else 'right'}  {up * 1000:4.1f} mm higher: {'refused' if isinstance(found, str) else 'built, ' + (said[0][:60] if said else 'not a word')}")
print("No wing in the mesh, but the part's places are read as inches, so that it lies inside the body:")
found, said = build(body, box(), units="inches")
wrong = any("already in the body mesh" in t for t in said) or not said
bad += wrong
print(f"  {'WRONG' if wrong else 'right'}  adds {level(found):.0f} dBsm; {said[0][:90] if said else 'not a word'}")
files.doCleanups()
print("ALL RIGHT" if not bad else f"{bad} WRONG")
sys.exit(bool(bad))
