"""Does a click in the 3-D view of the Assembly tab pick the part that is seen there? A rocket with wings, against an exact picture (z-buffer).

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-097/clicks.py [WINGS] [VIEWS] [CLICKS]

For random places in the picture: the part that the tab names, the part whose color the picture shows, and the part whose triangle is the nearest.
"""
import faulthandler
import os
import sys
from pathlib import Path
from types import SimpleNamespace

faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 100)), exit=True)          # says where it hangs
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028'), str(HERE.parent / 'UPD-093')]
import numpy as np
from PySide6.QtWidgets import QApplication
app = QApplication([])
from GRIM_Backend.assembly import workspace as drawn
from rocket import cad_rocket, outward, rocket

source = (HERE.parent / 'UPD-093' / 'exact_picture.py').read_text(); start = source.index('def exact(')
exec(compile('import numpy as np\nfrom mpl_toolkits.mplot3d.proj3d import proj_transform\n' + source[start:source.index('def compare(')], 'exact', 'exec'))
here = (HERE / 'wings_exact.py').read_text(); points = 60; ENDS = False; start = here.index('def wing('); exec(compile(here[start:here.index('original = skin_view')], 'wing', 'exec'))
wings, views, clicks = (int(sys.argv[k]) if len(sys.argv) > k else default for k, default in ((1, 4), (2, 6), (3, 250)))
total = {}
for kind, body in (('even mesh', np.concatenate(list(rocket(1.).values()))), ('CAD mesh', np.concatenate(list(cad_rocket(10).values())))):
    blades = {f'Wing {k}': wing(2 * np.pi * (k % 4) / 4 + .4, -.75 + .8 * (k // 4)) for k in range(wings)}
    space = drawn.AssemblyWorkspace(); space.resize(1100, 900); space.show(); app.processEvents()
    space.load_feature_preview(SimpleNamespace(surface_triangles_cad_m=body, body_profile_rho_z_m=None, point_locations_cad_m={}, line_paths_cad_m={}, point_placement_ids={}, wing_surfaces_cad_m=blades, preview_stage='input'))
    canvas, axes = space.scene_canvas, space.scene_canvas.axes; rng = np.random.default_rng(3)
    names = ['body'] + list(blades); owner = np.repeat(np.arange(len(names)), [len(body)] + [len(m) for m in blades.values()]); everything = np.concatenate([body, *blades.values()])
    tint = np.eye(3)[owner % 3] * .5 + .25
    right = other = differs = seen_other = 0
    for number in range(views):
        axes.view_init(elev=float(rng.uniform(-60, 80)), azim=float(rng.uniform(-180, 180))); canvas.draw()
        real = np.asarray(canvas.buffer_rgba())[..., :3].astype(int); _picture, front = exact(axes, everything, tint, real.shape[:2], (0, 0, 0))
        at = np.where(front >= 0, owner[np.maximum(front, 0)], -1)
        window = np.lib.stride_tricks.sliding_window_view(np.pad(at, 2, mode='edge'), (5, 5)); clear = np.ptp(window.reshape(*at.shape, -1), axis=2) == 0
        rows, columns = np.nonzero(clear & (at >= 0)); chosen = rng.choice(len(rows), clicks, replace=False)
        ratio = canvas.device_pixel_ratio
        for r, c in zip(rows[chosen], columns[chosen]):
            hit = space._part_at(float(c) + .5, float(real.shape[0] - 1 - r) + .5)
            named = None if hit is None else ('body' if hit[0] == 'body' else hit[1]); nearest = names[at[r, c]]
            red, green, blue = real[r, c]; wing_seen = green > 1.25 * red                           # the body is gray
            right += named == nearest; other += named != nearest
            seen_other += (named != 'body') != bool(wing_seen); differs += (nearest != 'body') != bool(wing_seen)
    print(f'{kind}, {wings} wings, {views * clicks} clicks: names the nearest part {right}, another {other} | the part differs in kind from what the picture shows: {seen_other} | the picture differs from the exact one: {differs}', flush=True)
print('body color', space.scene_model.group(space.scene_model.group_ids[0]).style.get('color'), '| wing colors', sorted({space.scene_model.group(g).style.get('color') for g in space.scene_model.group_ids if 'wing' in g.lower()}))
sys.stdout.flush(); os._exit(0)
