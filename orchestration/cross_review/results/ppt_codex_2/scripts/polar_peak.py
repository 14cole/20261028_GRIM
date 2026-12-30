"""polar_peak.py CHECKOUT [OUT.png]: a peak of 0 dBsm between two low neighbors, scale -20 to 10 dBsm, plotted with that scale already set. Is it drawn?
In Plotting, polar and rectangular; and as a PPT slide (the picture export's own drawing), with neighbors just above and just below the smallest level."""
import os
import sys
import tempfile

sys.dont_write_bytecode = True
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
tree = sys.argv[1]
sys.path[:0] = [tree, tree + '/tools/GHOST', tree + '/GRIM_Backend/tests']
import glob                                                              # noqa: E402

import numpy as np                                                       # noqa: E402
from PIL import Image                                                    # noqa: E402
from GRIM_Backend.datasets.grid import RcsGrid                           # noqa: E402
from GRIM_Backend.reports.plot_data import build_azimuth_specs           # noqa: E402
from GRIM_Backend.reports.report import export_report_images, plan_azimuth_slides  # noqa: E402
from GRIM_Backend.tests import test_plot_window as T                     # noqa: E402


class One(T.WindowTestCase):
    def runTest(self):
        pass


one = One()
One.setUpClass()
one.setUp()
W = one.window
W.btn_auto_plot.setChecked(False)


def grid(side):
    level = np.array([side, 0., side])
    return RcsGrid(np.array([-5., 0., 5.]), [0.], [8.], ['VV'], rcs_power=10 ** (level[:, None, None, None] / 10), units=dict(azimuth='deg', elevation='deg', frequency='GHz'))


def ink(line):
    """Pixels that belong to this curve alone: the picture with it less the picture without it."""
    canvas = line.figure.canvas
    canvas.draw()
    a = np.asarray(canvas.buffer_rgba())[..., :3].astype(int)
    line.set_visible(False)
    canvas.draw()
    b = np.asarray(canvas.buffer_rgba())[..., :3].astype(int)
    line.set_visible(True)
    return int((abs(a - b).max(axis=2) > 30).sum())


for side in (-19., -21.):
    one.add(grid(side), f'peak {side:g}')
    one.select(W.table.rowCount() - 1)
    for box in (W.list_pol, W.list_elev, W.list_freq, W.list_az):
        box.selectAll()
    one.settle()
    out = []
    for kind in ('azimuth_polar', 'azimuth_rect'):
        one.click(kind)
        one.settle()
        W.spin_plot_ymin.setValue(-20.)
        W.spin_plot_ymax.setValue(10.)
        one.settle()
        assert W.plot_ax.name == ('polar' if kind == 'azimuth_polar' else 'rectilinear'), W.plot_ax.name
        line = max(W.plot_ax.lines, key=lambda l: len(l.get_xdata()))
        line.recache(always=True)                                        # the way it looks when the plot is drawn with this scale
        out.append(f'{kind} {ink(line)}')
        if len(sys.argv) > 2 and side < -20:
            W.plot_figure.savefig(sys.argv[2].replace('.png', f'_{kind}.png'), dpi=110)
    slides = []
    for kind in ('azimuth_polar', 'azimuth_rect'):
        plan = plan_azimuth_slides(build_azimuth_specs([('Peak', grid(side))], kind=kind, elevation=0, polarization='VV', frequencies=[8], y_limits=(-20, 10), show_legend=False))
        with tempfile.TemporaryDirectory() as folder:
            export_report_images(plan, os.path.join(folder, 'out'))
            rgb = [np.asarray(Image.open(p).convert('RGB')).astype(int) for p in glob.glob(folder + '/out/**/*.png', recursive=True)]
        blue = np.array([0x1f, 0x5f, 0x99])                              # PPT's first curve color
        slides.append(f'{kind} {max(int((abs(p - blue).max(axis=2) < 12).sum()) for p in rgb)}')
    print(f'neighbors at {side:g} dBsm, pixels of the curve: Plotting ' + ', '.join(out) + '; PPT ' + ', '.join(slides), flush=True)
os._exit(0)
