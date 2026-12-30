"""polar_scale.py CHECKOUT : does a polar curve in the Plotting tab stand at its own level after the scale has been changed?
A sweep of -25 dBsm all around with one peak of 0 and one dip to -40 dBsm. The curve should stand where the scale has -25 dBsm. Changed by typing the smallest and largest level, by the wheel, by Fit, and by plotting again.
Printed: the level at which the curve's ink stands on the drawn scale; right is -25.
MEND=1 in the environment: the same with a trial remedy (Matplotlib told to work the curve out again after each change of the scale)."""
import os
import sys

sys.dont_write_bytecode = True
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
tree = sys.argv[1]
sys.path[:0] = [tree, tree + '/tools/GHOST', tree + '/GRIM_Backend/tests']
import numpy as np                                                       # noqa: E402
import matplotlib                                                        # noqa: E402
from GRIM_Backend.tests import test_plot_window as T                     # noqa: E402
from GRIM_Backend.datasets.grid import RcsGrid                           # noqa: E402


class One(T.WindowTestCase):
    def runTest(self):
        pass


one = One()
One.setUpClass()
one.setUp()
W = one.window
W.btn_auto_plot.setChecked('auto' in sys.argv)
az = np.arange(-180., 180., 2.)
level = np.where(abs(az + 90) < 1, -40., np.where(abs(az - 180) % 360 < 1, 0., -25.))
one.add(RcsGrid(az, [0.], [8.], ['VV'], rcs_power=10 ** (level[:, None, None, None] / 10), units=dict(azimuth='deg', elevation='deg', frequency='GHz')), 'ring')
one.select(0)
for box in (W.list_pol, W.list_elev, W.list_freq, W.list_az):
    box.selectAll()
one.settle()


def stands_at():
    """The level on the drawn scale at which the ink of the curve stands, 30 to 60 degrees below the horizontal on the right (free of legend and labels)."""
    ax = W.plot_ax
    line = max(ax.lines, key=lambda l: len(l.get_xdata()))
    canvas = W.plot_canvas
    canvas.draw()
    a = np.asarray(canvas.buffer_rgba())[..., :3].astype(int)
    line.set_visible(False)
    canvas.draw()
    b = np.asarray(canvas.buffer_rgba())[..., :3].astype(int)
    line.set_visible(True)
    canvas.draw()
    i, j = np.nonzero(abs(a - b).max(axis=2) > 30)
    box = ax.bbox
    x, y = j + .5 - (box.x0 + box.width / 2), (a.shape[0] - i - .5) - (box.y0 + box.height / 2)
    turn = np.degrees(np.arctan2(y, x))
    there = (turn < -30) & (turn > -60)
    if not there.any():
        return None, ax.get_ylim()
    low, high = ax.get_ylim()
    return low + (high - low) * np.median(np.hypot(x, y)[there]) / (box.width / 2), (low, high)


def say(what):
    at, limits = stands_at()
    if os.environ.get('SHOW'):
        W.plot_figure.savefig(os.environ['SHOW'] + '_' + what.replace(' ', '_').replace(':', '') + '.png', dpi=110)
    print(f'{what:52s} scale {limits[0]:7.2f} to {limits[1]:6.2f}: the curve stands at {"no ink there" if at is None else format(at, "6.2f") + " dBsm"}', flush=True)


print('Matplotlib', matplotlib.__version__)
one.click('azimuth_polar')
one.settle()
assert W.plot_ax.name == 'polar'
say('as plotted')
if os.environ.get('MEND'):
    W.plot_ax.callbacks.connect('ylim_changed', lambda ax: ax.transProjection.invalidate())
W.spin_plot_ymin.setValue(-30.)
one.settle()
say('smallest level typed: -30')
W.spin_plot_ymax.setValue(10.)
one.settle()
say('largest level typed: 10')
W.spin_plot_ymin.setValue(-60.)
one.settle()
say('smallest level typed: -60')
one.click('azimuth_polar')
one.settle()
say('plotted again')
if os.environ.get('MEND'):
    W.plot_ax.callbacks.connect('ylim_changed', lambda ax: ax.transProjection.invalidate())
W.spin_plot_ymin.setValue(-30.)
one.settle()
say('smallest level typed again: -30')
W.resize(W.width() + 60, W.height() + 40)
one.settle()
say('window made larger')
sys.stdout.flush()
os._exit(0)
