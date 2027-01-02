"""odd_entries.py CHECKOUT [away]: entries on the way to right ones, such as the 0 of 0.5 GHz, with each method of the PO Solver tab.

Without "away": which of them raise an error in the tab. With "away": 0 is typed with Full wave checked, then another window is used
and GRIM again, as a user does who looks something up. With Python 3.11, PySide6 6.11.1 then ends the program without a message.
"""
import collections
import os
import sys
import time

tree = os.path.abspath(sys.argv[1])
sys.path[:0] = [tree, os.path.join(tree, 'tools', 'GHOST')]
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')

from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication, QLineEdit, QTabWidget, QWidget

app, told = QApplication([]), []
sys.excepthook = lambda kind, value, trace: told.append(f'{kind.__name__}: {value}')
from GRIM_Backend.po.tab import PoSolverTab

tabs, tab = QTabWidget(), PoSolverTab()
tabs.addTab(tab, 'PO Solver')
tabs.addTab(QWidget(), 'Other')
tabs.resize(1300, 900)
tabs.show()
tab.ensure_loaded()
page = tab.workspace
sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'checks'))
from po_method import with_boxes
with_boxes(page)             # the "Method" list, since UPD-283


def until(what, most=90.):
    end = time.time() + most
    while time.time() < end and not what():
        app.processEvents()
        time.sleep(.01)


def rest(seconds=.3):
    until(lambda: False, seconds)


def tried():
    survey = page._survey
    return survey is not None and not page._reading() and not survey.running() and not page._look.isActive()


def noted(call, *args):
    """Calls GRIM as Qt does: an error is noted, and the program goes on."""
    try:
        return call(*args)
    except Exception as error:
        told.append(f'{type(error).__name__}: {error}')


def field(axis):
    return next(one for one in page.axes[axis].findChildren(QLineEdit) if one.isVisible())


page.mesh._choose(os.path.join(tree, 'GRIM_Backend', 'po', 'example', 'rocket.exo'))
page._choose_units('inches')
until(tried)
page.axes['frequencies_ghz'].mode.setCurrentIndex(0)
field('frequencies_ghz').setText('1')
page.full_wave.setChecked(True)
until(lambda: tried() and page.run_time.text().startswith('Takes'))
print(f'Python {sys.version.split()[0]}: {page.run_time.text()}', flush=True)

if 'away' in sys.argv[2:]:
    field('frequencies_ghz').setText('0')
    rest()
    print(f'0 is typed: {len(told)} errors on the console {sorted(set(told))}', flush=True)
    noted(app.sendEvent, page, QEvent(QEvent.Type.WindowActivate))
    rest()
    print('GRIM is used again: still there', flush=True)
    tabs.setCurrentIndex(1)
    app.processEvents()
    noted(tabs.setCurrentIndex, 0)
    rest()
    print('another tab and back: still there', flush=True)
    os._exit(0)

wrong = 0
for method in ('Full wave', 'PO', 'PO with the round body'):
    page.round_body.setChecked(False)
    page.full_wave.setChecked(method == 'Full wave')
    page.round_body.setChecked(method == 'PO with the round body')
    for axis, texts in (('frequencies_ghz', ('0', '0.5', '-1', '-1, 2', '0, 1', '1e-300', '1e-30', '1e200', '1e300', 'nan', 'inf', '1e9', '1, 1', '')),
                        ('azimuths_deg', ('', '1e300', '-1e300', '0, 1e-300', '400')), ('elevations_deg', ('', '91', '-91', '1e300'))):
        page.axes[axis].mode.setCurrentIndex(0)
        before = field(axis).text()
        for text in texts:
            told.clear()
            field(axis).setText(text)
            noted(page._look_at_files)
            rest(.05)
            if told:
                wrong += 1
                print(f'   {method}, {axis} {text!r}: ' + ', '.join(f'{n}x {what}' for what, n in collections.Counter(told).items()), flush=True)
        field(axis).setText('1' if axis == 'frequencies_ghz' else '0')
    told.clear()
print(f'{wrong} entries raise an error')
os._exit(0)
