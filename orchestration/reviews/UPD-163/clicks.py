"""UPD-163 in the PO Solver tab: what is marked, plotted, drawn and handed to Assembly, after each click and key in the list of runs.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-163/clicks.py [each] [drag] [box] [random=N] [going]      SEED=…  PICTURES=folder

each     a click on every column of every run, after that the arrow, page, Home, End and Tab keys, and a letter
drag     the mouse is pressed on one run and let go on another one; pressed and moved outside
box      the box of the marked run, of another one, by the mouse and with the space bar, six runs with room for five in the plot
random   N random clicks, keys, boxes, removals, opened results and new runs, compared after each with a model of what the submission says
going    clicks while a run goes on and others wait: the plot stays, and Assembly gets nothing that is not seen
"""
import faulthandler
import os
import random
import sys
import time
import traceback
from pathlib import Path

faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 240)), exit=True)
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-073'), str(HERE.parent / 'UPD-063'), str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox
from by_hand import coat, looks
from hand import browse, column, mark, open_results, pause, read
from window import app, open_window, settle, work
from tests.test_assembly_features import box, write_stl

told, wrong = [], 0
for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda *a, **k: (told.append(str(a[2]) if len(a) > 2 else ''), QMessageBox.StandardButton.Yes)[1]))
sys.excepthook = lambda kind, value, trace: print('WRONG', ''.join(traceback.format_exception(kind, value, trace)[-4:]), flush=True)
SHOTS = Path(os.environ['PICTURES']) if os.environ.get('PICTURES') else None


def say(right, text):
    global wrong
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


def picture(name):
    if SHOTS:
        SHOTS.mkdir(parents=True, exist_ok=True)
        window.grab().save(str(SHOTS / f'{name}.png'))


write_stl(work / 'box.stl', box((1., 3., .5)))
window = open_window(1550, 900)
settle(window, .3)
window.main_tabs.setCurrentWidget(window.po_solver)
settle(window, .3)
page = window.po_solver.workspace
runs, table = page.runs, page.runs.table
handed = []
page.use_in_assembly.connect(lambda body: handed.append(body['response']))
try:                                                    # what the main window does with it is not of interest here, and would leave the tab
    page.use_in_assembly.disconnect(window.po_solver.use_in_assembly)
except Exception:
    pass


def error():
    return page.error.text() if page.error.isVisible() else ''


def solve(wait=60):
    before = list(runs.runs)
    page.solve_button.click()
    pause(5, lambda: any(each not in before for each in runs.runs) or error())
    new = [each for each in runs.runs if each not in before]
    if new and wait:
        pause(wait, lambda: not page.job_is_running())
    return new[0] if new else None


def seen():
    """(names plotted, name marked, names drawn, whether Assembly is offered)"""
    app.processEvents()
    marked = runs.current()
    return (sorted(run.name for run in runs.plotted()), marked.name if marked else None,
            sorted({run.name for run, *_ in page.plot.curves()[0]}), page.assembly_button.isEnabled())


def boxes():
    return sorted(run.name for run in runs.runs if table.item(runs.runs.index(run), 0).checkState() == Qt.CheckState.Checked)


def clear():
    while runs.runs:
        runs.select(runs.runs[0]); runs.remove_button.click(); app.processEvents()
    page.output.edit.setText(''); page.output.edit.textEdited.emit('')


def several(count):
    """This many finished runs of the same looks: a plot leaves out those that were not solved at its elevation."""
    clear()
    if Path(page.mesh.path() or 'x').name != 'box.stl':
        browse(page, work / 'box.stl')
    for at in range(count):
        looks(page, '3', '0:350:10', '0'); read(page)
        solve()
    return list(runs.runs)


def press(kind, row, col=1, outside=False):
    place = table.visualItemRect(table.item(row, col))
    where = QPointF(place.center()) + QPointF(-900 if outside else 0, 0)
    target = table.viewport()
    buttons = Qt.MouseButton.NoButton if kind == QEvent.Type.MouseButtonRelease else Qt.MouseButton.LeftButton
    button = Qt.MouseButton.NoButton if kind == QEvent.Type.MouseMove else Qt.MouseButton.LeftButton
    QApplication.sendEvent(target, QMouseEvent(kind, where, QPointF(target.mapToGlobal(where.toPoint())), button, buttons, Qt.KeyboardModifier.NoModifier))
    app.processEvents()


