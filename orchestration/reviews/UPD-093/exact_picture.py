"""The 3-D view of the PO Solver tab against an exact picture (z-buffer) of the same mesh: a finned rocket.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-093/exact_picture.py [FINENESS[,FINENESS...] [VIEWS [PICTURE_FOLDER]]]

Fineness 1 and 3 are even meshes, cad10 and cad30 are as a CAD program exports it.

For each view: how many pixels of the body have another color than the nearest triangle there, at rest and while the view turns. Pixels beside an edge
between two colors are left out, as the view smooths them. "one block hidden" and "open" (a tube without its nozzle) let one look inside. Then the times.
"""
import faulthandler
import os
import sys
import time
from pathlib import Path

faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 300)), exit=True)          # says where it hangs
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE), str(HERE.parent / 'UPD-073'), str(HERE.parent / 'UPD-063'), str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from matplotlib.backend_bases import MouseEvent
from matplotlib.colors import to_rgb, to_rgba_array
from mpl_toolkits.mplot3d.proj3d import proj_transform
from PySide6.QtWidgets import QMessageBox
from hand import browse, coat, pause
from rocket import cad_rocket, rocket
from window import app, open_window, settle, work
from GRIM_Backend.assembly.workspace import _lit_facecolors
from GRIM_Backend.po.workspace import UNIT_SCALE_M
from tests.test_assembly_surface_files import write_exodus

fine = [k if k.startswith('cad') else float(k) for k in (sys.argv[1] if len(sys.argv) > 1 else '1,3,cad10,cad30').split(',')]
views = int(sys.argv[2]) if len(sys.argv) > 2 else 6
folder = Path(sys.argv[3]) if len(sys.argv) > 3 else None
for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))


