"""Does the 3-D view of the PO Solver tab show the block that is really in front?

    shape_view.py CHECKOUT [HOW MANY VIEWS [PICTURE]]

Bodies whose blocks all have a material, and so a color, of their own: a box of 12 triangles, the same finely meshed, and an aircraft with nose,
body, wings and fins. Then a box and a round body with a coating on an area that is a mesh of its own. For views by lot every fourth pixel is
compared with the part that lies in front there, found with a depth buffer. A click on a block is tried at the same places. A few pixels along the
borders may differ. About a minute.
"""
import os
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
root = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(root), str(root / 'tools/GHOST')]
import numpy as np
from matplotlib.colors import to_rgb
from PySide6.QtWidgets import QApplication
from GRIM_Backend.assembly.scene_picking import on_screen
from GRIM_Backend.po.entries import COLORS, METAL_COLOR
from GRIM_Backend.po.workspace import PoSolverWorkspace
from tests.test_assembly_features import write_stl
from tests.test_assembly_surface_files import write_exodus

views, picture = int(sys.argv[2]) if len(sys.argv) > 2 else 12, sys.argv[3] if len(sys.argv) > 3 else ''
app = QApplication.instance() or QApplication([])
folder, rng = Path(tempfile.mkdtemp()), np.random.default_rng(3)


def split(t, times):
    for _ in range(times):
        a, b, c = np.moveaxis(t, 1, 0); ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        t = np.concatenate([np.stack(x, 1) for x in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
    return t


def box(size, middle=(0, 0, 0)):
    """Its six sides, two triangles each."""
    p = np.array([(x, y, z) for z in (-.5, .5) for x, y in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))]) * size + middle
    return [np.array([[p[a], p[b], p[c]], [p[a], p[c], p[d]]]) for a, b, c, d in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]


def turned(line, around=48):
    turn = 2 * np.pi * np.arange(around + 1) / around
    ring = np.array([np.stack([r * np.cos(turn), np.full(around + 1, y), r * np.sin(turn)], 1) for r, y in line])
    a, b, c, d = ring[:-1, :-1], ring[1:, :-1], ring[1:, 1:], ring[:-1, 1:]
    t = np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([a, c, d], 2).reshape(-1, 3, 3)])
    return t[np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-12]


