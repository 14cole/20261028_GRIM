"""polar_marks.py CHECKOUT: markers, Measure's peaks, the readout at the mouse and a selected curve on a polar plot whose smallest level was typed in afterward.
The marked place on the screen is compared with the level of the sample that it names."""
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
az = np.arange(-180., 180., 1.)
db = -30 + 25 * np.exp(-((az - 40) / 6.) ** 2) + 18 * np.exp(-((az + 75) / 6.) ** 2)
one.add(RcsGrid(az, [0.], [10.], ['VV'], rcs_power=10 ** (db / 10)[:, None, None, None], units=dict(azimuth='deg', elevation='deg', frequency='GHz')), 'A')
W.btn_auto_plot.setChecked(False); one.select(0)
for box in (W.list_pol, W.list_elev, W.list_freq, W.list_az): box.selectAll()
one.settle(); one.click('azimuth_polar'); one.settle(); assert W.plot_ax.name == 'polar'
W.spin_plot_ymin.setValue(-40.); W.spin_plot_ymax.setValue(0.); one.settle(); W.plot_canvas.draw()
line = [l for l in W.plot_ax.lines if len(l.get_xdata()) > 100][0]
def where(level, theta):
    """Pixel of a level, from the axes' own scale and not through the curve's transform."""
    low, high = W.plot_ax.get_ylim(); c = W.plot_ax.transAxes.transform((.5, .5)); r = W.plot_ax.transAxes.transform((1., .5))[0] - c[0]
    a = theta * W.plot_ax.get_theta_direction() + W.plot_ax.get_theta_offset(); return c + r * max(level - low, 0) / (high - low) * np.array([np.cos(a), np.sin(a)])
def look(text):
    W.plot_canvas.draw(); low, high = W.plot_ax.get_ylim(); out = []
    for i in (int(np.argmin(abs(az - 40))), int(np.argmin(abs(az + 75))), int(np.argmin(abs(az - 150)))):
        x, y = line.get_xdata()[i], line.get_ydata()[i]
        path = line.get_transform().transform_path(line.get_path())                         # as Matplotlib draws it
        kept = line._transformed_path.get_fully_transformed_path().vertices[i] if line._transformed_path is not None else np.full(2, np.nan)
        out.append(f'{y:6.1f} dBsm off by {np.hypot(*(kept - where(y, x))):6.1f} pixels')
    marks = []
    for m in W._plot_marker_list():
        p = W._marker_point(m); marks.append(p)
    print(f'{text:34s} scale {low:6.1f} to {high:5.1f}: the curve at ' + ', '.join(out), flush=True)
    return marks
look('as plotted')
for i in (int(np.argmin(abs(az - 40))), int(np.argmin(abs(az + 75))), int(np.argmin(abs(az - 150)))): W._add_plot_marker(line, i)
one.settle(); W.plot_canvas.draw(); print('markers', len(W._plot_marker_list()), [tuple(np.round(np.asarray(W._marker_point(m), float), 3)) for m in W._plot_marker_list()])
W.spin_plot_ymin.setValue(-20.); one.settle(); look('smallest level typed: -20')
W.plot_figure.savefig(sys.argv[2] if len(sys.argv) > 2 else os.devnull, dpi=100, format='png')
W._plot_controls_by_tab['plotting']['measure'].click(); one.settle(); p = W.inline_analysis; p._mark_measurement('peak'); one.settle(); W.plot_canvas.draw(); print('Measure:', p.summary.text()[:150] if hasattr(p.summary, 'text') else p.summary)
W.plot_figure.savefig((sys.argv[2] + '_measure.png') if len(sys.argv) > 2 else os.devnull, dpi=100, format='png')
sys.stdout.flush(); os._exit(0)
