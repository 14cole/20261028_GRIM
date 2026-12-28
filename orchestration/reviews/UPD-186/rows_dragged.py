"""UPD-186: rows of the parts list dragged with the real mouse of Windows.

    PYTHONPATH=orchestration/checks python rows_dragged.py CHECKOUT OUT FILES        PICTURES=folder

FILES as for vehicle_files.py. While Windows drags something, the program that it is dragged in waits; so mouse.py moves the mouse from outside. Only on a
GitHub runner. The other script, folders.py, sends the same events itself.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

if os.environ.get('GITHUB_ACTIONS') != 'true' or sys.platform != 'win32':
    sys.exit('Only for a Windows runner of GitHub: it moves the real mouse.')
sys.argv[4:] = ['none']
MOUSE = Path(__file__).resolve().with_name('mouse.py')
__file__ = str(Path(__file__).resolve().with_name('folders.py'))
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nfor part_f in mine_f')[0], __file__, 'exec'), globals())
number_r = 0


def on_screen(spot):
    at, scale = table_f.viewport().mapToGlobal(spot), window.devicePixelRatioF()
    return f'{at.x() * scale:.0f},{at.y() * scale:.0f}'


def hand(*places, **how):
    """Let mouse.py do this, while GRIM goes on."""
    global number_r
    number_r += 1
    told = D / f'mouse_{number_r}.txt'
    job = subprocess.Popen([sys.executable, str(MOUSE), str(told), *places], env={**os.environ, **{key: str(value) for key, value in how.items()}})
    end = time.time() + 40
    while time.time() < end and job.poll() is None:
        p.pump(); time.sleep(.01)
    settle()
    return told.read_text(encoding='utf-8') if told.exists() else f'the hand ended with {job.poll()}'


def seen_at(key):
    """Where a row is now, if it is in view."""
    where = table_f.visualItemRect(table_f.item(at_f(key), 1))
    return Spot(where.left() + 14 * panel._shown_rows[at_f(key)][1] + 30, where.center().y())


place = many_f('dragged')
window.setGeometry(0, 32, 1500, 900); settle()
in_front(window); settle()
print(f'    window in front {window.isActiveWindow()}, {window.devicePixelRatioF():g} times the size')
folder_f('Fasteners') if panel._selected_part[0] == 'body' else (click_f(('body', '')), folder_f('Fasteners'))
click_f(('body', '')); folder_f('Upper')
fasteners, upper = ('folder', ('Fasteners',)), ('folder', ('Upper',))
latch, left, right, rear = (('point', name) for name in ('Latch', 'Left_latch', 'Right_latch', 'Rear_latch'))
table_f.scrollToTop(); settle()
picture_ = str(pictures_186 / 'dragging.png') if pictures_186 else ''
said = hand(on_screen(seen_at(latch)), on_screen(seen_at(fasteners)), **({'PICTURE': picture_} if picture_ else {}))
say(folders_f() == {'Fasteners': ['Latch'], 'Upper': []}, f'a part dragged on a folder ({said}): {rows_f()}')
hand(on_screen(seen_at(left))); hand(on_screen(seen_at(right)), KEY='control')
say([each for each in rows_f() if each.endswith('*')] == ['Left latch*', 'Right latch*'], f'two rows clicked, the second with Ctrl: {rows_f()}')
hand(on_screen(seen_at(right)), on_screen(seen_at(upper)))
say(folders_f() == {'Fasteners': ['Latch'], 'Upper': ['Left_latch', 'Right_latch']}, f'both dragged on the other folder: {rows_f()}')
hand(on_screen(seen_at(upper)), on_screen(seen_at(latch)))
say(folders_f() == {'Fasteners': ['Latch'], 'Fasteners/Upper': ['Left_latch', 'Right_latch']}, f'that folder dragged on a part of the first one: {rows_f()}')
before = folders_f()
hand(on_screen(seen_at(('folder', ('Fasteners', 'Upper')))), on_screen(seen_at(latch)), on_screen(seen_at(('body', ''))), KEY='escape')
say(folders_f() == before and table_f._aim is None, f'dragged to the body, and Esc: {rows_f()}, mark {table_f._aim}')
hand(on_screen(seen_at(latch)), on_screen(Spot(table_f.viewport().width() + 420, 200)))
say(folders_f() == before and table_f._aim is None, f'a part dragged to the 3-D view: {rows_f()}, mark {table_f._aim}')
hand(on_screen(seen_at(latch)), on_screen(Spot(200, -29)), HOLD='.3')
say(folders_f() == before, f'and out of the window above: {rows_f()}')
hand(on_screen(seen_at(fasteners)), on_screen(seen_at(latch)))
say(folders_f() == before, f'a folder dragged on a part in it: {rows_f()}')
hand(on_screen(seen_at(('folder', ('Fasteners', 'Upper')))), on_screen(seen_at(('body', ''))))
say(folders_f() == {'Fasteners': ['Latch'], 'Upper': ['Left_latch', 'Right_latch']}, f'the inner folder dragged on the body: {rows_f()}')
hand(on_screen(spot_f(fasteners, arrow=True)))
say('+/Fasteners*' in rows_f() or '+/Fasteners' in rows_f(), f'its arrow clicked: {rows_f()}')
hand(on_screen(spot_f(fasteners, arrow=True)))
# A long list scrolls while something is held at its edge.
for number in range(8):
    panel._change_folders(lambda folders: folders.add((f'Folder {number}',)))
panel._refresh_vehicle_ui(); settle()
table_f.scrollToBottom(); settle()
last = panel._shown_rows[-1][0].key
view = table_f.viewport()
print(f'    {table_f.rowCount()} rows, {view.height() // table_f.rowHeight(0)} in view, the last is {last}')
hand(on_screen(seen_at(last)), on_screen(Spot(100, 4)), HOLD='4')
first_ = panel._shown_rows[table_f.rowAt(1)][0]
say(panel.model.values.folders.of(last) != () or table_f.verticalScrollBar().value() == 0,
    f'the last part held at the upper edge for 4 s: the list is at {table_f.verticalScrollBar().value()} of {table_f.verticalScrollBar().maximum()}, it is in {panel.model.values.folders.of(last)}')
print('   ', rows_f())
for problem in p.problems:
    print('PROBLEM', problem.get('where'), str(problem.get('error'))[:900])
print(f'=== {wrong} WRONG', flush=True)
window._confirm_python_script_close = lambda *_: True
panel._recipe_dirty = False
leave(int(bool(wrong)))
