"""polar_ways.py CHECKOUT [mend]: every way in which the scale of a polar plot changes in the Plotting tab after the plot was drawn. Do the curves stand at their own levels?
Rings of constant level with one dip, so that the smallest level of the scale is known. For each way: the level at which each curve stands on the drawn scale, and its true level.
mend: the same with a trial remedy: when the scale of polar axes changes, every curve on them is worked out again."""
import os
import sys

sys.dont_write_bytecode = True
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
tree = sys.argv[1]
sys.path[:0] = [tree, tree + '/tools/GHOST', tree + '/GRIM_Backend/tests']
import numpy as np                                                       # noqa: E402
from matplotlib.backend_bases import MouseEvent                          # noqa: E402
from GRIM_Backend.tests import test_plot_window as T                     # noqa: E402
from GRIM_Backend.datasets.grid import RcsGrid                           # noqa: E402
from GRIM_Backend.ui.app import GrimCutWindow                            # noqa: E402

if 'mend' in sys.argv:
    # Matplotlib keeps the bent curve of a line and works it out again only if its data change, not if the smallest radius does.
    from matplotlib.projections.polar import PolarAxes
    before = PolarAxes.set_ylim

    def set_ylim(self, *a, **k):
        old = self.get_ylim()
        out = before(self, *a, **k)
        if self.get_ylim() != old:
            for line in self.lines:
                line.recache(always=True)
        return out
    PolarAxes.set_ylim = set_ylim


class One(T.WindowTestCase):
    def runTest(self):
        pass


one = One()
One.setUpClass()
one.setUp()
W = one.window
az = np.arange(-180., 180., 2.)


def ring(name, level, dip):
    levels = np.where(abs(az + 90) < 1, dip, level)
    one.add(RcsGrid(az, [0.], [8.], ['VV'], rcs_power=10 ** (levels[:, None, None, None] / 10), units=dict(azimuth='deg', elevation='deg', frequency='GHz')), name)


def picture():
    W.plot_canvas.draw()
    return np.asarray(W.plot_canvas.buffer_rgba())[..., :3].astype(int)


def told(what):
    ax = W.plot_ax
    low, high = ax.get_ylim()
    parts = []
    lines = [line for line in ax.lines if len(line.get_xdata()) > 100]
    for line in lines:
        a = picture()
        line.set_visible(False)
        b = picture()
        line.set_visible(True)
        i, j = np.nonzero(abs(a - b).max(axis=2) > 30)
        box = ax.bbox
        x, y = j + .5 - (box.x0 + box.width / 2), (a.shape[0] - i - .5) - (box.y0 + box.height / 2)
        turn = np.degrees(np.arctan2(y, x))
        there = (turn < -30) & (turn > -60)
        true = float(np.median(line.get_ydata()))
        at = low + (high - low) * np.median(np.hypot(x, y)[there]) / (box.width / 2) if there.any() else np.nan
        if not low <= true <= high:
            parts.append(f'{str(line.get_label()).split(" |")[0]} {true:6.1f} lies outside the scale')
            continue
        parts.append(f'{str(line.get_label()).split(" |")[0]} {true:6.1f} stands at {at:6.1f}{"" if abs(at - true) < .015 * (high - low) else "  WRONG by %.1f dB" % (at - true)}')
    picture()
    print(f'{what:44s} scale {low:6.1f} to {high:5.1f}: ' + '; '.join(parts), flush=True)


def plotted():
    W.btn_auto_plot.setChecked(False)
    for box in (W.list_pol, W.list_elev, W.list_freq, W.list_az):
        box.selectAll()
    one.settle()
    one.click('azimuth_polar')
    one.settle()


def wheel(step, times=1):
    ax = W.plot_ax
    x, y = ax.transAxes.transform((.62, .5))
    for _ in range(times):
        W.plot_canvas.callbacks.process('scroll_event', MouseEvent('scroll_event', W.plot_canvas, x, y, step=step))
    one.settle()


ring('A', -25., -40.)
ring('B', -12., -65.)
one.select(0)
plotted()
told('A plotted')
W.spin_plot_ymin.setValue(-30.)
one.settle()
told('smallest level typed: -30')
W._fit_y()
one.settle()
told('Fit Y')
plotted()
told('A plotted again')
wheel(1, 2)
told('mouse wheel, two steps in')
wheel(-1, 3)
told('mouse wheel, three steps out')
plotted()
told('A plotted again')
W.btn_hold.setChecked(True)
one.select(1)
plotted()
told('Hold, then B plotted')
W._fit_y()
one.settle()
told('Fit Y')
W.btn_hold.setChecked(False)
one.select(0, 1)
plotted()
told('A and B plotted together')
W.spin_plot_ymin.setValue(-30.)
one.settle()
told('smallest level typed: -30')
one.click('azimuth_rect')
one.settle()
one.click('azimuth_polar')
one.settle()
told('rectangular plot, then polar again')
sys.stdout.flush()
os._exit(0)