def right_state(want, what):
    """The plot, the boxes, the lines and the button agree with each other and with what is expected: (plotted, marked)."""
    now = seen()
    offered = want[1] is not None and want[1] in want[0]
    ok = now == (sorted(want[0]), want[1], sorted(want[0]), offered) and boxes() == sorted(want[0])
    if offered and ok:
        handed.clear()
        page.assembly_button.click(); app.processEvents()
        ok = [Path(each).stem for each in handed] == [Path(want[1]).stem]
        window.main_tabs.setCurrentWidget(window.po_solver)
    if not ok:
        say(False, f'{what}: plotted, marked, drawn, offered {now}, boxes {boxes()}, handed {handed}; expected {want}')
    return ok


def each():
    found = several(4)
    names, good = [run.name for run in found], 0
    say(seen()[:3] == ([names[3]], names[3], [names[3]]), 'four runs solved: the last one is plotted and marked')
    for title in ('Name', 'Material', 'Looks', 'State'):
        for run in (found[0], found[2], found[1], found[3]):
            mark(page, run, title)
            good += right_state(([run.name], run.name), f'a click on {title} of {run.name}')
    say(good == 16, f'{good} of 16 clicks on the texts plot that run alone')
    mark(page, found[1]); table.setFocus(); app.processEvents()
    steps = [(Qt.Key.Key_Down, 2), (Qt.Key.Key_Down, 3), (Qt.Key.Key_Down, 3), (Qt.Key.Key_Up, 2), (Qt.Key.Key_PageUp, 0), (Qt.Key.Key_PageDown, 3)]
    good = 0
    for key, at in steps:
        QTest.keyClick(table, key)
        good += right_state(([names[at]], names[at]), f'the key {key.name}')
    say(good == len(steps), f'{good} of {len(steps)} arrow and page keys plot the run they go to')
    for key, keys in ((Qt.Key.Key_Home, Qt.KeyboardModifier.ControlModifier), (Qt.Key.Key_End, Qt.KeyboardModifier.ControlModifier), (Qt.Key.Key_Home, Qt.KeyboardModifier.NoModifier),
                      (Qt.Key.Key_Tab, Qt.KeyboardModifier.NoModifier), (Qt.Key.Key_Backtab, Qt.KeyboardModifier.NoModifier), (Qt.Key.Key_B, Qt.KeyboardModifier.NoModifier), (Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)):
        mark(page, found[1]); table.setFocus(); app.processEvents()
        QTest.keyClick(table, key, keys)
        now = seen()
        print(f'      {key.name}{" with Ctrl" if keys != Qt.KeyboardModifier.NoModifier else ""}: plotted {now[0]}, marked {now[1]}, Assembly offered {now[3]}')
        if now[3] and now[1] not in now[2]:
            say(False, 'Assembly is offered a run that is not seen')
    picture('each')


def drag():
    found = several(4)
    names = [run.name for run in found]
    for start, end in ((0, 2), (3, 1)):
        mark(page, found[start])
        press(QEvent.Type.MouseButtonPress, start); press(QEvent.Type.MouseMove, end); press(QEvent.Type.MouseButtonRelease, end)
        now = seen()
        print(f'      pressed on {names[start]}, let go on {names[end]}: plotted {now[0]}, marked {now[1]}, Assembly offered {now[3]}')
        say(not now[3] or now[1] in now[2], 'Assembly is offered only what is seen')
        mark(page, found[end])
        right_state(([names[end]], names[end]), 'a click after it')
    mark(page, found[0])
    press(QEvent.Type.MouseButtonPress, 2); press(QEvent.Type.MouseMove, 2, outside=True); press(QEvent.Type.MouseButtonRelease, 2, outside=True)
    now = seen()
    print(f'      pressed on {names[2]}, let go outside: plotted {now[0]}, marked {now[1]}, Assembly offered {now[3]}')
    say(not now[3] or now[1] in now[2], 'Assembly is offered only what is seen')


