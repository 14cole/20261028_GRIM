"""The rays and the number of bounces in the PO Solver tab, used as a person would.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-068/rays_window.py [FOLDER FOR PICTURES]

A duct, a small aircraft, a mesh of 131,072 triangles and a mesh that cannot be read. Looked at: that the rays shown are those of the look that was
entered last, also when it changes quickly; that a mesh that is exported again, turned over or read in other units has its own rays; that the shape
keeps its view; how long the window stands still; that the rays do not stay behind when they are switched off, or when another tab is used; what the
row says beside this script's own count; a run with the rays shown; the number chosen, saved, and read back; and closing GRIM while a large mesh is
followed. About a minute.
"""
import os
import re
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / part) for part in ('UPD-024_to_028', 'UPD-045', 'UPD-042_043', 'UPD-063')]
if len(sys.argv) > 1 and Path(sys.argv[1], 'GRIM_Backend').is_dir():
    del sys.argv[1]
pictures = Path(sys.argv[1]) if len(sys.argv) > 1 else None
sys.argv[1:] = [os.environ['TREE'] if 'TREE' in os.environ else sys.path[-1]]       # the scripts imported below want to know the checkout
import numpy as np
from PySide6.QtWidgets import QMessageBox
from by_hand import about, enter, looks, use
from window import app, open_window, settle, work
from corner_bodies import BODIES, blocks
from full_wave_box import WAVE, nose_azimuth
from tests.test_assembly_features import write_stl

wrong, NOSE = [], nose_azimuth()
QMessageBox.warning = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Discard)


def say(right, text):
    wrong.extend([] if right else [text])
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


def pause(seconds, until=None):
    """Returns whether it came true, and for how long the window stood still at most, in ms."""
    end, still = time.monotonic() + seconds, 0.
    while time.monotonic() < end and not (until and until()):
        begun = time.monotonic(); app.processEvents(); still = max(still, time.monotonic() - begun); time.sleep(.003)
    return (until() if until else True), 1e3 * still


def of_grid(name):
    lines, filled, _into, _position = BODIES[name]
    return blocks([np.array(line) * WAVE for line in lines], lambda x, y, z: filled(x / WAVE, y / WAVE, z / WAVE))


