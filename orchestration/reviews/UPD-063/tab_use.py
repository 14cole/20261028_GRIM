"""The PO Solver tab used the way a person uses it. The checks of the old dialog (../UPD-057_058, ../UPD-059/area_window.py), for the tab.

    tab_use.py CHECKOUT [says,looks,area,open,time]

says:  what the tab says about steps and time, what the button "Use" enters, and entries that nobody should make.
looks: another mesh, a missing and a broken one while the trial looks run; the mesh exported anew while it is open.
area:  the share of a coated area after a new export; how many looks at a large area go on at once, how long after closing, and how the window answers.
open:  Open result… for two bodies whose files have the same names, after a file was changed, moved or lost; what the tab then solves again.
time:  the told time against the run, bare and coated, one and 41 frequencies, elevation 0 and 15. Two minutes with nothing else running.
"""
import os
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QT_LOGGING_RULES', 'default.warning=false')
root = Path(sys.argv.pop(1)).resolve()
parts = sys.argv.pop(1).split(',') if len(sys.argv) > 1 else ['says', 'looks', 'area', 'open', 'time']
sys.path[:0] = [str(root), str(root / 'tools/GHOST'), str(Path(__file__).resolve().parent.parent / 'UPD-057_058')]
import numpy as np
from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication, QMessageBox

app = QApplication.instance() or QApplication([])
from GRIM_Backend.po.workspace import PoSolverWorkspace
from tests.test_assembly_features import box, write_stl

sys.argv[1:] = [str(root), 'none']              # only the shapes of that script
from steps_and_time import ellipsoid, plane

HEADER, wrong = 'frequency_hz,resistance_ohm,reactance_ohm\n', 0
folder = Path(tempfile.mkdtemp())
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes)


def say(right, text):
    global wrong
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


def pause(seconds, until=None):
    """The longest time that the window stood still. QTest.qWait would hold up the threads that try the looks."""
    longest, end = 0., time.perf_counter() + seconds
    while time.perf_counter() < end and not (until and until()):
        began = time.perf_counter()
        app.processEvents()
        longest = max(longest, time.perf_counter() - began)
        time.sleep(.003)
    return longest


def opened(mesh='', frequencies='3', azimuths='0:359:1', elevations='0'):
    page = PoSolverWorkspace()
    page.resize(1300, 800)
    page.show()
    page.units.setCurrentIndex(page.units.findData('meters'))
    for key, text in zip(page.axes, (frequencies, azimuths, elevations)):
        page.axes[key].setText(text)
    if mesh:
        choose(page, page.mesh, mesh)
    return page


def choose(page, picker, path, seconds=0.):
    picker.set_path(str(path)); picker.editing_finished.emit()
    pause(seconds or 60, None if seconds else lambda: not page._look.isActive())


def solved(page, output):
    page.output.set_path(str(output))
    began = time.perf_counter()
    page.solve_button.click()
    pause(5, page.job_is_running)
    assert page.job_is_running(), page.error.text()
    pause(300, lambda: not page.job_is_running())
    return time.perf_counter() - began


if 'says' in parts:
    write_stl(folder / 'box.stl', box((1., 3., .5)))
    page = opened(folder / 'box.stl')
    say('Takes' in page.run_time.text(), f'box: {page.mesh_hint.text()} | {page.advice.text()} | {page.run_time.text()} | {page.use_step.text()}')
    page.use_step.click()
    say(page.axes['azimuths_deg'].text() == '0:359.1:0.9' and not page.use_step.isVisible(), f"the button enters {page.axes['azimuths_deg'].text()}; then {page.advice.text()}")
    for entry, expected in (('-180:180:1', '-180:179.1:0.9'), ('0:180:1', '0:180:0.9'), ('30:60:1', '30:59.7:0.9'), ('', None)):
        page.axes['azimuths_deg'].setText(entry)
        if page.use_step.isVisible():
            page.use_step.click()
        got = page.axes['azimuths_deg'].text()
        say(expected is None or got == expected, f'entry {entry!r} becomes {got!r}')
    for entry in ('-30:30', '0:21:1, 100:121:1', '0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 30, 90'):
        page.axes['azimuths_deg'].setText(entry)            # one even sweep can't stand for it, or it can't be read yet
        say(not page.use_step.isVisible(), f'entry {entry!r}: no button')
    page.axes['azimuths_deg'].setText('0:359:1')
    for key, entry in (('frequencies_ghz', '0'), ('frequencies_ghz', '-3'), ('frequencies_ghz', '3e400'), ('frequencies_ghz', '1e-9'), ('frequencies_ghz', '5000'), ('elevations_deg', '90'),
                       ('elevations_deg', '-90, 90'), ('elevations_deg', '100'), ('azimuths_deg', '0:360:0.004'), ('azimuths_deg', '10'), ('azimuths_deg', '0,1,1'), ('azimuths_deg', '0:360:1')):
        before = page.axes[key].text()
        try:
            page.axes[key].setText(entry)
            told = page.advice.text() + ' | ' + page.run_time.text()
            page.settings()
            refused = 'taken'
        except ValueError as error:
            refused = f'refused: {error}'
        except Exception as error:
            say(False, f'{key} {entry!r}: {type(error).__name__}: {error}'); refused = ''
        print(f'      {key} {entry!r}: {told} | {refused}')
        page.axes[key].setText(before)
    page.close()

