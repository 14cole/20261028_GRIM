"""UPD-123: files dropped on the Assembly tab with one "3-D part" option, through Qt's own search for the widget that takes them.

    PYTHONPATH=orchestration/checks python drop.py CHECKOUT OUT FILES       # FILES: the folder that rocket_files.py wrote

Everything at once, one by one, on rows of the parts list, names that match and names that don't, files that fit nothing, and while something runs.
"""
import shutil
import sys
import time
from pathlib import Path

files = Path(sys.argv[3]).resolve()
probe = Path(__file__).resolve().parents[2] / 'checks' / 'probes' / 'probe_assembly.py'
source = probe.read_text(encoding='utf-8')
exec(compile(source[:source.index("with p.step('write the parts')")], str(probe), 'exec'))
exec(compile(source[source.index('# --- the Assembly tab'):source.index("with p.step('a vehicle built in the tab')")], str(probe), 'exec'))
from display_strip import old_names         # since UPD-168 Display is a menu
old_names(space)
from PySide6.QtCore import QMimeData, QPointF, QUrl
from PySide6.QtGui import QDragEnterEvent, QDragMoveEvent, QDropEvent
from PySide6.QtWidgets import QApplication, QMessageBox

for each in files.iterdir():
    if each.is_file():
        shutil.copy(each, p.work / each.name)
D, wrong, windows, questions, press = p.work, 0, [], [], ['3-D part']
shutil.copy(D / 'latch.grim', D / 'bolt.grim'); shutil.copy(D / 'latches.csv', D / 'bolt.csv')
(D / 'where.csv').write_text('x,y,z\n3.40955,23.62205,1.9685\n-3.40955,23.62205,1.9685\n')
(D / 'lines.csv').write_text('line,x,y,z\n' + ''.join(f'a,{row}\n' for row in (D / 'joint.csv').read_text().split()[1:]))
(D / 'table.csv').write_text('a,b\n1,2\n'); (D / 'notes.txt').write_text('notes')


def say(right, text):
    global wrong
    wrong += not right
    print('right' if right else 'WRONG', text, flush=True)


def take(kind):
    def answer(dialog):
        windows.append((kind, {key: Path(picker.path()).name for key, picker in dialog.pickers.items()}, Path(dialog.csv.path()).name, dialog.check.text()))
        dialog.accept()
        if not dialog.result():
            windows.append(('not added', dialog.problem.text()))
            dialog.reject()
        return dialog.result()
    return answer


def asks(box):
    names = [button.text() for button in box.buttons()]
    questions.append((' '.join(box.text().split()), names))
    next((button for button in box.buttons() if button.text().startswith(press[0])), box.buttons()[-1]).click()
    return 0


p.on_dialog['SolidDialog'], p.on_dialog['LineDialog'] = take('3-D part'), take('line')
p.app()
QMessageBox.exec = asks


told, once = [], []


def listen():
    """Note every message of the tab: a later one can take the place of one that was never seen."""
    for name in ('_announce', '_show_error'):
        method = getattr(panel, name)
        setattr(panel, name, lambda text, *more, method=method, **named: (told.append(' '.join(str(text).split())), method(text, *more, **named))[1])


