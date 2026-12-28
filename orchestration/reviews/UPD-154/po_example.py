"""UPD-154 in the PO Solver tab: its example, done as its README says and with its script, and the boxes for the normals of a mesh.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-154/po_example.py [example] [normals]          NO_QT=a Python without Qt  PICTURES=folder
"""
import io
import tarfile
import faulthandler
import os
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path

faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 400)), exit=True)
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-093'), str(HERE.parent / 'UPD-073'), str(HERE.parent / 'UPD-063'), str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QMessageBox
from by_hand import coat, looks
from hand import browse, drop, pause, read
from rocket import rocket
from window import open_window, settle, work
from GRIM_Backend.datasets.grid import RcsGrid

for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
errors, wrong, parts = [], 0, sys.argv[1:] or ['example', 'normals']
sys.excepthook = lambda kind, value, trace: (errors.append(''.join(traceback.format_exception(kind, value, trace)[-4:])), print('WRONG', errors[-1], flush=True))
tree = Path(os.environ['TREE'])
SHOTS = Path(os.environ['PICTURES']) if os.environ.get('PICTURES') else None
if SHOTS:
    SHOTS.mkdir(parents=True, exist_ok=True)


def say(right, text):
    global wrong
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


def picture(name):
    if SHOTS:
        pause(.2)
        window.grab().save(str(SHOTS / f'{name}.png'))