if 'looks' in parts:
    write_stl(folder / 'plane.stl', plane(5)); write_stl(folder / 'ball.stl', ellipsoid([.5, 1.5, .5], 6)); write_stl(folder / 'box.stl', box((1., 3., .5)))
    page = opened()
    choose(page, page.mesh, folder / 'plane.stl', .3)
    first = page._survey
    choose(page, page.mesh, folder / 'box.stl')
    say('3.16 m' in page.advice.text(), f'another mesh meanwhile: {page.advice.text()}')
    began = time.perf_counter(); pause(30, lambda: not first.running())
    say(time.perf_counter() - began < 3 and '3.16 m' in page.advice.text(), f'the first looks ended {time.perf_counter() - began:.1f} s later, and the tab still says: {page.advice.text()}')
    choose(page, page.mesh, folder / 'missing.stl', .3)
    say('no such file' in page.mesh_hint.text() and not page.advice.isVisible() and 'Takes' not in page.run_time.text(), f'a mesh that is not there: {page.mesh_hint.text()!r}')
    (folder / 'broken.stl').write_bytes(b'solid nothing\nendsolid\n')
    choose(page, page.mesh, folder / 'broken.stl')
    say('cannot be used' in page.mesh_hint.text(), f'a broken mesh: {page.mesh_hint.text()!r}')
    # Exported anew, twice as long, while it is open: Solve must take the new one.
    write_stl(folder / 'part.stl', box((1., 3., .5)))
    choose(page, page.mesh, folder / 'part.stl')
    page.axes['azimuths_deg'].setText('0:355:5')
    time.sleep(.02); write_stl(folder / 'part.stl', box((1., 6., .5)))
    solved(page, folder / 'part.grim')
    say('6 × 0.5 m' in page.mesh_hint.text() and abs(page.plot.curves()[1].max() - 10 * np.log10(4 * np.pi * 9 / (.299792458 / 3) ** 2)) < 1., f'exported anew: {page.mesh_hint.text()} The highest level is {page.plot.curves()[1].max():.1f} dBsm, a 6 x 0.5 m plate has {10 * np.log10(4 * np.pi * 9 / (.299792458 / 3) ** 2):.1f}')
    page.close()
    for mesh in ('plane.stl', 'ball.stl'):
        page = opened(); choose(page, page.mesh, folder / mesh, .7)
        survey, began = page._survey, time.perf_counter()
        page.close(); page.deleteLater()
        pause(60, lambda: not survey.running())
        print(f'      {mesh}: the tab was closed, the looks ended {time.perf_counter() - began:.1f} s later (GRIM ends with them running)')

if 'area' in parts:
    body = box((.4, 2., .3))
    side = body[np.isclose(body[:, :, 0].min(axis=1), .2)]
    write_stl(folder / 'body.stl', body); write_stl(folder / 'area.stl', side)
    (folder / 'coat.csv').write_text(HEADER + '1e9,120,90\n10e9,150,60\n')
    page = opened(folder / 'body.stl')
    hidden = not page.coated_area.isVisible()
    page.coating.set_path(str(folder / 'coat.csv')); pause(.2)
    say(hidden and page.coated_area.isVisible(), 'the row of the coated area appears with a coating and not before')
    choose(page, page.coated_area, folder / 'area.stl')
    one = page.area_hint.text()
    time.sleep(.02); write_stl(folder / 'area.stl', np.concatenate([side, (side * [-1, 1, 1])[:, ::-1]]))
    QApplication.sendEvent(page, QEvent(QEvent.Type.WindowActivate))        # back from the CAD program
    pause(3, lambda: page.area_hint.text() != one and 'Covers' in page.area_hint.text())
    say(page.area_hint.text() != one, f'a new export of the area under the same name: {one!r}, then {page.area_hint.text()!r}')
    page.axes['azimuths_deg'].setText('0:330:30')
    solved(page, folder / 'area.grim')
    say('17% of the skin' in page.result_title.text() or '34' in page.result_title.text() or page.area_hint.text().split('%')[0].split()[-1][:4] in page.result_title.text(),
        f'after Solve the row says {page.area_hint.text()!r}, the result {page.result_title.text()[-60:]!r}')
    big = ellipsoid([1., 1., 1.], 7)
    write_stl(folder / 'big.stl', big); write_stl(folder / 'cap.stl', big[big[:, :, 2].min(axis=1) > -1e-9])
    before = threading.active_count()
    choose(page, page.mesh, folder / 'big.stl', .2); choose(page, page.coated_area, folder / 'cap.stl', .2)
    longest, most = 0., 0
    for unit in ('inches', 'meters', 'inches', 'meters', 'inches'):
        page.units.setCurrentIndex(page.units.findData(unit))
        longest, most = max(longest, pause(.7)), max(most, threading.active_count() - before)
    page.close()
    began = time.perf_counter(); pause(100, lambda: threading.active_count() <= before)
    say(most <= 3, f'{len(big):,} triangles, units changed five times: up to {most} looks at the files at once')
    say(time.perf_counter() - began < 3, f'after closing they went on for {time.perf_counter() - began:.0f} s')
    say(longest < 1., f'the window stood still for at most {1e3 * longest:.0f} ms')