sides = box((1., 3., .5))
fine = lambda parts, times: split(np.concatenate(parts), times)
BODIES = {
    'box of 12 triangles': dict(zip(('bottom', 'top', 'tail', 'right', 'nose', 'left'), sides)),
    'box, finely meshed': {name: split(t, 4) for name, t in zip(('bottom', 'top', 'tail', 'right', 'nose', 'left'), sides)},
    'aircraft': {'nose': turned([(0, 2.4), (.12, 2.1), (.22, 1.7), (.28, 1.2)]), 'body': turned([(.28, 1.2)] + [(.28, y) for y in np.linspace(1., -1.8, 15)]), 'base': turned([(.28, -1.8), (0, -1.8)]),
                 'right wing': fine(box((1.6, .8, .06), (1.05, -.2, 0)), 3), 'left wing': fine(box((1.6, .8, .06), (-1.05, -.2, 0)), 3), 'fin': fine(box((.05, .6, .7), (0, -1.4, .6)), 3)},
}
hull = turned([(0, 2.4), (.12, 2.1), (.22, 1.7), (.28, 1.2)] + [(.28, y) for y in np.linspace(1., -1.8, 15)] + [(0, -1.8)])
below = hull[:, :, 2].max(axis=1) < 1e-9
AREAS = {                                                           # bare metal first, then the coated area
    'box with a coating on its bottom': {'metal': split(np.concatenate(sides[1:]), 2), 'coated': split(sides[0], 2)},
    'box with a coating on one side': {'metal': split(np.concatenate(sides[:3] + sides[4:]), 2), 'coated': split(sides[3], 2)},
    'round body with a coating on its lower half': {'metal': hull[~below], 'coated': hull[below]},
}
wrong = 0
for name, blocks in {**BODIES, **AREAS}.items():
    page = PoSolverWorkspace()
    page.resize(1500, 850)
    page.show()
    path = folder / f'{name.replace(" ", "_").replace(",", "")}.exo'
    page.units.setCurrentIndex(page.units.findData('meters'))
    if name in BODIES:
        nodes = np.concatenate(list(blocks.values())).reshape(-1, 3)
        start, cells = 0, []
        for number, t in enumerate(blocks.values(), 1):
            cells.append((number, 'TRI3', start + np.arange(3 * len(t)).reshape(-1, 3))); start += 3 * len(t)
        write_exodus(path, nodes, cells, names=list(blocks))
    else:
        path, area = path.with_suffix('.stl'), path.with_suffix('.area.stl')
        write_stl(path, np.concatenate(list(blocks.values()))); write_stl(area, blocks['coated'])
        (folder / 'coat.csv').write_text('frequency_hz,resistance_ohm,reactance_ohm\n1e9,120,90\n10e9,150,60\n')
        page.materials.use({'': str(folder / 'coat.csv')}); page.set_area(area)
    page.mesh.set_path(str(path)); page.mesh.editing_finished.emit()
    end = time.monotonic() + 30
    while time.monotonic() < end and (page._look.isActive() or page._survey is None or page._survey.blocks is None):
        app.processEvents(); time.sleep(.005)
    canvas = page.canvas
    if name in BODIES:
        page.materials.use({block: str(folder / f'{block}.csv') for block in blocks})
        page._materials_changed()
        colors = page.materials.colors()
    else:
        while time.monotonic() < end and (page._area_survey is None or page._area_survey.share is None):
            app.processEvents(); time.sleep(.005)
        colors = {'metal': METAL_COLOR, 'coated': COLORS[0]}
    base = np.array([np.array(to_rgb(colors[b])) / np.linalg.norm(to_rgb(colors[b])) for b in blocks])
    bad, clicks, tried = [], 0, 0
    for view in range(views):
        elevation, azimuth = (30, -60) if view == 0 else (np.degrees(np.arcsin(rng.uniform(-1, 1))), rng.uniform(-180, 180))
        page.materials.select(None)                            # and with it the outline of the chosen block
        canvas.axes.view_init(elevation, azimuth)
        canvas.draw(); app.processEvents()
        pixels = np.asarray(canvas.buffer_rgba())[::-1, :, :3].astype(float) / 255
        if view == 0 and picture:
            canvas.grab().save(picture.replace('.png', f'_{[*BODIES, *AREAS].index(name)}.png'))
        depth, front = np.full((pixels.shape[0] // 4 + 1, pixels.shape[1] // 4 + 1), np.inf), np.full((pixels.shape[0] // 4 + 1, pixels.shape[1] // 4 + 1), -1)
        for number, t in enumerate(blocks.values()):
            corner = on_screen(canvas.axes, t).reshape(-1, 3, 3)
            for a, b, c in corner:
                x0, x1 = int(np.ceil(min(a[0], b[0], c[0]) / 4)), int(max(a[0], b[0], c[0]) / 4)
                y0, y1 = int(np.ceil(min(a[1], b[1], c[1]) / 4)), int(max(a[1], b[1], c[1]) / 4)
                whole = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
                if x1 < x0 or y1 < y0 or abs(whole) < 1e-9:
                    continue
                x, y = np.meshgrid(4. * np.arange(x0, x1 + 1), 4. * np.arange(y0, y1 + 1))
                v = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / whole
                w = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / whole
                z = a[2] + v * (b[2] - a[2]) + w * (c[2] - a[2])
                here = (v >= 0) & (w >= 0) & (v + w <= 1) & (z < depth[y0:y1 + 1, x0:x1 + 1])
                depth[y0:y1 + 1, x0:x1 + 1][here] = z[here]
                front[y0:y1 + 1, x0:x1 + 1][here] = number
        on = np.argwhere(front >= 0)
        on = on[(4 * on[:, 0] < pixels.shape[0]) & (4 * on[:, 1] < pixels.shape[1])]
        drawn = pixels[4 * on[:, 0], 4 * on[:, 1]]
        seen = np.argmax(drawn / np.maximum(np.linalg.norm(drawn, axis=1), 1e-9)[:, None] @ base.T, axis=1)
        truth = front[on[:, 0], on[:, 1]]
        bad.append(np.mean(seen != truth))
        for y, x in on[rng.integers(len(on), size=3 if name in BODIES else 0)]:
            page.materials.select(None)
            page._choose_block_at(4. * x, 4. * y)
            tried += 1
            clicks += page.materials.is_selected(list(blocks)[front[y, x]])
    good = np.mean(bad) < .04 and max(bad) < .1
    wrong += not good
    print(f"{'right' if good else 'WRONG'} {name}: another {'block' if tried else 'skin'} than the one in front on {100 * np.mean(bad):.1f} % of the body's pixels, {100 * max(bad):.0f} % at worst, "
          f"{100 * bad[0]:.0f} % in the first view" + (f"; a click finds the block in front {clicks} of {tried} times" if tried else ""), flush=True)
    page.close()
print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
