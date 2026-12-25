"""The row "Coated area" of the estimate window, used the way a person uses it.

    area_window.py CHECKOUT

- A new export under the same name: does the share that is shown follow it?
- Large meshes: the units are changed a few times and the window is closed; how many looks at the area go on, and how long?
- The largest pause of the window meanwhile. About a minute.
"""
import os
import sys
import threading
import time
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
root = Path(sys.argv.pop(1)).resolve()
sys.path[:0] = [str(root), str(root / 'tools/GHOST')]
import numpy as np
from PySide6.QtWidgets import QApplication

from tests import test_assembly_grim as shared
from tests.test_assembly_features import box, write_stl

wrong = 0


def say(right, text):
    global wrong
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


class Window(shared.PanelGuidance):
    def runTest(self):
        pass


def pause(seconds):
    longest, until = 0., time.monotonic() + seconds
    while time.monotonic() < until:
        started = time.monotonic()
        QApplication.processEvents()
        longest = max(longest, time.monotonic() - started)
        time.sleep(.005)
    return longest


def wait(done, seconds=60):
    until, longest = time.monotonic() + seconds, 0.
    while not done() and time.monotonic() < until:
        longest = max(longest, pause(.05))
    pause(.4)
    return longest


def globe(count):
    """A ball of about this many triangles, and its upper half."""
    n = int((count / 4) ** .5)
    lat, lon = np.linspace(-np.pi / 2, np.pi / 2, n + 1), np.linspace(0, 2 * np.pi, 2 * n + 1)
    at = np.stack([np.cos(lat)[:, None] * np.cos(lon), np.cos(lat)[:, None] * np.sin(lon), np.repeat(np.sin(lat)[:, None], len(lon), 1)], -1)
    a, b, c, d = at[:-1, :-1], at[:-1, 1:], at[1:, 1:], at[1:, :-1]
    out = np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([a, c, d], 2).reshape(-1, 3, 3)])
    return out[np.linalg.norm(np.cross(out[:, 1] - out[:, 0], out[:, 2] - out[:, 0]), axis=1) > 0]


w = Window()
w.setUp()
folder = w.dir
(folder / 'coat.csv').write_text('frequency_ghz,resistance_ohm,reactance_ohm\n1,120,90\n10,150,60\n')
body = box((.4, 2., .3))
side = body[np.isclose(body[:, :, 0].min(axis=1), .2)]
write_stl(folder / 'body.stl', body)
write_stl(folder / 'area.stl', side)
dialog = w.estimate_dialog()
dialog.show()


def pick(field, path):
    field.set_path(str(path))
    field.editing_finished.emit()
    pause(.2)


pick(dialog.mesh, folder / 'body.stl')
dialog.units.setCurrentIndex(dialog.units.findData('meters'))
hidden = not dialog.coated_area.isVisible()
pick(dialog.coating, folder / 'coat.csv')
say(hidden and dialog.coated_area.isVisible(), 'the row appears with a coating and not before')
pick(dialog.coated_area, folder / 'area.stl')
wait(lambda: 'Covers' in dialog.area_hint.text())
one = dialog.area_hint.text()
time.sleep(1.1)                                                     # a new export, both sides now
write_stl(folder / 'area.stl', np.concatenate([side, side * [-1, 1, 1]]))
os.utime(folder / 'area.stl')
wait(lambda: dialog.area_hint.text() != one, 4)
say(dialog.area_hint.text() != one, f'a new export of the area under the same name: {one!r}, then {dialog.area_hint.text()!r}')

big = globe(200_000)
write_stl(folder / 'big.stl', big)
write_stl(folder / 'cap.stl', big[big[:, :, 2].min(axis=1) > -1e-9])
before = threading.active_count()
pick(dialog.mesh, folder / 'big.stl')
pick(dialog.coated_area, folder / 'cap.stl')
longest, most = 0., 0
for unit in ('inches', 'meters', 'inches', 'meters', 'inches'):
    index = dialog.units.findData(unit)
    dialog.units.setCurrentIndex(index)
    dialog.units.activated.emit(index)
    longest = max(longest, pause(.7))
    most = max(most, threading.active_count() - before)
dialog.reject()
started = time.monotonic()
wait(lambda: threading.active_count() <= before, 100)
after = time.monotonic() - started - .4
say(most <= 3, f'{len(big):,} triangles, units changed five times: up to {most} looks at the files at once')
say(after < 3, f'after closing the window they went on for {after:.0f} s')
say(longest < .5, f'the window stood still for at most {1e3 * longest:.0f} ms')
w.doCleanups()
print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
os._exit(bool(wrong))