def click(box):
    """A click with the mouse on the box itself."""
    QTest.mouseClick(box, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(10, box.height() // 2))
    pause(.15)


def load(name):
    """Choose a mesh and wait until it is read, but not for the trial looks that follow in the background."""
    browse(page, work / name, wait=False)
    pause(30, lambda: page._survey is not None and page._survey.round_body is not None and Path(page.mesh.path()).name == name)
    pause(.3)


def field(path):
    grid = RcsGrid.load(str(path))
    return grid, np.asarray(grid.rcs)


def stl(path, triangles):
    triangles = np.asarray(triangles, '<f4')
    rows = np.zeros(len(triangles), np.dtype([('normal', '<f4', 3), ('corners', '<f4', (3, 3)), ('more', '<u2')]))
    rows['corners'] = triangles
    path.write_bytes(b' ' * 80 + np.uint32(len(rows)).tobytes() + rows.tobytes())


def share():
    """How much of the 3-D view is blue and how much is red."""
    canvas = page.canvas
    canvas.draw()
    seen = np.asarray(canvas.buffer_rgba())[..., :3].astype(int)
    key = canvas._normals_key
    if key is not None:
        box, high = key.get_window_extent(canvas.get_renderer()), seen.shape[0]
        seen = seen.copy()
        seen[int(high - box.y1) - 2:int(high - box.y0) + 2, int(box.x0) - 2:int(box.x1) + 2] = 0
    red, green, blue = np.moveaxis(seen, -1, 0)
    return round(float(np.mean((blue > red + 60) & (green > red + 15) & (blue > 90))), 4), round(float(np.mean((red > blue + 45) & (red > green + 45))), 4)


def example():
    source = tree / 'GRIM_Backend/po/example'
    folder = work / 'PO example'
    folder.mkdir()
    for name in ('rocket.exo', 'magnetic_100mil.csv', 'dielectric_100mil.csv'):
        shutil.copy(source / name, folder / name)
    # 1. drop the mesh on the tab
    say(drop(page.canvas, folder / 'rocket.exo') is not None and read(page), f'the mesh is dropped and read: {page.mesh.path() and Path(page.mesh.path()).name}, {page.units.currentText()}, {page.mesh_size.text()!r}, {page.mesh_hint.text()!r}')
    print('      ', page.materials.lines())
    # 2. a material for the nose and for the fins
    order = list(page.materials.lines())
    coat(page, folder / 'magnetic_100mil.csv', [key.removeprefix('block/') for key in order].index('nose')); coat(page, folder / 'dielectric_100mil.csv', [key.removeprefix('block/') for key in order].index('fins'))
    read(page)
    say({key.removeprefix('block/'): value for key, value in page.materials.lines().items()} == {'nose': ('nose', 'magnetic_100mil.csv'), 'body': ('body', 'Metal (PEC)'), 'fins': ('fins', 'dielectric_100mil.csv')}, f'materials: {page.materials.lines()}')
    # 3. the looks
    looks(page, '10', '0:360:1', '0')
    pause(.5)
    print('      ', str(page.entries()).replace(str(work), 'WORK')[:600], '|', page.run_time.text())
    picture('po_ready')
    # 4. Solve
    began = time.monotonic()
    page.solve_button.click()
    pause(200, lambda: not page.job_is_running() and page.runs.runs and page.runs.runs[0].state not in ('Running', 'Waiting', 'Queued'))
    pause(.5)
    run = page.runs.runs[0]
    say(Path(run.path).is_file(), f'solved in {time.monotonic() - began:.0f} s: {run.state}, {Path(run.path).name}; {page.error.text()!r}')
    picture('po_solved')
    window_grid, mine = field(run.path)
    # without the window
    place = work / 'My GRIM folder'
    place.mkdir()
    packed = subprocess.run(['git', '-C', str(tree), 'archive', 'HEAD', 'GRIM_Backend', 'tools/GHOST'], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(packed)) as archive:
        archive.extractall(place, **({'filter': 'data'} if hasattr(tarfile, 'data_filter') else {}))
    for word, python in (('this Python', sys.executable), ('a Python without Qt', os.environ.get('NO_QT', ''))):
        if not python:
            continue
        environment = {key: value for key, value in os.environ.items() if key != 'PYTHONPATH'}
        began = time.monotonic()
        done = subprocess.run([python, 'GRIM_Backend/po/example/solve_headless.py'], cwd=place, env=environment, capture_output=True, text=True, timeout=300)
        took = time.monotonic() - began
        print('      ', done.stdout.replace(str(work), 'WORK').strip().replace('\n', '\n       '), done.stderr.replace(str(work), 'WORK').strip()[-1500:])
        out = place / 'GRIM_Backend/po/example/output'
        grid, theirs = field(out / 'rocket_coated.grim')
        same = all(np.array_equal(getattr(grid, each), getattr(window_grid, each)) for each in ('azimuths', 'elevations', 'frequencies'))
        apart = np.abs(theirs - mine).max() / np.abs(mine).max() if theirs.shape == mine.shape else np.inf
        say(done.returncode == 0 and same and apart < 1e-10, f'the script with {word}, {took:.0f} s: same looks {same}, its field differs from the window\'s by {apart:.1e}; {sorted(each.name for each in out.iterdir())}')
    ignored = subprocess.run(['git', '-C', str(tree), 'check-ignore', *(f'GRIM_Backend/po/example/output/{each.name}' for each in out.iterdir())], capture_output=True, text=True)
    say(len(ignored.stdout.split()) == len(list(out.iterdir())), 'git leaves out what the script writes')


def normals():
    blocks = rocket(.6)
    body = np.concatenate([blocks['nose'], blocks['tube']]) / .0254
    hole = body[body.mean(axis=1)[:, 1] > body[..., 1].min() + 6]
    whole = np.concatenate(list(blocks.values())) / .0254
    for name, triangles in (('closed', whole), ('closed_in', whole[:, ::-1]), ('open', hole), ('open_in', hole[:, ::-1])):
        stl(work / f'{name}.stl', triangles)
    row, show, flip = page.flip_row, page.show_normals, page.flip_normals
    say(row.isHidden() or flip.isChecked(), 'no mesh with holes: no row for the normals')
    for name, open_ in (('closed', False), ('closed_in', False), ('open', True), ('open_in', True), ('closed', False), ('open_in', True)):
        for box in (flip, show):
            if box.isChecked():
                box.click()
        load(f'{name}.stl'); page.units.setCurrentIndex(page.units.findData('inches')); pause(.3)
        say(row.isVisible() == open_, f'{name}: the row is {"shown" if row.isVisible() else "hidden"}; {page.mesh_hint.text()!r}')
        plain = share()
        if not open_:
            continue
        click(show)
        first = share()
        picture(f'po_{name}')
        outward = name == 'open'
        mostly = lambda one, other: one > .004 and other < .25 * one    # of the view, which the list of runs stands beside since UPD-161
        less = lambda seen: tuple(round(a - b, 4) for a, b in zip(seen, plain))          # without what is blue and red anyway
        say(mostly(*(less(first) if outward else less(first)[::-1])), f'      without {plain}, with normals {first} (blue, red)')
        click(flip)
        turned = share()
        say(mostly(*(less(turned)[::-1] if outward else less(turned))), f'      flipped {turned}')
        picture(f'po_{name}_flipped')
        click(show)
        say(not show.isChecked() and share() == plain, f'      and off again: {share()}')
        click(flip)
        say(show.isChecked() and share() == first, f'      Flip mesh normals shows them by itself: {share()}')
    # a closed mesh after a flip: the row stays while the flip is on, as it still says something
    click(flip); say(flip.isChecked(), 'the flip is on')
    load('closed.stl')
    print('       a closed mesh with the flip still on: row shown', row.isVisible(), 'flip', flip.isChecked(), 'colors', share())
    # a hidden block, rays and other themes
    load('open_in.stl')
    for theme in ('Dark', 'Neutral Dark', 'Colorful', 'Windows Classic'):
        window._apply_application_palette(theme, persist=False); pause(.3)
        print('      ', theme, share(), 'flip', flip.isChecked(), 'show', show.isChecked())
        picture(f'po_theme_{theme.replace(" ", "_")}')
    window._apply_application_palette('Dark', persist=False); pause(.2)
    looks(page, '2', '0', '0'); pause(.3)
    page.bounce_row.wanted.click(); pause(8, lambda: page._ray_survey is not None and not page._ray_survey.running()); pause(.5)
    print('       with rays:', share(), page.bounce_row.wanted.isChecked())
    picture('po_rays')
    page.bounce_row.wanted.click(); pause(.5)
    print('       and without them again:', share())


window = open_window(1500, 950); settle(window, .2)
window.main_tabs.setCurrentWidget(window.po_solver); settle(window, .3)
page = window.po_solver.workspace
for part in parts:
    began = time.monotonic()
    try:
        {'example': example, 'normals': normals}[part]()
    except Exception:
        say(False, traceback.format_exc()[-1800:])
    print(f'--- {part}: {time.monotonic() - began:.0f} s', flush=True)
print(f'=== {wrong} WRONG', flush=True)
sys.stdout.flush()
os._exit(1 if wrong else 0)
