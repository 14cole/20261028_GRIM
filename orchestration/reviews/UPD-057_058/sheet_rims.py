"""Does the rim of a fin without thickness count, however the fin lies in the drawing?

    sheet_rims.py CHECKOUT

The guide asks for such fins to be drawn from both sides. A plate of 0.3 x 0.2 m drawn that way is turned to 200 positions, and the
looks are turned with it, so every position must give the same levels. Judged from 2 to 25 degrees off the plate's plane, where its rim
matters most. Then a body with two fins, drawn in meters, millimeters and inches. About 20 seconds.
"""
import sys
from pathlib import Path

root = Path(sys.argv.pop(1)).resolve()
sys.path[:0] = [str(root / "tools/GHOST"), str(root)]
import numpy as np
from scipy.spatial.transform import Rotation

from ghost_backend.assembly.mesh_estimate import MeshBody, MeshShape
from tests.test_assembly_features import box

rng = np.random.default_rng(3)
db = lambda power: 10.0 * np.log10(np.maximum(power, 1e-300))


def two_sided(corners):
    a, b, c, d = np.asarray(corners, float)
    front = np.array([[a, b, c], [a, c, d]])
    return np.concatenate([front, front[:, ::-1]])


def level(mesh, looks, ghz=10.0):
    """Mean of |F|^2 over the looks for VV + HH + 2 VH, which does not depend on how the bases lie."""
    shape = MeshShape(mesh)
    field = MeshBody(shape, bounces=1).fields(looks, np.array([ghz]), workers=1)[:, 0]
    return (np.abs(field) ** 2 @ [1.0, 1.0, 2.0]).mean(), len(shape.edges)


wrong = 0
plate = two_sided([[-0.15, -0.1, 0], [0.15, -0.1, 0], [0.15, 0.1, 0], [-0.15, 0.1, 0]])
turn, up = rng.uniform(0, 2 * np.pi, 60), np.radians(rng.uniform(2, 25, 60))
looks = np.stack([np.cos(up) * np.cos(turn), np.cos(up) * np.sin(turn), np.sin(up)], 1)
flat, rims = level(plate, looks)
rows = []
for number in range(200):
    r = Rotation.random(random_state=number)
    found, edges = level(r.apply(plate.reshape(-1, 3)).reshape(plate.shape), r.apply(looks))
    rows.append((db(found) - db(flat), edges))
off, edges = np.array(rows).T
bad = np.abs(off).max() > 0.1 or edges.min() < edges.max()
wrong += bad
print(f"{'WRONG' if bad else 'right'} a plate drawn from both sides, 200 positions: {', '.join(f'{int((edges == n).sum())} with {n} rims' for n in range(5) if (edges == n).any())}; "
      f"average level {off.min():+.1f} to {off.max():+.1f} dB against the plate lying flat ({rims} rims)")

body = box((0.12, 0.9, 0.1))
fins = [two_sided([[0.06, 0.05, 0.0], [0.40, -0.12, 0.02], [0.40, -0.20, 0.02], [0.06, -0.15, 0.0]]),
        two_sided([[-0.06, 0.05, 0.0], [-0.40, -0.12, 0.02], [-0.40, -0.20, 0.02], [-0.06, -0.15, 0.0]]),
        two_sided([[0.0, -0.25, 0.05], [0.0, -0.40, 0.25], [0.0, -0.45, 0.25], [0.0, -0.45, 0.05]])]
plane = np.concatenate([body, *fins])
azimuths = np.radians(np.arange(0.0, 360.0, 1.0))
around = np.stack([np.cos(azimuths), np.sin(azimuths), np.full(360, 0.05)], 1)
around /= np.linalg.norm(around, axis=1)[:, None]
result = {}
for unit, scale in (("meters", 1.0), ("millimeters", 1e3), ("inches", 1.0 / 0.0254)):
    drawn = (plane * scale).astype(np.float32).astype(float) / scale            # as an STL file keeps it
    shape = MeshShape(drawn)
    field = MeshBody(shape).fields(around, np.array([10.0]))[:, 0]
    result[unit] = (np.abs(field) ** 2 @ [1.0, 1.0, 2.0]).reshape(36, 10).mean(axis=1), len(shape.edges)
for unit, (power, count) in result.items():
    off = db(power) - db(result["meters"][0])
    bad = np.abs(off).max() > 0.2 or count != max(n for _p, n in result.values())
    wrong += bad
    print(f"{'WRONG' if bad else 'right'} a body with three such fins, in {unit:11s}: {count} sharp edges; averages over 10 degrees {off.min():+.1f} to {off.max():+.1f} dB against meters")
print("ALL RIGHT" if not wrong else f"{wrong} WRONG")
sys.exit(bool(wrong))
