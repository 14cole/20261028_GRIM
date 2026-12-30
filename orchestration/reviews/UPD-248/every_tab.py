"""every_tab.py CHECKOUT: plot datasets with dollar signs in their names, open every tab of GRIM, draw all figures, and tell which texts would still be read as formulas. Tick labels may: Matplotlib writes powers of ten that way."""
import gc
import logging
import os
import sys

sys.dont_write_bytecode = True
TREE = sys.argv[1]
sys.path[:0] = [TREE, TREE + '/tools/GHOST']
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
logging.getLogger('matplotlib').setLevel(logging.ERROR)
import matplotlib
import numpy as np
from matplotlib.axis import Tick
from matplotlib.figure import Figure
from matplotlib.text import Text

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.tests import test_plot_window as W

NAMES = 'cost $5 to $6_x', 'run $A__B$', r'back\$lash $', 'plain'


class One(W.WindowTestCase):
    def runTest(self):
        pass


one = One()
One.setUpClass()
one.setUp()
window, failed = one.window, []


def look(where):
    """Draw every figure there is, and look at every text in it."""
    one.settle()
    ticks = {id(label) for tick in gc.get_objects() if isinstance(tick, Tick) for label in (tick.label1, tick.label2)}
    figures = [each for each in gc.get_objects() if isinstance(each, Figure)]
    texts = [(each, figure) for figure in figures for each in figure.findobj(Text)]
    read = {each.get_text() for each, _figure in texts if each.get_parse_math() and id(each) not in ticks and '$' in each.get_text().replace(r'\$', '')}
    named = {each.get_text() for each, _figure in texts if '$' in each.get_text() and id(each) not in ticks}
    for figure in figures:
        try:
            figure.canvas.draw()
        except Exception as error:                      # what a person would see as an empty plot
            failed.append((where, type(error).__name__, str(error).splitlines()[-1][:80]))
    print(f'{where}: {len(figures)} figures, {len(texts)} texts, {len(named)} with a dollar sign, read as formulas: {sorted(read)[:3]}')
    sys.stdout.flush()


az, fr = np.arange(0., 360., 5.), np.linspace(9., 10., 11)
for name in NAMES:
    one.add(RcsGrid(az, [0.], fr, ['VV', 'HH'], (3 + np.cos(np.deg2rad(4 * az)))[:, None, None, None] * np.ones((1, 1, 11, 2)) * (1 + 0j)), name)
one.select(0, 1, 2, 3)
for kind in ('azimuth_rect', 'azimuth_polar', 'waterfall', 'compare', 'delta_map'):
    try:
        one.click(kind)
    except Exception as error:
        print('  ', kind, 'was not drawn:', type(error).__name__, str(error)[:100].replace('\n', ' '))
    look(kind)

for index in range(1, window.main_tabs.count()):
    window.main_tabs.setCurrentIndex(index)
    look(window.main_tabs.tabText(index))
print('text.parse_math after all tabs:', matplotlib.rcParams['text.parse_math'])
print('figures that could not be drawn:', failed)
sys.stdout.flush()
os._exit(bool(failed))
