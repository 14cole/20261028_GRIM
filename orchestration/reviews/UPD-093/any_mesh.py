"""What the 3-D view of the PO Solver tab is given for random, odd and damaged meshes: any_mesh.py [CASES] [SEED], with PYTHONPATH=CHECKOUT:CHECKOUT/tools/GHOST.

Bodies of one to 3,000 pieces: ellipsoids, plates, fins, tubes, wedges and needles, closed, open, turned over, doubled, sharing faces, with triangles without an
area and with loose ones, in units from 1e-6 to 1e6, with up to six blocks. For each: does it stop with an error, does it get more than the view takes,
does it hold numbers only, and how much of the outline is lost (holes) or added, seen from three sides at 400 points across.
"""
import faulthandler
import os
import sys
import time
import traceback

faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 400)), exit=True)
os.environ.update(QT_QPA_PLATFORM='offscreen', MPLBACKEND='Agg')
import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.collections import PolyCollection
from matplotlib.figure import Figure
from PySide6.QtWidgets import QApplication
from scipy.ndimage import binary_dilation

app = QApplication([])
from GRIM_Backend.assembly.workspace import MAX_DISPLAY_TRIANGLES
from GRIM_Backend.po.scene import LookScene
from GRIM_Backend.po.workspace import for_the_view

cases, seed = int(sys.argv[1]) if len(sys.argv) > 1 else 60, int(sys.argv[2]) if len(sys.argv) > 2 else 1
rng = np.random.default_rng(seed)
ACROSS = 400


def grid(point, u, v, closed_u=False):
    """Triangles of a surface that is given over a grid of u and v."""
    p = point(*np.meshgrid(u, v, indexing='ij'))
    if closed_u:
        p[-1] = p[0]
    a, b, c, d = p[:-1, :-1], p[1:, :-1], p[1:, 1:], p[:-1, 1:]
    return np.concatenate([np.stack([a, b, c], -2).reshape(-1, 3, 3), np.stack([a, c, d], -2).reshape(-1, 3, 3)])


def piece(kind, n):
    """A closed piece of about n triangles, outside out, with its largest size about 1."""
    if kind == 'ellipsoid':
        across = max(3, int(np.sqrt(n / 2)))
        half = 10 ** rng.uniform(-2, 0, 3)
        f = lambda u, v: np.stack([np.cos(u) * np.sin(v), np.sin(u) * np.sin(v), -np.cos(v)], -1) * half
        t = grid(f, np.linspace(0, 2 * np.pi, across + 1), np.linspace(0, np.pi, across + 1), True)
        return t[np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 0]
    if kind == 'tube':
        across, thick = max(3, int(np.sqrt(n / 4))), 10 ** rng.uniform(-3, -.7)
        ring = np.array([[1, 0], [1, 1], [1 - thick, 1], [1 - thick, 0], [1, 0]]) * [.3, 2]
        f = lambda u, k: np.stack([np.cos(u) * ring[k.astype(int), 0], np.sin(u) * ring[k.astype(int), 0], ring[k.astype(int), 1]], -1)
        return grid(f, np.linspace(0, 2 * np.pi, across + 1), np.arange(5.), True)
    if kind == 'needle':
        size = np.array([10 ** rng.uniform(-5, -2), 10 ** rng.uniform(-5, -2), 1.])
    elif kind == 'fin':
        size = np.array([1., rng.uniform(.2, 1), 10 ** rng.uniform(-4, -1.5)])
    else:
        size = rng.uniform(.1, 1, 3)
    # a box whose faces are cut into squares, sheared when it is a wedge
    cut = np.maximum(1, np.sqrt(max(n, 12) / 12) * np.ones(3)).astype(int)
    faces = []
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        for side in (0, 1):
            def f(a, b):
                p = np.zeros(a.shape + (3,)); p[..., u], p[..., v], p[..., axis] = a, b, side
                return p
            t = grid(f, np.linspace(0, 1, cut[u] + 1), np.linspace(0, 1, cut[v] + 1))
            faces.append(t if side else t[:, ::-1])
    t = np.concatenate(faces)
    if kind == 'wedge':
        t[..., 0] *= 1 - .999 * t[..., 2]
    return t * size


def turned(t):
    q, _ = np.linalg.qr(rng.normal(size=(3, 3)))
    return t @ (q * np.sign(np.linalg.det(q))).T


