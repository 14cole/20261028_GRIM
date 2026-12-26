"""How many triangles does the PO Solver tab give to its 3-D view, which draws at most 30,000? With more, colors and "closed" no longer fit to the triangles.

    PYTHONPATH=CHECKOUT:CHECKOUT/tools/GHOST QT_QPA_PLATFORM=offscreen python how_many.py
"""
import inspect
import sys
import time
from pathlib import Path

sys.path.insert(1, str(Path(__file__).resolve().parent))
import numpy as np
from GRIM_Backend.assembly.workspace import MAX_DISPLAY_TRIANGLES
from GRIM_Backend.po import workspace as po
from rocket import fin, outward, rocket, turned_body

rng = np.random.default_rng(3)
BOX = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]])
CORNERS = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], float) - .5


def boxes(count, size, extent):
    at = rng.uniform(-.5, .5, (count, 3)) * extent
    turn = np.linalg.qr(rng.normal(size=(count, 3, 3)))[0]
    turn[:, 0] *= np.sign(np.linalg.det(turn))[:, None]
    return (at[:, None] + np.einsum('kc,ncd->nkd', CORNERS * size, turn))[:, BOX].reshape(-1, 3, 3)


def halved(mesh, times):
    for _ in range(times):
        a, b, c = np.moveaxis(mesh, 1, 0); ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        mesh = np.concatenate([np.stack(x, 1) for x in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
    return mesh


def on_the_tube(part, rows, around, radius=.1):
    """Copies of a small part all over the rocket's tube, its local z axis out."""
    copies = []
    for y in np.linspace(-1., .8, rows):
        for phi in np.linspace(0, 2 * np.pi, around, endpoint=False):
            x, z = np.array([-np.sin(phi), 0, np.cos(phi)]), np.array([np.cos(phi), 0, np.sin(phi)])
            copies.append(part @ np.stack([x, np.cross(z, x), z]) + radius * z + [0, y, 0])
    return np.concatenate(copies)


patch = halved((CORNERS * [.02, .02, .001])[BOX], 2)
body = rocket(2); whole = np.concatenate(list(body.values()))
studs = boxes(1500, (.004, .004, .004), (.2, 2.2, .2))
lattice = np.concatenate([boxes(1, (4., .01, .01), (0, 0, 0)) @ np.eye(3)[:, rng.permutation(3)] + rng.uniform(-2, 2, 3) for _ in range(3000)])
cases = {
    'rocket, 40,320 triangles': whole,
    'rocket, 357,952 triangles': np.concatenate(list(rocket(6).values())),
    'rocket with 1,500 small studs': np.concatenate([whole, studs]),
    'rocket with 30 x 20 thin patches': np.concatenate([whole, on_the_tube(patch, 30, 20)]),
    'rocket with 60 x 20 thin patches': np.concatenate([whole, on_the_tube(patch, 60, 20)]),
    'rocket with 40 x 24 cooling fins': np.concatenate([whole, on_the_tube(halved((CORNERS * [.001, .03, .02])[BOX], 2), 40, 24)]),
    '3,000 small boxes in a volume': boxes(3000, (.05, .05, .05), (4, 4, 4)),
    '10,000 small boxes in a volume': boxes(10000, (.05, .05, .05), (4, 4, 4)),
    '3,000 rods': lattice,
    '3,000 rods, finer mesh': halved(lattice, 1),
    '400 thin fins': np.concatenate([fin(0, .3, .2, .2, .1, .004, .1, 6, 8) + rng.uniform(-3, 3, 3) for _ in range(400)]),
    'sheet with 40,000 triangles, crumpled': None,
    'long wire of 100,000 triangles': turned_body([(0., 0.)] + [(.002, y) for y in np.linspace(0, 5, 3126)] + [(0., 5.)], 16),
}
n = 141
gx, gy = np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(0, 1, n + 1), indexing='ij')
p = np.stack([gx, gy, .03 * rng.random(gx.shape)], -1)
cases['sheet with 40,000 triangles, crumpled'] = np.concatenate([np.stack([p[:-1, :-1], p[1:, :-1], p[1:, 1:]], 2).reshape(-1, 3, 3), np.stack([p[:-1, :-1], p[1:, 1:], p[:-1, 1:]], 2).reshape(-1, 3, 3)])
if __name__ == '__main__':
    bad = 0
    for name, mesh in cases.items():
        began = time.perf_counter()
        if 'parts' in inspect.signature(po.for_the_view).parameters:
            shown = sum(len(triangles) for triangles, _closed in po.for_the_view(mesh, np.zeros(len(mesh), int), 1))
        else:                                           # before UPD-093
            shown = len(po.for_the_view(mesh, np.zeros(len(mesh), int))[0])
        bad += shown > MAX_DISPLAY_TRIANGLES
        print(f'{name:40} {len(mesh):7} -> {shown:6} {"MORE THAN " + str(MAX_DISPLAY_TRIANGLES) if shown > MAX_DISPLAY_TRIANGLES else ""} ({time.perf_counter() - began:.1f} s)', flush=True)
    print('ALL FIT' if not bad else f'{bad} DO NOT FIT')
