"""UPD-161 to 163 in pictures: the example rocket with five coatings, its list of runs beside the shape, at the sizes of common screens and in each theme.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-162/rocket_runs.py      PICTURES=folder

Says what of the list and of the plot's legend can't be read whole.
"""
import faulthandler
import os
import sys
import time
import traceback
from pathlib import Path

faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 240)), exit=True)
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-073'), str(HERE.parent / 'UPD-063'), str(HERE.parent / 'UPD-024_to_028')]
from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QMessageBox, QToolTip
from by_hand import coat, looks
from hand import browse, column, mark, pause, read, set_box
from window import app, open_window, settle, work

for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
sys.excepthook = lambda kind, value, trace: print('WRONG', ''.join(traceback.format_exception(kind, value, trace)[-4:]), flush=True)
SHOTS = Path(os.environ['PICTURES'])
SHOTS.mkdir(parents=True, exist_ok=True)
EXAMPLE = Path(os.environ['TREE']) / 'GRIM_Backend/po/example'
for name in ('rocket.exo', 'magnetic_100mil.csv', 'dielectric_100mil.csv'):
    (work / name).write_bytes((EXAMPLE / name).read_bytes())
window = open_window(1550, 900)
settle(window, .3)
window.main_tabs.setCurrentWidget(window.po_solver)
settle(window, .3)
page = window.po_solver.workspace
browse(page, work / 'rocket.exo')
pause(20, lambda: len(page.materials.lines()) > 1)
blocks = list(page.materials.lines())
print('blocks', blocks)
M, D = str(work / 'magnetic_100mil.csv'), str(work / 'dielectric_100mil.csv')
SKINS = [{}, {'nose': M}, {'nose': M, 'fins': D}, {block: M for block in blocks}, {blocks[0]: D, blocks[-1]: D}]


def solve(wait=90):
    before = list(page.runs.runs)
    page.solve_button.click()
    pause(5, lambda: len(page.runs.runs) > len(before) or page.error.isVisible())
    if page.error.isVisible():
        print('WRONG refused:', page.error.text())
    if wait:
        pause(wait, lambda: not page.job_is_running())


for at, skin in enumerate(SKINS):
    for line, block in enumerate(blocks):
        coat(page, skin.get(block, ''), line)
    looks(page, '10', '0:355:5', '0, 10' if at != 1 else '0')
    read(page)
    solve()
found = list(page.runs.runs)


def say_what_fits(where):
    table = page.runs.table
    table.scrollToTop()
    widths = [table.columnWidth(at) for at in range(table.columnCount())]
    cut = {table.horizontalHeaderItem(at).text(): sum(table.sizeHintForIndex(table.model().index(row, at)).width() > widths[at] for row in range(table.rowCount())) for at in range(1, table.columnCount())}
    fit = table.viewport().height() // max(table.rowHeight(0), 1)
    print(f'{where}: list {page.runs.width()} px, columns {widths}, texts cut of {table.rowCount()}: {cut}, {fit} rows fit')


for size in ((1550, 900), (1366, 700), (1280, 650), (1920, 1010)):
    window.resize(*size); settle(window, .2)
    mark(page, found[2]); settle(window, .1)
    say_what_fits(f'{window.width()} x {window.height()}')
    window.grab().save(str(SHOTS / f'one_{size[0]}.png'))
    for run in found:
        set_box(page, run)
    settle(window, .3)
    window.grab().save(str(SHOTS / f'five_{size[0]}.png'))
window.resize(1550, 900); settle(window, .2)
# one that goes on, one that waits and one that failed
looks(page, '8:12:.25', '0:359:1', '0:30:1'); read(page); solve(0)
looks(page, '9', '0:180:2', '0'); read(page); solve(0)
pause(2, lambda: page.runs.runs[-2].percent > 0)
print('states', [run.state for run in page.runs.runs])
window.grab().save(str(SHOTS / 'going.png'))
for theme in ('Windows Classic', 'Colorful', 'Neutral Dark'):
    window._apply_application_palette(theme, persist=False); settle(window, .3)
    window.grab().save(str(SHOTS / f'theme_{theme.split()[0]}.png'))
window._apply_application_palette('Dark', persist=False)
for run in found[1:3] + page.runs.runs[-2:]:
    print('under the pointer:', page.runs.table.item(page.runs.runs.index(run), 1).toolTip())
mark(page, page.runs.runs[-1]); page.runs.remove_button.click(); app.processEvents()
page.request_cancel() if hasattr(page, 'request_cancel') else None
pause(60, lambda: not page.job_is_running())
print('left', len(page.runs.runs))
sys.stdout.flush()
os._exit(0)
