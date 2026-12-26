"""The dots of the PO Solver tab: does every look that is entered have one, at the place from which the solver looks?

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-099/looks.py [PICTURE_FOLDER]

A finned rocket, and azimuths and elevations as lists and as ranges, even and uneven. For each look the nearest dot that is drawn on the same side of
the body is measured on the screen. A look whose nearest dot is farther away than a few widths of a dot has none. With 60 looks or fewer the dots
must also be wide enough to be seen on the ring, 5 pixels.
"""
import faulthandler
import os
import sys
import time
import traceback
from pathlib import Path

faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 90)), exit=True)          # says where it hangs
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-093'), str(HERE.parent / 'UPD-073'), str(HERE.parent / 'UPD-063'), str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from PySide6.QtWidgets import QMessageBox
from hand import browse, pause
from rocket import rocket
from window import open_window, settle, work
from tests.test_assembly_mesh import write_stl
from tests.test_po_solver import enter_samples
from GRIM_Backend.assembly.scene_picking import on_screen
from GRIM_Backend.po import scene

for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
errors, wrong = [], 0
sys.excepthook = lambda kind, value, trace: errors.append(''.join(traceback.format_exception(kind, value, trace)[-4:]))
folder = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def say(right, text):
    global wrong
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


window = open_window(1400, 860); settle(window, .2)
window.main_tabs.setCurrentWidget(window.po_solver); settle(window, .3)
page = window.po_solver.workspace; canvas = page.canvas
write_stl(work / 'rocket.stl', np.concatenate(list(rocket(1.).values())))
browse(page, work / 'rocket.stl', wait=False); pause(60, lambda: page._survey is not None and page._survey.blocks is not None and 'body' in canvas.model.group_ids); pause(.5)
page.units.setCurrentIndex(page.units.findData('meters')); pause(.2)


def towards(azimuth, elevation):
    """Where the radar is, seen from the body: azimuth from +x to +y, elevation up. My own formula, not GRIM's."""
    a, e = np.radians(azimuth), np.radians(elevation)
    return np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], -1)


cases = [('0:360:30', '0'), ('0:360:10', '0, 15, 30'), ('-180:180:15', '-30, 0, 30'), ('0:360:1', '0'), ('0:360:0.1', '-90:90:1'), ('45', '20'), ('0:90:5', '90'), ('0:360:15', '-90, 0, 90'),
         ('0, 0.5, 90, 180, 270', '0'), ('0, 0.2, 0.4, 0.6, 0.8, 1, 45, 90, 135, 180', '0'), ('-1, -0.5, 0, 0.5, 1, 90', '0, 10'), ('0:360:30', '0, 0.5, 1, 45'), ('350, 10, 30, 0', '5')]
for number, (azimuths, elevations) in enumerate(cases):
    enter_samples(page.axes['azimuths_deg'], azimuths); enter_samples(page.axes['elevations_deg'], elevations); pause(.15); began = time.perf_counter(); canvas.draw(); took = time.perf_counter() - began
    a, e = [np.unique(np.asarray(page._entered(key), float)) for key in ('azimuths_deg', 'elevations_deg')]
    drawn = [np.asarray(part.get_offsets()).reshape(-1, 2) for part in canvas._parts if isinstance(part, scene._Looks)]; size = next(part.get_sizes()[0] for part in canvas._parts if isinstance(part, scene._Looks))
    width = np.sqrt(4 * size / np.pi) * canvas.figure.dpi / 72                        # of one dot, in pixels
    center, radius, far = canvas._ring; places = on_screen(canvas.axes, center + far * towards(*np.meshgrid(a, e)).reshape(-1, 3)); middle = on_screen(canvas.axes, center)[0, 2]
    front = places[:, 2] < middle; gap = np.full(len(places), np.inf)
    for side, dots in ((~front, drawn[0]), (front, drawn[1])):
        if side.any() and len(dots):
            spots = places[side, :2]; some = np.linspace(0, len(spots) - 1, min(len(spots), 4000)).astype(int); far_off = np.zeros(len(spots))
            far_off[some] = [np.linalg.norm(dots - spot, axis=1).min() for spot in spots[some]]; gap[side] = far_off
    # A dot belongs to a look: every dot must stand on one.
    dots = np.concatenate(drawn); loose = max((np.linalg.norm(places[:, :2] - dot, axis=1).min() for dot in dots[np.linspace(0, len(dots) - 1, min(len(dots), 500)).astype(int)]), default=0.)
    lonely, small = gap > max(4 * width, 12), len(places) <= 60 and width < 5
    said = f'azimuths {azimuths}, elevations {elevations}: {len(places):,} looks, {len(dots):,} dots of {width:.1f} px, drawn in {1e3 * took:.0f} ms; farthest dot from its look {loose:.2g} px'
    said += '; THE DOTS CAN HARDLY BE SEEN' if small else ''
    say(not lonely.any() and not small and loose < .01, said + ('' if not lonely.any() else f'; NO DOT for {lonely.sum()} looks, such as azimuth, elevation {[tuple(np.round(np.stack(np.meshgrid(a, e), -1).reshape(-1, 2)[k], 3).tolist()) for k in np.flatnonzero(lonely)[:4]]}, nearest dot {gap[lonely].min():.0f} px away'))
    if folder is not None and number in (1, 7, 8, 9):
        folder.mkdir(parents=True, exist_ok=True); window.grab().save(str(folder / f'dots_{number}.png'))
say(not errors, f'errors that the window met: {errors[:1]}')
print('ALL RIGHT' if not wrong else f'{wrong} WRONG'); sys.stdout.flush(); os._exit(0)