def box_():
    found = several(7)
    names = [run.name for run in found]
    mark(page, found[0])
    mark(page, found[2], 'Plot')
    say(right_state(([names[0], names[2]], names[0]), 'the box of another one'), 'the box of another one adds it, and the marked one stays marked')
    mark(page, found[2], 'Plot')
    say(right_state(([names[0]], names[0]), 'its box again'), 'its box again takes it out')
    for at in (1, 2, 3, 4):
        mark(page, found[at], 'Plot')
    say(right_state((names[:5], names[0]), 'five plotted'), 'five runs in the plot')
    mark(page, found[5], 'Plot')
    now = seen()
    say(len(now[0]) == 5 and names[5] in now[0] and now[1] == names[5] and now[2] == now[0], f'a sixth one: plotted {now[0]}, marked {now[1]}')
    picture('box')
    mark(page, found[6]); table.setFocus()
    table.setCurrentCell(6, 0); QTest.keyClick(table, Qt.Key.Key_Space)
    now = seen()
    print(f'      the space bar on the box of the only one in the plot: plotted {now[0]}, marked {now[1]}, offered {now[3]}')
    say(not now[3], 'nothing in the plot, nothing for Assembly')
    QTest.keyClick(table, Qt.Key.Key_Space)
    right_state(([names[6]], names[6]), 'the space bar again')


class Model:
    """What the submission says, in my own words."""
    def __init__(self):
        self.names, self.plotted, self.marked = [], [], None          # plotted: in the order in which they came into the plot

    def alone(self, name):
        self.plotted = [name]

    def follow(self):                                                 # the marked run left the plot
        if self.plotted and self.marked is not None and self.marked not in self.plotted:
            self.marked = self.plotted[-1]


def random_(count):
    chance = random.Random(int(os.environ.get('SEED', '1')))
    several(3)
    model = Model()
    model.names = [run.name for run in runs.runs]; model.plotted = [model.names[-1]]; model.marked = model.names[-1]
    kept, done, good, number_ = [run.path for run in runs.runs], [], 0, 0
    for turn in range(count):
        by = {run.name: run for run in runs.runs}
        what = chance.choice(['click'] * 6 + ['box'] * 6 + ['key'] * 3 + ['solve', 'remove', 'remove', 'open', 'only marked again', 'theme', 'sort'])
        if what in ('click', 'only marked again') and model.names:
            name = model.marked if what != 'click' and model.marked else chance.choice(model.names)
            title = chance.choice(['Name', 'Material', 'Looks', 'State'])
            mark(page, by[name], title)
            model.marked = name; model.alone(name)
            what = f'click on {title} of {name}'
        elif what == 'box' and model.names:
            name = chance.choice(model.names)
            mark(page, by[name], 'Plot')                              # its box alone does not mark a run
            if name in model.plotted:
                model.plotted.remove(name)
            else:
                if len(model.plotted) == 5:
                    model.plotted.pop(0)
                model.plotted.append(name)
            model.follow()
            what = f'box of {name}'
        elif what == 'key' and model.names and model.marked:
            table.setFocus(); app.processEvents()
            key = chance.choice([Qt.Key.Key_Up, Qt.Key.Key_Down])
            QTest.keyClick(table, key)
            at = model.names.index(model.marked) + (1 if key == Qt.Key.Key_Down else -1)
            model.marked = model.names[min(max(at, 0), len(model.names) - 1)]
            model.alone(model.marked)
            what = f'{key.name}'
        elif what == 'solve' and len(model.names) < 9:
            number_ += 1
            page.output.edit.setText(f'more_{number_}'); page.output.edit.textEdited.emit(f'more_{number_}')
            looks(page, '3', '0:350:10', '0'); read(page)
            marked_before = model.marked
            run = solve()
            if run is None or run.state != 'Done':
                say(False, f'step {turn}: not solved: {error()}'); break
            model.names.append(run.name); model.alone(run.name); model.marked = run.name if marked_before is None else marked_before
            model.follow()
            kept.append(run.path)
            what = f'solved {run.name}'
        elif what == 'remove' and model.names and model.marked:
            name, at, was = model.marked, model.names.index(model.marked), model.marked in model.plotted
            runs.remove_button.click(); app.processEvents()
            model.names.remove(name)
            if was:
                model.plotted.remove(name)
            model.marked = model.names[min(at, len(model.names) - 1)] if model.names else None
            model.follow()
            if was and not model.plotted and model.marked:
                model.alone(model.marked)
            what = f'removed {name}'
        elif what == 'open':
            gone = [each for each in dict.fromkeys(kept) if Path(each).name.removesuffix('.grim') not in {name.removesuffix('.grim') for name in model.names}]
            if gone and len(model.names) < 9:
                file = chance.choice(gone)
                open_results(page, file); pause(5, lambda: any(run.path == file for run in runs.runs)); app.processEvents()
                run = next(each for each in runs.runs if each.path == file)
                model.names.append(run.name); model.marked = run.name
                model.plotted = model.plotted[-4:] + [run.name]       # an opened one joins the plot, as before
                what = f'opened {run.name}'
        elif what == 'theme':
            window._apply_application_palette(chance.choice(['Dark', 'Windows Classic', 'Colorful', 'Neutral Dark']), persist=False)
        done.append(what)
        if right_state((model.plotted, model.marked), f'step {turn}, {what}, after {done[-4:-1]}'):
            good += 1
        else:                                                         # go on from what GRIM shows
            model.names = [run.name for run in runs.runs]
            model.plotted = [run.name for run in sorted(runs.plotted(), key=lambda run: run.plotted_at)]
            model.marked = runs.current().name if runs.current() else None
    say(good == count, f'{good} of {count} random steps end as the submission says ({len(set(done))} different ones)')
    window._apply_application_palette('Dark', persist=False)
    picture('random')