if 'open' in parts:
    for name, ohm in (('first', '5,5'), ('second', '300,100')):
        (folder / name).mkdir()
        write_stl(folder / name / 'body.stl', box((1., 3. if name == 'first' else 2., .5)))
        (folder / name / 'coating.csv').write_text(f'{HEADER}2e9,{ohm}\n4e9,{ohm}\n')
        page = opened(folder / name / 'body.stl', azimuths='0:330:30')
        page.coating.set_path(str(folder / name / 'coating.csv')); pause(.2)
        solved(page, folder / name / 'body_po.grim')
    levels = {}
    for name in ('second', 'first', 'second'):                      # the page still holds the other body's files
        page.open_result(str(folder / name / 'body_po.grim')); pause(60, lambda: not page._look.isActive())
        levels[name] = page.plot.curves()[1].copy()
        say(Path(page.mesh.path()).parent.name == name and Path(page.coating.path()).parent.name == name and not page.error.isVisible(), f'Open result of the {name} body: {Path(page.mesh.path()).parent.name}/body.stl, {Path(page.coating.path()).parent.name}/coating.csv {page.error.text() if page.error.isVisible() else ""}')
        solved(page, folder / 'again.grim')
        say(np.allclose(page.plot.curves()[1], levels[name], atol=1e-3), f'solved again as it was filled in: the same levels')
    (folder / 'third').mkdir(); shutil.copy(folder / 'first/body_po.grim', folder / 'third')
    page.close(); page = opened()
    page.open_result(str(folder / 'third/body_po.grim')); pause(.5)
    say(page.error.isVisible() and 'body.stl was not found' in page.error.text() and 'coating.csv was not found' in page.error.text(), f'alone in another folder: {page.error.text()}')
    write_stl(folder / 'third/body.stl', box((1., 3.1, .5)))
    page.open_result(str(folder / 'third/body_po.grim')); pause(.5)
    say('body.stl has changed since' in page.error.text(), f'beside another mesh of that name: {page.error.text()}')
    half = (folder / 'first/body_po.grim').read_bytes()
    for name, content in (('text.grim', b'not a file of GRIM'), ('empty.grim', b''), ('half.grim', half[:len(half) // 2]), ('damaged.grim', half[:300] + bytes(200) + half[500:])):
        (folder / name).write_bytes(content)
        page.error.clear()
        try:
            page.open_result(str(folder / name))
            say('is not a result of the PO solver' in page.error.text(), f'{name}: {page.error.text()}')
        except Exception as error:                                  # in the window this ends on the error output, and nothing is said
            say(False, f'{name}: {type(error).__name__}: {error}, and the tab says nothing')
    page.close()

if 'time' in parts:
    write_stl(folder / 'plane.stl', plane(5))
    (folder / 'absorber.csv').write_text(f'{HEADER}2e9,120,150\n20e9,120,150\n')
    for number, (coated, frequencies, azimuths, elevation) in enumerate(((0, '10', '0:359:3', '0'), (1, '10', '0:359:3', '0'), (0, '8:12:0.1', '0:354:6', '0'), (1, '8:12:0.1', '0:348:12', '0'), (0, '10', '0:359:3', '15'))):
        page = opened('', frequencies, azimuths, elevation)
        page.coating.set_path(str(folder / 'absorber.csv') if coated else '')
        choose(page, page.mesh, folder / 'plane.stl')
        entries, words = page.settings(), page.run_time.text()
        told = page._survey.speed.seconds(len(entries['azimuths_deg']), len(entries['frequencies_ghz']))
        took = solved(page, folder / f'out{number}.grim')
        say(.6 < told / took < 1.7, f"{'coated' if coated else 'bare'}, {len(entries['frequencies_ghz'])} frequencies, {len(entries['azimuths_deg'])} looks, elevation {elevation}: {words} It took {took:.1f} s, told {told:.1f}")
        page.close()
shutil.rmtree(folder, ignore_errors=True)
print('ALL RIGHT' if not wrong else f'{wrong} WRONG', flush=True)
os._exit(bool(wrong))
