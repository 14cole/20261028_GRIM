"""My repeat of findings P3, P4, P5 and P7 of the Codex review of PPT (comment 8177809399) in GRIM's window."""
from win import *
from GRIM_Backend.datasets.grid import RcsGrid as _Grid
from GRIM_Backend.reports.plot_data import NamedGrid
from GRIM_Backend.reports.statistics import build_statistical_specs
from GRIM_Backend.reports.report import _has_consecutive_finite_pair
units = {'azimuth': 'deg', 'elevation': 'deg', 'frequency': 'GHz', 'rcs_log_unit': 'dBsm', 'rcs_linear_quantity': 'sigma_3d'}
def grid(az, f, power): return _Grid(np.asarray(az, float), [0.], np.asarray(f, float), ['VV'], np.sqrt(np.asarray(power, float))[:, None, :, None] + 0j, units=units)
grid(range(0, 50, 10), [8.], [[1], [10], [1], [1], [10]]).save(str(FILES / 'peak.grim'))
load(FILES / 'peak.grim'); tab = W.main_tabs
def draw(button): button.click(); wait()
rect = getattr(W, 'btn_azimuth_rect', None) or [b for b in W.findChildren(QtWidgets.QPushButton) if b.text().replace('\n', ' ').startswith('Azimuth (Rect')][0]
pick(0, az=[0, 20, 30, 40]); draw(rect)
line = [l for l in W.plot_ax.lines if len(l.get_xdata()) > 2][0]; print('P3 Plotting draws the azimuths', np.asarray(line.get_xdata()).tolist(), 'levels', np.round(np.asarray(line.get_ydata(), float), 2).tolist())
tab.setCurrentIndex([tab.tabText(k) for k in range(tab.count())].index('PPT')); p.pump(); wait()
ppt = W.ppt_workspace; ppt._use_current_plot_setup(); p.pump(); print('   PPT says:', ppt.status_label.text()[:200] if hasattr(ppt, 'status_label') else '')
print('   preview built:', ppt.build_preview()); p.pump(); plan = ppt._preview_plan
def plots(thing, depth=0):
    """Every plot of a plan, whatever its slides are called."""
    if hasattr(thing, 'series') and hasattr(thing, 'x_limits'): yield thing; return
    if isinstance(thing, (tuple, list)):
        for part in thing: yield from plots(part, depth + 1)
    elif depth < 6 and hasattr(thing, '__dataclass_fields__'):
        for name in thing.__dataclass_fields__: yield from plots(getattr(thing, name), depth + 1)
for plot in plots(plan):
    print('   the slide draws', plot.title, [(list(s.x), [round(y, 2) for y in s.y]) for s in plot.series], 'limits', plot.x_limits)
x = (0., 30., 60., 90.); y = (20., float('nan'), 0., 0.); print('P4 series with a gap: markers drawn at single samples:', not _has_consecutive_finite_pair(x, y), '(the 20 dB sample at 0 deg has no neighbor)')
g = grid([0, 90, 180], [10., 10.00001, 10.0005, 10.00025, 12.34567], np.ones((3, 5)))
print('P7 titles:', [s.title.split('|')[0] for s in build_statistical_specs([NamedGrid('a', g)], frequencies=[10., 10.00001, 10.0005, 10.00025, 12.34567], elevation=0., polarization='VV', kind='exceedance')])
tab.setCurrentIndex(0); p.pump(); W.table.clearSelection(); p.pump(); rect.click(); wait(); print('P5 after a click without a dataset:', say()[:120])
try: print('   captured:', W.ppt_workspace and __import__('GRIM_Backend.reports.figure_capture', fromlist=['x']) and [n for n in dir(ppt) if 'figure' in n.lower()][:12])
except Exception as e: print('   ', type(e).__name__, e)
done()