def ellipsoid(size, times):
    corner = np.array([[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
    t = np.array([corner[list(f)] for f in ((0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5))])
    for _ in range(times):
        a, b, c = np.moveaxis(t, 1, 0); ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        t = np.concatenate([np.stack(x, 1) for x in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
    return t / np.linalg.norm(t, axis=2, keepdims=True) * size


duct = of_grid('duct')
write_stl(work / 'duct.stl', duct); write_stl(work / 'aircraft.stl', of_grid('aircraft')); write_stl(work / 'large.stl', ellipsoid([.5, 2., .4], 7))
(work / 'broken.stl').write_text('solid nothing')
window = open_window(1550, 900)
settle(window, .3)
window.main_tabs.setCurrentWidget(window.po_solver); settle(window, .4)
page = window.po_solver.workspace
row, canvas = page.bounce_row, page.canvas


def choose(path):
    page.mesh.set_path(str(path)); page.mesh.editing_finished.emit()
    return pause(60, lambda: not page._look.isActive() and not page._reading())


def legs():
    return {name.removeprefix('rays/'): np.array(canvas.model.group(name).geometry) for name in canvas.model.group_ids if name.startswith('rays/')}


def ready(look=None):
    survey = page._ray_survey
    return survey is not None and survey.look == (look or row.look()) and not page._look.isActive() and bool(legs() or 'No ray' in row.said.text())


def toward(azimuth, elevation):
    """Azimuth counts from the nose here, whatever the version does."""
    a, e = np.radians((azimuth, elevation))
    return np.array([-np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)])


def picture(name):
    if pictures:
        pictures.mkdir(parents=True, exist_ok=True); settle(window, .2); window.grab().save(str(pictures / f'{name}.png'))


def arrives():
    """The direction in which the rays shown come in, from the radar to the body."""
    way = legs()['to the body']; way = way[:, 1] - way[:, 0]
    return way / np.linalg.norm(way, axis=1)[:, None]


say(not row.isVisible(), 'without a mesh there is no row for the rays')
page.units.setCurrentIndex(page.units.findData('meters'))
choose(work / 'duct.stl')
say(row.isVisible() and not legs(), 'with a mesh the row is there, and no rays before they are wanted')
view = lambda: tuple(np.round(np.concatenate([np.ravel(getattr(canvas.axes, f'get_{axis}lim')()) for axis in 'xyz' if hasattr(canvas.axes, f'get_{axis}lim')] + [[getattr(canvas.axes, 'elev', 0), getattr(canvas.axes, 'azim', 0)]]), 9)) if hasattr(canvas, 'axes') else None
before = view()
row.azimuth.setValue(NOSE + 180.); row.elevation.setValue(25.); row.wanted.click()
done, still = pause(30, ready)
say(done and np.allclose(arrives(), -toward(180., 25.), atol=1e-6), f'the rays come from azimuth 180, elevation 25; the window stood still for {still:.0f} ms at most')
now, wide = np.array(view()), before[1] - before[0]                  # the texts below it take some room, so it is fitted again
say(np.allclose(now[-2:], before[-2:]) and np.abs(now[:-2] - before[:-2]).max() < .1 * wide, f'the shape keeps its view, elevation {now[-2]:g} and azimuth {now[-1]:g}')
print('     ', re.sub('<[^>]*>', '', row.said.text()).replace('&nbsp;', ' ')[:260])
picture('duct')

# Many looks one after the other, faster than they can be followed.
for step in range(40):
    row.azimuth.setValue(NOSE + 150. + step); app.processEvents()
done, still = pause(30, ready)
say(done and np.allclose(arrives(), -toward(189., 25.), atol=1e-6), 'after 40 quick changes the rays are those of the last look')
row.azimuth.setValue(NOSE + 145.)

# The number that the row says, beside rays followed here.
done, _ = pause(30, ready)
from all_bounces import own_rays
paths = page._ray_survey.paths
first = paths.points[:, 0]
count, _points, _end = own_rays(duct, first + paths.toward, np.tile(-paths.toward, (len(first), 1)))
says = re.search(r'the body, ([\d.]+)% bounce more than once, at most (\w+)', row.said.text())
say(says and abs(float(says.group(1)) - 100 * np.mean(count > 1)) < 1.1 and says.group(2) == {2: 'twice'}.get(count.max(), str(count.max())),
    f'the row says {says and says.groups()}, my own rays {100 * np.mean(count > 1):.1f} % and {count.max()} times')

# A number under Advanced.
page.advanced.button.click(); page.advanced.set_bounces(3); done, _ = pause(10, ready)
out = legs().get('left out')
says = re.search(r'After 3 bounces, as chosen under Advanced, ([\d.]+)% go on', row.said.text())
say(out is not None and says and abs(float(says.group(1)) - 100 * np.mean(count > 3)) < 1.1, f'after three bounces it says {says and says.group(1)} % go on, my own rays {100 * np.mean(count > 3):.1f} %')
print('     ', re.sub('<[^>]*>', '', row.said.text()).replace('&nbsp;', ' ')[:400]); picture('duct_three')

# The same file exported again, other units, turned over, another palette.
write_stl(work / 'duct.stl', duct * [1., 1., -1.]); page._look_at_files()
done, _ = pause(30, lambda: ready() and page._ray_survey.is_of(*page._ray_survey.files))
ends = np.concatenate([x.reshape(-1, 3) for name, x in legs().items() if name not in ('to the body',)])
say(done and ends[:, 2].min() < -.03, 'a mesh that was exported again under the same name has its own rays')
size = np.ptp(np.concatenate([x.reshape(-1, 3) for x in legs().values()]), axis=0)
page.units.setCurrentIndex(page.units.findData('inches')); done, _ = pause(30, ready)
now = np.ptp(np.concatenate([x.reshape(-1, 3) for x in legs().values()]), axis=0)
say(done and np.allclose(now / size, .0254, rtol=1e-6), f'in inches the rays shrink with the body ({(now / size).round(4)})')
page.units.setCurrentIndex(page.units.findData('meters')); pause(30, ready)

# Another tab meanwhile, then back.
row.azimuth.setValue(NOSE + 160.); window.main_tabs.setCurrentIndex(0); settle(window, .5)
window.main_tabs.setCurrentWidget(window.po_solver); done, _ = pause(30, ready)
say(done and np.allclose(arrives(), -toward(160., 25.), atol=1e-6), 'after a visit to another tab the rays are those of the look that was entered')

# A run while the rays are shown.
page.advanced.set_bounces(None)
looks(page, '10', '0:355:5', '25')
page.output.set_path(str(work / 'duct_po.grim'))
begun = time.monotonic(); page.solve_button.click()
_, still = pause(90, lambda: page.job_is_running())
row.azimuth.setValue(NOSE + 175.); done, turned = pause(20, ready)
done, still = pause(120, lambda: not page.job_is_running() and page._waiting is None and page.result)
say(done and 'all bounces (up to' in about(page), f'solved with the rays shown in {time.monotonic() - begun:.0f} s: {about(page)[:90]!r}; the window stood still for {max(still, turned):.0f} ms at most')
picture('solved')
_, _ = pause(20, ready)
say(ready() and np.allclose(arrives(), -toward(175., 25.), atol=1e-6), 'the rays of a look that was entered during the run')
for count in (None, 1, 2, 6, 14, 50):
    page.advanced.set_bounces(count); page.output.set_path(str(work / f'n{count}.grim')); enter(page, 'azimuths_deg', '180'); page.solve_button.click()
    pause(60, lambda: page.job_is_running()); pause(120, lambda: not page.job_is_running() and page._waiting is None)
for count in (None, 1, 2, 6, 14, 50):
    use(page, work / f'n{count}.grim'); settle(window, .1)
    if page.settings()['bounces'] != count:
        say(False, f'solved with {count}, opened as {page.settings()["bounces"]}')
say(True, f'results solved with automatic, 1, 2, 6, 14 and 50 bounces open with that choice; the list holds {[page.advanced.number.itemText(n) for n in range(page.advanced.number.count())]}')

# Off again.
row.wanted.setChecked(False); settle(window, .3)
say(not legs() and canvas.model.group('body').style['alpha'] == 1. and page._ray_survey is None, 'switched off: no rays are left, and the body is solid again')
row.wanted.setChecked(True)
done, _ = choose(work / 'aircraft.stl'); row.azimuth.setValue(NOSE + 60.); row.elevation.setValue(35.); done, _ = pause(30, ready)
picture('aircraft')
done, _ = choose(work / 'broken.stl'); settle(window, .3)
say(not row.isVisible() and not legs(), f'a mesh that cannot be read: the row is gone, no ray is left; it says {page.mesh_hint.text()[:80]!r}')

# A large mesh.
begun = time.monotonic(); choose(work / 'large.stl'); done, still = pause(60, ready)
say(done and still < 1500, f'131,072 triangles: the rays are there {time.monotonic() - begun:.1f} s after the mesh was chosen; the window stood still for {still:.0f} ms at most')
begun = time.monotonic(); row.azimuth.setValue(NOSE + 100.); done, still = pause(60, ready)
say(done and time.monotonic() - begun < 5, f'another look at it: {time.monotonic() - begun:.1f} s, still for {still:.0f} ms at most')
picture('large')
from GRIM_Backend.ui.palette import APPLICATION_PALETTES
for name, palette in APPLICATION_PALETTES.items():
    if not palette['is_dark']:
        choose(work / 'duct.stl'); row.azimuth.setValue(NOSE + 160.); row.elevation.setValue(25.); pause(30, ready)
        window.po_solver.workspace.apply_application_palette(palette); pause(10, ready); picture('light'); break

# GRIM closes while a large mesh is followed.
write_stl(work / 'large.stl', ellipsoid([.5, 2.1, .4], 7)); page.mesh.set_path(str(work / 'large.stl')); page.mesh.editing_finished.emit()
pause(60, lambda: page._ray_survey is not None and page._ray_survey.running())
begun = time.monotonic(); window.close(); settle(window, .2)
say(not window.isVisible(), f'GRIM closes while a large mesh is followed, after {time.monotonic() - begun:.1f} s')
while len(threading.enumerate()) > 1 and time.monotonic() - begun < 20:
    app.processEvents(); time.sleep(.05)
print(f'      threads left {time.monotonic() - begun:.1f} s after that: {[thread.name for thread in threading.enumerate()[1:]]}')
print('ALL RIGHT' if not wrong else f'{len(wrong)} WRONG', flush=True)
os._exit(0)
