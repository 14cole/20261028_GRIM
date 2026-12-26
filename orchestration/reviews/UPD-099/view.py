"""The dots of the PO Solver tab in every theme, in a small window, with Show bounces, with entries that can't be read, and while the view is turned.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-099/view.py [PICTURE_FOLDER]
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
from matplotlib.colors import to_rgb
from PySide6.QtWidgets import QLineEdit, QMessageBox
from hand import browse, pause
from rocket import rocket
from window import open_window, settle, work
from tests.test_assembly_mesh import write_stl
from tests.test_po_solver import enter_samples
from GRIM_Backend.po import scene

for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
errors, wrong = [], 0
sys.excepthook = lambda kind, value, trace: (errors.append(''.join(traceback.format_exception(kind, value, trace)[-4:])), print('ERROR', errors[-1], flush=True))
folder = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def say(right, text):
    global wrong
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


def dots():
    """(those behind the body, those in front of it), in pixels, as the last picture has them."""
    return [np.asarray(part.get_offsets()).reshape(-1, 2) for part in canvas._parts if isinstance(part, scene._Looks)]


window = open_window(1280, 720); settle(window, .2)
window.main_tabs.setCurrentWidget(window.po_solver); settle(window, .3)
page = window.po_solver.workspace; canvas = page.canvas
write_stl(work / 'rocket.stl', np.concatenate(list(rocket(1.).values())))
browse(page, work / 'rocket.stl', wait=False); pause(60, lambda: page._survey is not None and page._survey.blocks is not None and 'body' in canvas.model.group_ids); pause(.5)
page.units.setCurrentIndex(page.units.findData('meters')); pause(.2)
azimuth, elevation = page.axes['azimuths_deg'], page.axes['elevations_deg']
enter_samples(azimuth, '0:360:10'); enter_samples(elevation, '0, 15, 30'); pause(.2); canvas.draw()
themes = [a for m in window.menuBar().actions() for s in m.menu().actions() if s.menu() for a in s.menu().actions()]
light = lambda rgb: np.dot(np.where(np.asarray(rgb) <= .03928, np.asarray(rgb) / 12.92, ((np.asarray(rgb) + .055) / 1.055) ** 2.4), [.2126, .7152, .0722])
for theme in themes:
    theme.trigger(); pause(.3); canvas.draw(); picture = np.asarray(canvas.buffer_rgba())[::-1, :, :3] / 255.; behind, front = dots(); ground = picture[3, 3]
    ratios = []
    for some in (behind, front):
        colors = [picture[int(y), int(x)] for x, y in some if 0 <= int(y) < len(picture) and 0 <= int(x) < picture.shape[1]]
        ratios.append(np.median([(max(light(c), light(ground)) + .05) / (min(light(c), light(ground)) + .05) for c in colors]))
    say(ratios[1] >= 3 and ratios[0] >= 1.5 and len(behind) + len(front) == 108, f'{theme.text()}: {len(front)} dots in front with a contrast of {ratios[1]:.1f}, {len(behind)} behind with {ratios[0]:.1f}')
    if folder is not None:
        folder.mkdir(parents=True, exist_ok=True); window.grab().save(str(folder / f"theme_{theme.text().replace(' ', '_')}.png"))
themes[0].trigger(); pause(.2)
# Show bounces puts the ray of one look in their place.
wanted = page.bounce_row.wanted; wanted.click(); pause(1.5); canvas.draw(); say(not sum(map(len, dots())), 'Show bounces: the dots are gone'); wanted.click(); pause(.5); canvas.draw(); say(sum(map(len, dots())) == 108, f'without it they are back, {sum(map(len, dots()))}')
# Entries that can't be read.
box = next(each for each in elevation.findChildren(QLineEdit) if each.isVisible())
for text in ('', 'abc', '10, ', '95', '-90', '0, 15, 30'):
    box.setText(text); box.editingFinished.emit(); pause(.2); canvas.draw(); print(f"   elevation {text!r}: {sum(map(len, dots()))} dots; {page.error.text()[:110] if page.error.isVisible() else 'no word'}; Solve {'can' if page.solve_button.isEnabled() else 'can not'} be pressed")
# Turning, with the picture that a person sees while the mouse is held down.
for azimuths, elevations in (('0', '0'), ('0:360:10', '0'), ('0:360:1', '0'), ('0:360:1', '-90:90:5'), ('0:360:1', '-90:90:1'), ('0:360:0.1', '-90:90:1')):
    enter_samples(azimuth, azimuths); enter_samples(elevation, elevations); pause(.2); canvas.draw(); took = []
    for turn in np.linspace(-60, 60, 12):
        canvas.axes.view_init(20, turn); began = time.perf_counter(); canvas.draw(); took.append(time.perf_counter() - began)
    print(f'   azimuths {azimuths}, elevations {elevations}: {sum(map(len, dots())):,} dots, a picture takes {1e3 * np.median(took):.0f} ms')
say(not errors, f'errors that the window met: {errors[:1]}')
print('ALL RIGHT' if not wrong else f'{wrong} WRONG'); sys.stdout.flush(); os._exit(0)