def going():
    """Clicks while a run goes on: a slow one, and two that wait."""
    found = several(3)
    names = [run.name for run in found]
    mark(page, found[1]); mark(page, found[0], 'Plot')
    looks(page, '1:18:.25', '0:359.5:.5', '0:80:1'); read(page)
    slow = solve(0)
    looks(page, '4', '0:350:10', '1'); read(page)
    waits = solve(0)
    looks(page, '5', '0:350:10', '1'); read(page)
    last = solve(0)
    say(slow.state == 'Running' and waits.state == last.state == 'Waiting', f'one goes on, two wait: {[run.state for run in runs.runs]}')
    before = [names[0], names[1]]
    for run in (slow, waits, last):
        for title in ('Name', 'State', 'Plot'):
            mark(page, run, title)
            now = seen()
            if title == 'Plot':
                say(now[0] == before and not (now[3] and now[1] not in now[0]), f'a click on the box of a run that is {run.state}: plotted {now[0]}, marked {now[1]}')
            else:
                right_state((before, run.name), f'a click on {title} of a run that is {run.state}')
    picture('going')
    mark(page, last); runs.remove_button.click(); app.processEvents()
    say(seen()[0] == before and last not in runs.runs, f'one that waits is canceled: plotted {seen()[0]}, marked {seen()[1]}')
    mark(page, found[2]); mark(page, slow)
    began = time.perf_counter()
    runs.remove_button.click()
    pause(60, lambda: slow not in runs.runs)
    print(f'      the slow one is canceled after {time.perf_counter() - began:.1f} s: plotted {seen()[0]}, marked {seen()[1]}, {[run.state for run in runs.runs]}')
    say(slow not in runs.runs, 'it is off the list')
    pause(60, lambda: not page.job_is_running())
    now = seen()
    say(now[0] == [waits.name] and now[1] == waits.name and now[3], f'the next one is solved, plotted and offered: {now}')


ALL = dict(each=each, drag=drag, box=box_, going=going)
for part in sys.argv[1:] or ['each', 'drag', 'box', 'random=60', 'going']:
    began = time.perf_counter()
    try:
        random_(int(part[7:])) if part.startswith('random=') else ALL[part]()
    except Exception:
        wrong += 1
        print('WRONG', part, traceback.format_exc()[-1800:], flush=True)
    print(f'--- {part}: {time.perf_counter() - began:.0f} s', flush=True)
if told:
    print('      questions and messages:', len(told), set(told))
print(f'=== {wrong} WRONG', flush=True)
sys.stdout.flush()
os._exit(bool(wrong))
