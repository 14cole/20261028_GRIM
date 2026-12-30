"""many_datasets.py CHECKOUT OUT [NUMBER ...]: the PPT tab with 8 and 14 datasets (or these numbers): which color and pattern each one gets, and the preview pages as pictures for azimuth plots, rectangular and polar.
Then one dataset gets a color of its own and another one a pattern of its own: both must stay as chosen."""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
tree, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [str(tree), str(tree / 'tools' / 'GHOST')]
import numpy as np                                                       # noqa: E402

from GRIM_Backend.datasets.grid import RcsGrid                           # noqa: E402
from GRIM_Backend.reports.report import PlotRenderStyle                  # noqa: E402
from GRIM_Backend.tests import test_plot_window as helper                # noqa: E402


class One(helper.WindowTestCase):
    def runTest(self):
        pass


one = One()
One.setUpClass()
one.setUp()
window = one.window
ppt = window.ppt_workspace
az = np.arange(0., 360., 1.)


def grid(i):
    level = -25 + 1.6 * i + 6 * np.cos(np.radians(az * (1 + i % 3) + 20 * i))
    f = np.array([9., 10., 11.])
    rcs = 10 ** ((level[:, None, None, None] + np.array([-1., 0., 1.])[None, None, :, None]) / 20) * np.ones((1, 1, 1, 2))
    return RcsGrid(az, [0.], f, ['VV', 'HH'], rcs.astype(complex), units=dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm'),
                   extra=dict(time_convention='exp(+jwt)'))


def show(name):
    ppt.build_preview()
    one.settle()
    ppt.preview_canvas.resize(1200, 675)
    ppt._render_current_slide()
    one.settle()
    ppt.preview_canvas.grab().save(str(out / f'{name}.png'))
    warning = ppt.axis_warning_label.text()
    print(f'  {name}: {ppt.page_label.text()}' + (f'; it warns: {warning!r}' if warning else ''))
    plan = ppt.preview_plan
    return next(p.plot for s in (plan() if callable(plan) else plan).slides for p in s.plots)


usual = PlotRenderStyle().default_colors


def looks(plot):
    return [(s.color or usual[i % len(usual)], s.line_style) for i, s in enumerate(plot.series)]


wrong = 0
for count in [int(x) for x in sys.argv[3:]] or (8, 14):
    grids = [(f'k{i}', f'Design {i + 1}', grid(i)) for i in range(count)]
    ppt.set_dataset_catalog(grids)
    ppt.select_dataset_ids([key for key, *_ in grids])
    one.settle()
    ppt.select_frequencies([10.])
    for kind in ('azimuth_rect', 'azimuth_polar'):
        ppt.set_plot_kind(kind)
        one.settle()
        got = looks(show(f'{count}_{kind}'))
        twice = len(got) - len(set(got))
        wrong += twice > 0
        print(f'{count} datasets, {kind}: ' + ', '.join(f'{c} {p}' for c, p in got) + f': {twice} look like another one')
    # A color and a pattern of their own stay as they are chosen.
    ppt._series_line_colors['k1'], ppt._series_line_styles[f'k{count - 1}'] = '#123456', ':'
    got = looks(show(f'{count}_own'))
    kept = got[1][0] == '#123456' and got[count - 1][1] == ':'
    twice = len(got) - len(set(got))
    wrong += twice > 0 or not kept
    print(f'  with a color of its own for the second and dots for the last one: kept {kept}, {twice} look like another one')
    ppt._series_line_colors.pop('k1'), ppt._series_line_styles.pop(f'k{count - 1}')
print(f'=== {wrong} wrong')
sys.stdout.flush()
os._exit(0)
