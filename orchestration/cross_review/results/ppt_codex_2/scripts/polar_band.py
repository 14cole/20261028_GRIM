"""polar_band.py CHECKOUT OUT.png: percentile band and four curves of a rocket-like sweep on a polar plot, smallest level typed into the middle of the band."""
import os, sys
sys.dont_write_bytecode = True
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
tree = sys.argv[1]; sys.path[:0] = [tree, tree + '/tools/GHOST', tree + '/GRIM_Backend/tests']
import numpy as np
from GRIM_Backend.tests import test_plot_window as T
from GRIM_Backend.datasets.grid import RcsGrid
class One(T.WindowTestCase):
    def runTest(self): pass
one = One(); One.setUpClass(); one.setUp(); W = one.window; one.use_normal_letters()
az = np.arange(-180., 180., 1.); rng = np.random.default_rng(3); f = np.linspace(8., 9., 21)
a = np.radians(az)[:, None]
x = rng.uniform(-1.5, 1.5, 12); y = rng.uniform(-.3, .3, 12); s = rng.uniform(.05, .6, 12)
field = sum(q * np.exp(2j * 2 * np.pi * f / .2998 * (p * np.cos(a) + r * np.sin(a))) for p, r, q in zip(x, y, s)) + 6 * np.exp(-((abs(np.degrees(a)) - 90) / 2.) ** 2)
one.add(RcsGrid(az, [0.], f, ['VV'], rcs_power=abs(field[:, None, :, None]) ** 2, units=dict(azimuth='deg', elevation='deg', frequency='GHz')), 'rocket')
W.btn_auto_plot.setChecked(False); one.select(0)
for box in (W.list_pol, W.list_elev, W.list_freq, W.list_az): box.selectAll()
W.btn_pbp.setChecked(True); one.settle(); one.click('azimuth_polar'); one.settle()
W.spin_plot_ymin.setValue(-10.); W.spin_plot_ymax.setValue(20.); one.settle(); W.plot_canvas.draw()
print(W.plot_ax.name, W.plot_ax.get_ylim(), len(W.plot_ax.collections), len(W.plot_ax.lines))
W.plot_figure.savefig(sys.argv[2], dpi=100); sys.stdout.flush(); os._exit(0)