def drop(names, on=None, place=None):
    """Drop files where Windows would, and tell what came of it."""
    if not once:
        once.append(listen())
    windows.clear(); questions.clear(); told.clear()
    on = on or space.scene_canvas
    place = on.rect().center() if place is None else place
    at, handle, data = QPointF(on.mapTo(window, place)), window.windowHandle(), QMimeData()
    data.setUrls([QUrl.fromLocalFile(str(D / name)) for name in names])
    how = (Qt.DropAction.CopyAction | Qt.DropAction.MoveAction | Qt.DropAction.LinkAction, data, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    enter = QDragEnterEvent(at.toPoint(), *how); QApplication.sendEvent(handle, enter)
    move = QDragMoveEvent(at.toPoint(), *how)
    if enter.isAccepted():
        move.setDropAction(enter.dropAction()); move.accept()
    QApplication.sendEvent(handle, move)
    if enter.isAccepted() and move.isAccepted():
        QApplication.sendEvent(handle, QDropEvent(at, *how))
        settle()
    print(f'{names}:', *(f'\n      window {each}' for each in windows), *(f'\n      question {each}' for each in questions))
    print('      status:', ' '.join(panel.status_label.text().split()), '| next:', panel.next_step_label.text())
    for each in told[:-1]:
        print('      told before that, and no longer shown:', each)
    return state()


def state():
    return dict(body=Path(panel.base_picker.path()).name, mesh=Path(panel.surface_picker.path()).name,
                parts=[(part.kind, part.label, part.placed, part.response) for part in panel.vehicle_parts()[1:]], datasets=window.table.rowCount())


def row(kind, label):
    table = panel.parts_table
    at = [(part.kind, part.label) for part in panel.vehicle_parts()].index((kind, label))
    return table.viewport(), table.visualItemRect(table.item(at, 1)).center()


def empty(body=True):
    panel.clear_all(); settle()
    choose(panel.coordinate_units, 'inches')
    if body:
        drop(['rocket.grim', 'rocket.stl']); choose(panel.surface_units, 'inches'); choose(panel.coordinate_units, 'inches')


ALL = [('piece', 'Inlet', 'in place', 'inlet.grim'), ('point', 'Latch', '4 points', 'latch.grim'), ('line', 'joint', '1 line', 'joint.grim')]
with p.step('everything at once'):
    empty(body=False)
    s = drop(['joint.grim', 'rocket.grim', 'latch.grim', 'latches.csv', 'inlet.grim', 'joint.csv', 'rocket.stl'])
    choose(panel.surface_units, 'inches'); choose(panel.coordinate_units, 'inches')
    s = state(); print('     ', s)
    say(s['body'] == 'rocket.grim' and s['mesh'] == 'rocket.stl' and sorted(s['parts']) == sorted(ALL) and not s['datasets'], 'seven files make the whole vehicle')

with p.step('one by one'):
    empty()
    s = drop(['latch.grim']); print('     ', s['parts'])
    s = drop(['latches.csv']); print('     ', s['parts'])
    s = drop(['joint.csv']); print('     ', s['parts'])
    s = drop(['joint.grim']); print('     ', s['parts'])

with p.step('pairs'):
    empty()
    s = drop(['bolt.csv', 'latch.grim', 'bolt.grim', 'latches.csv']); print('     ', s['parts'])
    say(sorted(part[1:3] for part in s['parts']) == [('Bolt', '4 points'), ('Latch', '4 points')], 'two responses with their CSVs')
    s = drop(['where.csv', 'inlet.grim']); print('     ', s['parts'])
    for press[0] in ('Line', '3-D part', 'Cancel'):
        before = state()['parts']; s = drop(['where.csv', 'latch.grim', 'joint.grim']); print('     ', press[0], [part for part in s['parts'] if part not in before])
    press[0] = '3-D part'
    before = state()['parts']; s = drop(['lines.csv', 'joint.grim']); print('     ', [part for part in s['parts'] if part not in before])
    before = state()['parts']; s = drop(['lines.csv', 'latch.grim']); print('     ', [part for part in s['parts'] if part not in before])

with p.step('on a row'):
    empty()
    drop(['latch.grim', 'latches.csv']); drop(['inlet.grim'])
    s = drop(['where.csv'], *row('point', 'Latch')); say(('point', 'Latch', '2 points', 'latch.grim') in s['parts'] and not windows, f"other points for the part under the mouse: {s['parts']}")
    s = drop(['bolt.grim'], *row('point', 'Latch')); say(('point', 'Latch', '2 points', 'bolt.grim') in s['parts'] and not windows, f"another response for it: {s['parts']}")
    s = drop(['latches.csv'], *row('piece', 'Inlet')); print('      a CSV on the part that stays in place:', s['parts'])
    s = drop(['joint.grim'], *row('point', 'Latch')); print('      a 2-D file on it:', s['parts'])
    s = drop(['lines.csv'], *row('point', 'Latch')); print('      points of lines on it:', s['parts'])

with p.step('what fits nothing'):
    empty()
    for name in ('table.csv', 'notes.txt'):
        before = state(); s = drop([name]); say(s == before, f'{name} changes nothing')

with p.step('while something runs'):
    empty()
    drop(['latch.grim', 'latches.csv'])
    browse(panel.output_picker, 'busy.grim')
    panel.build_button.click(); QApplication.processEvents()
    running, before = panel.job_is_running(), state()
    s = drop(['bolt.grim', 'bolt.csv'])
    say(running and s['parts'] == before['parts'], f'nothing is added while the vehicle is built (running: {running})')

for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'], problem.get('trace', '')[-1000:])
print('ALL RIGHT' if not wrong and not p.problems else f'{wrong} WRONG')
sys.stdout.flush()
from probe_kit import leave
leave(0)
