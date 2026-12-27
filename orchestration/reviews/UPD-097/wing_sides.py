"""Which way the skins of wings face in the 3-D view of the Assembly tab, and what that does to the picture.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-097/wing_sides.py [PICTURE_FOLDER]

The wings are made as the tab makes them (expand_wing(...).surfaces_cad_m()): on the left and on the right, with an outline drawn clockwise and
counterclockwise, in one section and in two. Their picture is compared with an exact one (z-buffer) of the same wings with their outside out.
A version without wing parts (since UPD-120) has nothing to check here.
"""
import faulthandler
import importlib.util
import os
import sys
import tempfile
from pathlib import Path

faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 100)), exit=True)          # says where it hangs
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028'), str(HERE.parent / 'UPD-093')]
if importlib.util.find_spec('ghost_backend.assembly.wings') is None:
    print('this version has no wing parts: nothing to check'); sys.exit(0)
import numpy as np
from matplotlib.colors import to_rgb, to_rgba
from PySide6.QtWidgets import QApplication
app = QApplication([])
from GRIM_Backend.assembly import skin_view, workspace as drawn
from ghost_backend.assembly.wings import expand_wing
from rocket import outward, rocket

source = (HERE.parent / 'UPD-093' / 'exact_picture.py').read_text()
start = source.index('def exact('); exec(compile('import numpy as np\nfrom mpl_toolkits.mplot3d.proj3d import proj_transform\n' + source[start:source.index('def compare(')], 'exact', 'exec'))
folder = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = Path(tempfile.mkdtemp())


def outline(chord, thick=.06, points=60, other_way=False):
    x = .5 * (1 - np.cos(np.linspace(0, np.pi, points // 2 + 1)))
    y = 5 * thick * (.2969 * np.sqrt(x) - .1260 * x - .3516 * x**2 + .2843 * x**3 - .1036 * x**4)
    loop = np.concatenate([np.stack([chord * (x - .5), chord * y], 1), np.stack([chord * (x - .5), -chord * y], 1)[::-1][1:-1]])
    loop = loop[::-1] if other_way else loop
    return 'title: w\nsegment: loop\nproperties: 2 -20 0 0 0\n' + '\n'.join('%.6f %.6f %.6f %.6f' % (*a, *b) for a, b in zip(loop, np.roll(loop, -1, 0))) + '\n'


for name, options in (('one_way', {}), ('other_way', dict(other_way=True))):
    (D / f'{name}.geo').write_text(outline(.2, **options))


def made(side, name, along, sections):
    stops = np.linspace(.09, .45, sections + 1)
    wing = dict(name='w', geometry_units='meters', sections=[dict(geometry=str(D / f'{name}.geo'), root=(side * a, along - .3 * (a - .09), 0.), tip=(side * b, along - .3 * (b - .09), 0.), normal=(0, 0, 1)) for a, b in zip(stops, stops[1:])])
    return expand_wing(wing, coordinate_units='meters', base_dir=D).surfaces_cad_m()


def volume(mesh):
    m = mesh - mesh.reshape(-1, 3).mean(0); return np.einsum('ij,ij->', m[:, 0], np.cross(m[:, 1], m[:, 2])) / 6


canvas = drawn.AssemblySceneCanvas(); canvas.resize(900, 800); canvas.show(); app.processEvents(); axes = canvas.axes
body = np.concatenate(list(rocket(1.).values()))
print(f'{"wing":44}{"as made":>10}{"in the view":>13}{"closed":>8}{"triangles":>11}{"wrong pixels on the wing, mean and worst":>42}')
for sections in (1, 2):
    for name in ('one_way', 'other_way'):
        for side, where in ((1, 'right'), (-1, 'left')):
            mesh = made(side, name, 0., sections); out = outward(mesh); skin_view._drawings.clear() if hasattr(skin_view, '_drawings') else None
            canvas.model.clear(); canvas.model.add_body_triangles('body', body, color='#94a3b8', solid=True, alpha=1.); canvas.model.add_body_triangles('wing', mesh, color='#a78bfa', layer=1., solid=True, alpha=1.)
            canvas.fit() if hasattr(canvas, 'fit') else None; app.processEvents(); axes.set_axis_off()
            for artist in axes.get_children():
                artist.set_visible(artist is canvas._skin)
            shown, closed = skin_view.solid_skin(mesh)
            everything = np.concatenate([body, out]); colors = np.concatenate([drawn._lit_facecolors(to_rgba('#94a3b8'), body), drawn._lit_facecolors(to_rgba('#a78bfa'), out)]); rng, wrong = np.random.default_rng(5), []
            for number in range(5):
                axes.view_init(elev=float(rng.uniform(15, 80)), azim=float(rng.uniform(-180, 180))); canvas.draw(); real = np.asarray(canvas.buffer_rgba())[..., :3].astype(float) / 255
                back = np.array(to_rgb(axes.figure.get_facecolor())); wanted, front = exact(axes, everything, colors, real.shape[:2], back)
                window = np.lib.stride_tricks.sliding_window_view(np.pad(wanted, ((1, 1), (1, 1), (0, 0)), mode='edge'), (3, 3), axis=(0, 1)); edge = np.ptp(window, axis=(3, 4)).max(axis=2) > .05
                on = (front >= len(body)) & ~edge; wrong.append(100 * (on & (abs(real - wanted).max(axis=2) > .08)).sum() / max(on.sum(), 1))
                if folder is not None and number == 0:
                    import matplotlib.image as image
                    folder.mkdir(parents=True, exist_ok=True); image.imsave(folder / f'{sections}_{name}_{where}.png', np.concatenate([real, wanted], 1).clip(0, 1))
            print(f'{f"{sections} section(s), {name}, on the {where}":44}{"outward" if volume(mesh) > 0 else "inward":>10}{"outward" if volume(shown) > 0 else "inward":>13}{str(bool(closed.all())):>8}{len(shown):11,}{np.mean(wrong):30.1f} %{max(wrong):8.1f} %', flush=True)
sys.stdout.flush(); os._exit(0)