def body():
    many = int(rng.choice([1, 2, 5, 30, 300, 3000], p=[.25, .2, .2, .15, .12, .08]))
    total = 10 ** rng.uniform(1.2, 5.2)
    kinds = rng.choice(['ellipsoid', 'tube', 'needle', 'fin', 'box', 'wedge'], size=rng.integers(1, 4))
    parts, what = [], [f'{many} of {"/".join(sorted(set(kinds)))}']
    models = [piece(kind, total / many) for kind in kinds]
    for number in range(many):
        t = turned(models[number % len(models)]) * 10 ** rng.uniform(-1, 0) + rng.uniform(-1, 1, 3) * many ** (1 / 3)
        parts.append(t)
    blocks = rng.integers(1, 7)
    t, part = np.concatenate(parts), np.concatenate([np.full(len(p), i % blocks) for i, p in enumerate(parts)])
    if rng.random() < .3:
        part = rng.integers(0, blocks, len(t)); what.append('blocks at random')
    for name, chance in (('open', .25), ('turned over', .3), ('doubled', .1), ('corners slightly off', .2), ('without an area', .2), ('loose', .1), ('shared faces', .1), ('stretched', .15)):
        if rng.random() >= chance:
            continue
        what.append(name)
        if name == 'open':
            keep = rng.random(len(t)) > 10 ** rng.uniform(-4, -.3); keep[0] = True; t, part = t[keep], part[keep]
        elif name == 'turned over':
            some = rng.random(len(t)) < rng.choice([.01, .5, 1.]); t[some] = t[some][:, ::-1]
        elif name == 'doubled':
            t, part = np.concatenate([t, t[:, ::rng.choice([-1, 1])]]), np.concatenate([part, part])
        elif name == 'corners slightly off':
            t = t + rng.normal(size=t.shape) * np.ptp(t.reshape(-1, 3), axis=0).max() * 10 ** rng.uniform(-12, -5)
        elif name == 'without an area':
            k = rng.integers(0, len(t), 5); extra = t[k].copy(); extra[:, 2] = extra[:, 1] if rng.random() < .5 else (extra[:, 0] + extra[:, 1]) / 2
            t, part = np.concatenate([t, extra]), np.concatenate([part, part[k]])
        elif name == 'loose':
            extra = rng.uniform(-1, 1, (rng.integers(1, 200), 3, 3)); t, part = np.concatenate([t, extra]), np.concatenate([part, np.zeros(len(extra), int)])
        elif name == 'shared faces':
            low, high = t.reshape(-1, 3).min(axis=0), t.reshape(-1, 3).max(axis=0)
            t, part = np.concatenate([t, t + [high[0] - low[0], 0, 0]]), np.concatenate([part, part])
        else:
            t = t * [1, 1, 10 ** rng.uniform(-4, 4)]
    order = rng.permutation(len(t)) if rng.random() < .5 else np.arange(len(t))
    return t[order] * 10. ** rng.integers(-6, 7) + (rng.normal(size=3) * np.ptp(t) if rng.random() < .3 else 0), part[order], int(blocks), ', '.join(what)


def outline(triangles, u, v, low, size):
    figure = Figure(figsize=(ACROSS / 100, ACROSS / 100), dpi=100); canvas = FigureCanvasAgg(figure)
    axes = figure.add_axes((0, 0, 1, 1)); axes.axis('off'); axes.set_xlim(0, 1); axes.set_ylim(0, 1)
    points = (triangles[..., [u, v]] - low[[u, v]]) / size * .9 + .05
    axes.add_collection(PolyCollection(points, facecolors='black', edgecolors='black', linewidths=.4, antialiaseds=False))
    canvas.draw()
    return np.asarray(canvas.buffer_rgba())[..., 0] < 128


def near(mask):
    return binary_dilation(mask, iterations=3)


bad, worst, slow, began = 0, [], 0., time.monotonic()
canvas = LookScene(); canvas.resize(500, 400)
for number in range(cases):
    triangles, part, blocks, what = body()
    keep = triangles.copy()
    started = time.monotonic()
    try:
        shown = for_the_view(triangles, part, blocks)
        took = time.monotonic() - started
        slow = max(slow, took / max(len(triangles), 20000))
        t = np.concatenate([a for a, _ in shown]); closed = np.concatenate([b for _, b in shown])
        said = []
        if not np.array_equal(keep, triangles):
            said.append('it changed the mesh itself')
        if len(shown) != blocks or len(t) != len(closed) or closed.dtype != bool:
            said.append(f'{len(shown)} of {blocks} blocks, {len(t)} triangles, {len(closed)} marks')
        if len(t) > MAX_DISPLAY_TRIANGLES:
            said.append(f'{len(t)} triangles, more than the view takes')
        if not np.isfinite(t).all():
            said.append('not only numbers')
        lost = added = 0.
        if len(t):
            low = keep.reshape(-1, 3).min(axis=0); size = np.ptp(keep.reshape(-1, 3), axis=0).max()
            for u, v in ((0, 1), (1, 2), (2, 0)):
                a, b = outline(keep, u, v, low, size), outline(t, u, v, low, size)
                lost, added = max(lost, (a & ~near(b)).sum() / a.sum()), max(added, (b & ~near(a)).sum() / a.sum())
        elif np.linalg.norm(np.cross(keep[:, 1] - keep[:, 0], keep[:, 2] - keep[:, 0]), axis=1).max() > 0:
            said.append('nothing is left')
        worst.append((lost, added, number, len(keep), len(t), what))
        if len(t) and np.ptp(t.reshape(-1, 3), axis=0).max() > 0:
            canvas.begin_scene_updates()
            canvas.clear()
            canvas.add_body_triangles('body', t, alpha=float(rng.choice([1., .3])), max_triangles=None, closed=closed & bool(rng.random() < .7), color=rng.uniform(0, 1, (len(t), 4)))
            canvas.encircle(); canvas.fit_visible(); canvas.end_scene_updates()
            canvas.axes.view_init(elev=rng.uniform(-90, 90), azim=rng.uniform(-180, 180)); canvas.draw()
    except Exception as error:                                                                    # noqa: BLE001
        said = [f'{type(error).__name__}: {error}', traceback.format_exc().strip().splitlines()[-3].strip()[-120:]]
    if said:
        bad += 1
        print(f'WRONG {number}: {len(keep)} triangles, {what}: {"; ".join(said)}', flush=True)
print(f'{cases} bodies with {min(w[3] for w in worst)} to {max(w[3] for w in worst)} triangles in {time.monotonic() - began:.0f} s; most in the view: {max(w[4] for w in worst)}; slowest {slow * 1e6:.1f} s for a million')
for name, k in (('lost', 0), ('added', 1)):
    order = sorted(worst, key=lambda w: -w[k])
    print(f'outline {name}: more than 1 % in {sum(w[k] > .01 for w in worst)} bodies; the largest:', *[f'{w[k]:.2%} (number {w[2]}, {w[3]} -> {w[4]}, {w[5]})' for w in order[:4]], sep='\n   ')
print('ALL RIGHT' if not bad else f'{bad} WRONG')
sys.stdout.flush(); os._exit(bool(bad))
