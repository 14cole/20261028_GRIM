"""The picture of a body with wings in the Assembly tab against an exact picture (z-buffer), and how long it takes.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-097/wings_exact.py [WINGS] [POINTS] [VIEWS] [PICTURE_FOLDER]

Three ways to draw the wings: as the version does it, with their triangles split only down to the length that applies to the whole vehicle, and unsplit.
GRIM's own wings are open at root and tip. With ENDS=1 in the environment they are closed. "On wings" counts only the pixels in which a wing is in front.
"""
import faulthandler
import os
import sys
import time
from pathlib import Path

faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 100)), exit=True)          # says where it hangs
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028'), str(HERE.parent / 'UPD-093')]
import numpy as np
from matplotlib.colors import to_rgb, to_rgba
from PySide6.QtWidgets import QApplication
app = QApplication([])
from GRIM_Backend.assembly import skin_view, workspace as drawn
from rocket import cad_rocket, outward, rocket

source = (HERE.parent / 'UPD-093' / 'exact_picture.py').read_text()
start = source.index('def exact('); exec(compile('import numpy as np\nfrom mpl_toolkits.mplot3d.proj3d import proj_transform\n' + source[start:source.index('def compare(')], 'exact', 'exec'))
ENDS = os.environ.get('ENDS') == '1'          # GRIM's wings are open at the root and at the tip; 1 closes them, to compare
wings, points, views = (int(sys.argv[k]) if len(sys.argv) > k else default for k, default in ((1, 4), (2, 60), (3, 5)))
folder = Path(sys.argv[4]) if len(sys.argv) > 4 else None


def wing(phi, along, chord=.25, thick=.06, span=.35, sweep=.15):
    """A swept wing with a symmetric airfoil, in one piece from root to tip as GRIM draws a wing of two sections."""
    x = .5 * (1 - np.cos(np.linspace(0, np.pi, points // 2 + 1)))
    y = 5 * thick * (.2969 * np.sqrt(x) - .1260 * x - .3516 * x**2 + .2843 * x**3 - .1036 * x**4)
    loop = np.concatenate([np.stack([x, y], 1), np.stack([x, -y], 1)[::-1][1:-1]]) * chord
    out, side = np.array([np.cos(phi), 0, np.sin(phi)]), np.array([-np.sin(phi), 0, np.cos(phi)])
    ring = [.09 * out + s * (span * out - [0, sweep, 0]) + np.array([[0, along, 0]]) + loop[:, :1] * [[0, -1, 0]] * (1 - .4 * s) + loop[:, 1:] * side * (1 - .4 * s) for s in (0., 1.)]
    a, b = ring; a2, b2 = np.roll(a, -1, 0), np.roll(b, -1, 0)
    skin = [np.stack([a, b2, b], 1), np.stack([a, a2, b2], 1)]
    ends = [np.stack([np.tile(r.mean(0), (len(r), 1)), *(pair if k else pair[::-1])], 1) for k, (r, pair) in enumerate(((a, (a, a2)), (b, (b, b2))))]
    return outward(np.concatenate(skin + ends)) if ENDS else outward(np.concatenate(skin))


original = skin_view._without_long_sides
canvas = drawn.AssemblySceneCanvas(); canvas.resize(900, 800); canvas.show(); app.processEvents()
print(f'{wings} wings of {points} points, ' + ('closed at both ends' if ENDS else 'open at both ends, as GRIM makes them')); print(f'{"body":22}{"wings drawn":28}{"triangles":>10}{"wrong pixels, mean and worst":>32}{"on wings":>12}{"holes":>8}{"at rest":>10}{"turning":>10}')
for kind, body in (('even mesh', np.concatenate(list(rocket(1.).values()))), ('CAD mesh', np.concatenate(list(cad_rocket(10).values())))):
    blades = {f'Wing {k}': wing(2 * np.pi * (k % 4) / 4 + .4, -.75 + .8 * (k // 4)) for k in range(wings)}
    extent = np.ptp(np.concatenate([body, *blades.values()]).reshape(-1, 3), axis=0).max()
    for way in ('as in this version', 'split as the body is', 'unsplit'):
        if way != 'as in this version' and not hasattr(skin_view, '_PARTS_ACROSS'):
            continue
        across = {'as in this version': 0., 'split as the body is': extent / 16, 'unsplit': np.inf}[way]
        skin_view._drawings.clear(); canvas.model.clear(); reach = [0.]
        skin_view._without_long_sides = lambda t, l, a, most: original(t, l, max(a, reach[0]), most)
        canvas.model.add_body_triangles('body', body, color='#94a3b8', solid=True, alpha=1.); reach[0] = across
        for name, mesh in blades.items():
            canvas.model.add_body_triangles(name, mesh, color='#22c55e', layer=1., solid=True, alpha=1.)
        canvas.fit() if hasattr(canvas, 'fit') else None; app.processEvents()
        everything = np.concatenate([body, *blades.values()])
        colors = np.concatenate([drawn._lit_facecolors(to_rgba('#94a3b8'), body)] + [drawn._lit_facecolors(to_rgba('#22c55e'), m) for m in blades.values()])
        rng, wrong, holes, rest, turning, blade = np.random.default_rng(5), [], [], [], [], []
        axes = canvas.axes; axes.set_axis_off()
        for artist in axes.get_children():
            artist.set_visible(artist is canvas._skin)
        for number in range(views):
            axes.view_init(elev=float(rng.uniform(-60, 80)), azim=float(rng.uniform(-180, 180)))
            canvas._skin.smooth = False; began = time.perf_counter(); canvas.draw(); turning.append(time.perf_counter() - began)
            canvas._skin.smooth = True; began = time.perf_counter(); canvas.draw(); rest.append(time.perf_counter() - began)
            real = np.asarray(canvas.buffer_rgba())[..., :3].astype(float) / 255; back = np.array(to_rgb(axes.figure.get_facecolor()))
            wanted, front = exact(axes, everything, colors, real.shape[:2], back)
            window = np.lib.stride_tricks.sliding_window_view(np.pad(wanted, ((1, 1), (1, 1), (0, 0)), mode='edge'), (3, 3), axis=(0, 1))
            edge = np.ptp(window, axis=(3, 4)).max(axis=2) > .05; inside = (front >= 0) & ~edge
            off = abs(real - wanted).max(axis=2) > .08; hole = inside & (abs(real - back).max(axis=2) < .02)
            onwing = inside & (front >= len(body)); blade.append(100 * (onwing & off).sum() / max(onwing.sum(), 1))
            wrong.append(100 * (inside & off).sum() / inside.sum()); holes.append(100 * hole.sum() / inside.sum())
            if folder is not None and number < 2:
                import matplotlib.image as image
                folder.mkdir(parents=True, exist_ok=True); marked = real.copy(); marked[inside & off] = (1, 0, 0)
                image.imsave(folder / f'{kind}_{way}_{number}.png'.replace(' ', '_'), np.concatenate([real, wanted, marked], 1).clip(0, 1))
        shown = sum(canvas.model.group(name).display_count for name in canvas.model.group_ids)
        print(f'{kind:22}{way:28}{shown:10,}{np.mean(wrong):18.2f} %{max(wrong):10.2f} %{np.mean(blade):10.2f} %{max(holes):6.2f} %{1e3 * np.median(rest):7.0f} ms{1e3 * np.median(turning):7.0f} ms', flush=True)
sys.stdout.flush(); os._exit(0)