def exact(axes, mesh, colors, shape, back):
    """The color of the nearest triangle at the middle of each pixel, and which triangle it is (-1: none)."""
    x, y, z = proj_transform(*mesh.reshape(-1, 3).T, axes.M)
    p = axes.transData.transform(np.column_stack([np.asarray(x), np.asarray(y)])).reshape(-1, 3, 2) - .5
    z = np.asarray(z).reshape(-1, 3)
    low = np.maximum(np.ceil(p.min(axis=1)).astype(int), 0)
    high = np.minimum(np.floor(p.max(axis=1)).astype(int), [shape[1] - 1, shape[0] - 1])
    span = high - low + 1
    (a, b, c) = np.moveaxis(p, 1, 0)
    size = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    some = np.flatnonzero((span > 0).all(axis=1) & (abs(size) > 1e-9))
    where, depth, who = [], [], []
    group = np.ceil(np.log2(np.maximum(span[some], 1))).astype(int)
    for key in {tuple(k) for k in group.tolist()}:
        mine = some[(group == key).all(axis=1)]
        gx, gy = np.meshgrid(np.arange(2 ** key[0]), np.arange(2 ** key[1]))
        for part in np.array_split(mine, max(1, len(mine) * gx.size // 2_000_000)):
            px, py = low[part, 0][:, None] + gx.ravel(), low[part, 1][:, None] + gy.ravel()
            w = []
            for one, two in ((b, c), (c, a), (a, b)):
                w.append(((two[part, 0] - one[part, 0])[:, None] * (py - one[part, 1][:, None]) - (two[part, 1] - one[part, 1])[:, None] * (px - one[part, 0][:, None])) / size[part][:, None])
            inside = (w[0] >= 0) & (w[1] >= 0) & (w[2] >= 0) & (px < shape[1]) & (py < shape[0])
            t, k = np.nonzero(inside)
            where.append(py[t, k] * shape[1] + px[t, k]); who.append(part[t])
            depth.append(sum(w[i][t, k] * z[part[t], i] for i in range(3)))
    where, depth, who = map(np.concatenate, (where, depth, who))
    order = np.lexsort((depth, where)); where, who = where[order], who[order]
    first = np.r_[True, where[1:] != where[:-1]]
    picture, front = np.tile(np.asarray(back, float), (shape[0] * shape[1], 1)), np.full(shape[0] * shape[1], -1)
    picture[where[first]], front[where[first]] = colors[who[first]][:, :3], who[first]
    return picture.reshape(*shape, 3)[::-1], front.reshape(shape)[::-1]


def compare(canvas, mesh, colors, name):
    """Draws the body alone, and returns the share of its pixels with a wrong color, the worst difference, and holes (background in the body)."""
    axes, body = canvas.axes, getattr(canvas, '_skin', None) or canvas._artists['body']          # since UPD-097 one object draws all surfaces
    seen = {child: child.get_visible() for child in axes.get_children()}
    on = axes.axison
    for child in seen:
        child.set_visible(child is body)
    axes.set_axis_off()
    canvas.draw()
    real = np.asarray(canvas.buffer_rgba())[..., :3].astype(float) / 255
    for child, state in seen.items():
        child.set_visible(state)
    axes._axis3don = on
    back = np.array(to_rgb(axes.figure.get_facecolor()))
    wanted, front = exact(axes, mesh, colors, real.shape[:2], back)
    window = np.lib.stride_tricks.sliding_window_view(np.pad(wanted, ((1, 1), (1, 1), (0, 0)), mode='edge'), (3, 3), axis=(0, 1))
    edge = (np.ptp(window, axis=(3, 4)).max(axis=2) > .05)
    off = abs(real - wanted).max(axis=2)
    body_pixels = (front >= 0) & ~edge
    wrong = body_pixels & (off > .08)
    hole = body_pixels & (abs(real - back).max(axis=2) < .02) & (abs(wanted - back).max(axis=2) > .08)
    outside = (front < 0) & ~edge & (off > .08)
    if folder is not None:
        import matplotlib.image as image
        folder.mkdir(parents=True, exist_ok=True)
        marked = real.copy(); marked[wrong | outside] = (1, 0, 0)
        image.imsave(folder / f'{name}.png'.replace(' ', '_').replace(',', ''), np.concatenate([real, wanted, marked], axis=1).clip(0, 1))
    return 100 * wrong.sum() / body_pixels.sum(), 100 * hole.sum() / body_pixels.sum(), int(outside.sum()), int(body_pixels.sum())


window = open_window(1550, 900); settle(window, .2)
window.main_tabs.setCurrentWidget(window.po_solver); settle(window, .3)
page = window.po_solver.workspace; canvas = page.canvas
rng = np.random.default_rng(5)
(work / 'ram one.csv').write_text('frequency_hz,resistance_ohm,reactance_ohm\n1e9,100,140\n9e9,140,160\n')
(work / 'ram two.csv').write_text('frequency_hz,resistance_ohm,reactance_ohm\n1e9,200,140\n9e9,240,160\n')


def mouse(kind, moved):
    x, y = 0.5 * canvas.figure.bbox.size
    held = {'buttons': [1]} if kind.startswith('motion') else {}
    canvas.callbacks.process(kind, MouseEvent(kind, canvas, x + moved, y, 1, **held))


def look(blocks, name, hide=()):
    """Loads the body into the tab and compares its pictures."""
    file = work / f'{name}.exo'.replace(' ', '_').replace(',', '')
    mesh = np.concatenate(list(blocks.values())); kind = np.repeat(np.arange(len(blocks)), [len(m) for m in blocks.values()])
    nodes, corner = np.unique(np.round(mesh.reshape(-1, 3), 9), axis=0, return_inverse=True); corner = corner.reshape(-1, 3)
    write_exodus(file, nodes, [(k + 1, 'TRI3', corner[kind == k]) for k in range(len(blocks))], list(blocks))
    began = time.monotonic(); browse(page, file, wait=False); ended, still = pause(40, lambda: page._survey is not None and page._survey.blocks is not None and 'body' in canvas.model.group_ids)
    if not ended:
        print('NOT SHOWN:', name, page.mesh.path(), page._survey and page._survey.problem, page._survey and page._survey.blocks, list(canvas.model.group_ids), flush=True)
        return
    took = time.monotonic() - began
    lines = list(page.materials.lines())
    for part, ram in (('fins', 'ram one.csv'), ('nose', 'ram two.csv')):
        if part in lines:
            coat(page, work / ram, lines.index(part))
    for part in hide:
        page.materials._eyes[part].click()
    pause(.2)
    shown = page.materials.colors()
    keep = np.isin(kind, [k for k, part in enumerate(blocks) if part not in hide])
    colors = _lit_facecolors(to_rgba_array([shown[part] for part in blocks])[kind], mesh)
    drawn = canvas.model.group('body').display_count
    mesh = mesh * UNIT_SCALE_M[page.units.currentData()]
    rest, turning = [], []
    for number in range(views):
        elev, azim = float(rng.uniform(-60, 80)), float(rng.uniform(-180, 180))
        canvas.axes.view_init(elev, azim)
        rest.append(compare(canvas, mesh[keep], colors[keep], f'{name} rest {number}'))
        mouse('button_press_event', 0); mouse('motion_notify_event', 12); mouse('motion_notify_event', 16)
        turning.append(compare(canvas, mesh[keep], colors[keep], f'{name} turning {number}'))
        mouse('button_release_event', 16); pause(.02)
    times = {}
    for state in ('at rest', 'turning'):
        if state == 'turning':
            mouse('button_press_event', 0); mouse('motion_notify_event', 12)
        some = []
        for k in range(5):
            canvas.axes.view_init(20, 10 * k); began = time.monotonic(); canvas.draw(); some.append(time.monotonic() - began)
        times[state] = 1e3 * float(np.median(some))
    mouse('button_release_event', 12)
    tell = lambda all_of: f'wrong {np.mean([r[0] for r in all_of]):6.3f} % (worst view {max(r[0] for r in all_of):6.3f} %), holes {max(r[1] for r in all_of):6.3f} %, beside the body {max(r[2] for r in all_of):4} px'
    print(f'{name:28} {len(mesh):7} triangles, {drawn:6} drawn | at rest: {tell(rest)} | turning: {tell(turning)} | read in {took:4.1f} s, window stood still {1e3 * still:4.0f} ms | a picture takes {times["at rest"]:4.0f} ms at rest, {times["turning"]:4.0f} ms turning', flush=True)


for f in fine:
    if isinstance(f, str):                                       # cad10, cad30: as a CAD program exports it
        body = cad_rocket(int(f[3:]))
        look(body, f'rocket {f}')
        look(body, f'rocket {f}, nose hidden', hide=('nose',))
        continue
    body = rocket(f)
    look(body, f'rocket {f:g}')
    look(body, f'rocket {f:g}, nose hidden', hide=('nose',))
    skin = dict(body); y = body['tube'].mean(axis=1)
    skin['tube'] = body['tube'][(y[:, 1] > -1.3999) & (np.hypot(y[:, 0], y[:, 2]) > .05)]        # open at both ends: a sheet
    look({'tube': skin['tube'], 'fins': skin['fins']}, f'open tube {f:g}')
import os
sys.stdout.flush(); os._exit(0)
