"""more_entries.py CHECKOUT [coated]: numbers from 1e-320 to 1e308, lists and ranges, typed into each entry of the PO Solver tab with each
method, as on the way to others. After each one GRIM's window is activated, as when somebody comes back from another program.

Prints each entry that raises an error, and what the tab says for a few of them.
"""
import collections
import math
import os
import sys
import time

tree = os.path.abspath(sys.argv[1])
sys.path[:0] = [tree, os.path.join(tree, 'tools', 'GHOST')]
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')

from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication, QLineEdit

app, told = QApplication([]), []
sys.excepthook = lambda kind, value, trace: told.append(f'{kind.__name__}: {value}')
from GRIM_Backend.po.tab import PoSolverTab

tab = PoSolverTab()
tab.resize(1300, 900)
tab.show()
tab.ensure_loaded()
page = tab.workspace
sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'checks'))
from po_method import with_boxes
with_boxes(page)             # the "Method" list, since UPD-283


def until(what, most=90.):
    end = time.time() + most
    while time.time() < end and not what():
        app.processEvents()
        time.sleep(.005)


def tried():
    survey = page._survey
    return survey is not None and not page._reading() and not survey.running() and not page._look.isActive()


def fields(axis):
    return [one for one in page.axes[axis].findChildren(QLineEdit) if one.isVisible()]


def typed(axis, text):
    """Types a list, or start:stop:step into the three boxes of a range, and comes back to the window."""
    parts = text.split(':')
    page.axes[axis].mode.setCurrentIndex(int(len(parts) == 3))
    for box, part in zip(fields(axis), parts):
        box.setText(part)
    for _ in range(3):
        app.processEvents()
    try:
        app.sendEvent(page, QEvent(QEvent.Type.WindowActivate))
    except Exception as error:
        told.append(f'{type(error).__name__}: {error} (in event)')
    for _ in range(3):
        app.processEvents()
    return page.run_time.text(), page.mesh_hint.text()


page.mesh._choose(os.path.join(tree, 'GRIM_Backend', 'po', 'example', 'rocket.exo'))
page._choose_units('inches')
until(tried)
typed('frequencies_ghz', '1')
page.full_wave.setChecked(True)
until(lambda: tried() and page.run_time.text().startswith('Takes'))
if 'coated' in sys.argv[2:]:
    page.materials.coat(list(page.materials.lines()), os.path.join(tree, 'GRIM_Backend', 'po', 'example', 'dielectric_100mil.csv'))
    until(lambda: tried() and page.run_time.text().startswith('Takes'))
print(f'Python {sys.version.split()[0]}: {page.run_time.text()}', flush=True)

powers = [f'1e{k}' for k in range(-323, 309, 9)] + ['1e308', '1.7e308', '5e-324']
frequencies = ['0', '-0', '0.0', '-1', '-1, 2', '0, 1', '0,', '0.', '.', '1,', '1 2', '1e', 'nan', 'inf', '-inf', '1, 1', ''] + powers + [
    f'1, {one}' for one in powers[::4]] + ['0:3:1', '1:0:1', '-1:3:.5', '0:0:1', '1:1:1', '1:2:0', '1:2:-.1', '1:2:1e-9', '-1e308:1e308:1e307', '-1e308:1e308:1e300',
                                         '0:1e308:1e308', '1e-300:2e-300:1e-301', '1:2:1e308', '::', '1::', '0:2:', '1:2:1e-320']
angles = ['', '0', '-0', '400', '91', '-91', '1e300', '-1e300', '0, 1e-300', '1e16, 1e17', '1e30', '-1e30, 1e30', '0:360:.001', '0:360:.004', '-1e308:1e308:1e307', '1e20:2e20:1e19', '0:1e-300:1e-301', 'nan']
wrong = checked = 0
for method in ('Full wave', 'PO', 'PO with the round body'):
    page.round_body.setChecked(False)
    page.full_wave.setChecked(method == 'Full wave')
    page.round_body.setChecked(method == 'PO with the round body')
    until(tried)
    for axis, texts in (('frequencies_ghz', frequencies), ('azimuths_deg', angles), ('elevations_deg', angles)):
        for text in texts:
            told.clear()
            says = typed(axis, text)
            checked += 1
            if told:
                wrong += 1
                print(f'   {method}, {axis} {text!r}: ' + ', '.join(f'{n}x {what}' for what, n in collections.Counter(told).items()), flush=True)
            if method != 'PO with the round body' and axis == 'frequencies_ghz' and text in ('0', '0:3:1', '1e-300', '1e99', '1e-12', '1e180', '1e10') or 'inf' in says[0] or 'nan' in says[0]:
                print(f'   [{method}, {text}: {says[0]!r}, {says[1]!r}]', flush=True)
        typed(axis, '1' if axis == 'frequencies_ghz' else '0')
        until(tried, 5.)
print(f'{wrong} of {checked} entries raise an error; at the end: {page.run_time.text()}')
os._exit(0)
