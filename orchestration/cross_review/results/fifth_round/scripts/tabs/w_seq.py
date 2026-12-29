"""PPT's 'Add Plotting figure' after typical actions on a drawn plot."""
import sys, warnings, numpy as np; warnings.simplefilter('ignore')
from ppt_ui import Ui
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports.figure_capture import PlotFigureSource
u = Ui('seq'); w = u.w; src = PlotFigureSource(w)
def mk(seed, az=np.arange(-20, 20.01, .5), el=(0., 5., 10.), f=np.round(np.arange(8, 12.01, .1), 6)):
    c = 299792458.; A, E, G = np.meshgrid(np.radians(az), np.radians(el), f*1e9, indexing='ij')
    v = sum(10**(s/20)*np.exp(-1j*4*np.pi*G/c*(x*np.sin(A) + y*np.cos(A))) for x, y, s in ((.3+seed*.1, .2, 0), (-.4, .5, -4), (0, -.3, -8)))
    return RcsGrid(az, list(el), f, ['VV', 'HH', 'HV', 'VH'], np.stack([v, .8*v, .1*v, .1*v], -1), units=dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm'), extra=dict(time_convention='exp(+jwt)'))
u.add('One', mk(0)); u.add('Two', mk(1)); u.tab('Plotting'); u.select('Two', 'One')
def state(page):
    for key, label in src.choices():
        if key != page: continue
        try: r = src.capture(key); return label + ' | captured, data ' + ','.join(sorted({m[1] for m in src.datasets(key)}))
        except Exception as e: return label + ' | REFUSED ' + str(e)[:70]
    return 'nothing offered'
def wait(): u.p.pump(lambda: not getattr(w, '_ordinary_plot_pending', False) and not getattr(w, '_isar_busy', False), what='the plot'); u.p.pump()
def say(step, page): print('   %-34s %-95s %s' % (step, state(page), w.status.currentMessage()[:70].replace('\n', ' ')))
full = dict(az='all', el=[0.], f='all', pol=['VV'])
cases = [('plotting', 'azimuth_rect', dict(full, f=[10.])), ('plotting', 'azimuth_polar', dict(full, f=[10.])), ('plotting', 'frequency', dict(full, az=[0.])), ('plotting', 'elevation_sweep', dict(full, az=[0.], el='all', f=[10.])), ('plotting', 'waterfall', full), ('plotting', 'compare', dict(full, f=[10.])),
         ('plotting', 'phase_analysis', dict(full, f=[10.])), ('plotting', 'polarization', dict(full, f=[10.], pol='all')), ('isar', 'isar_image', full), ('isar', 'isar_composite', full), ('isar', 'az_vs_range', full)]
only = sys.argv[3:] 
for page, mode, sel in cases:
    if only and mode not in only: continue
    print(mode)
    w._activate_plot_tab(page); u.p.pump(); u.select('Two', 'One')
    u.choose(**sel); u.draw(mode, page); wait(); say('drawn', page)
    u.tab('PPT'); u.tab('Plotting'); w._activate_plot_tab(page); wait(); say('to PPT and back', page)
    try: w._apply_theme('light') if hasattr(w, '_apply_theme') else None
    except Exception as e: print('   theme', e)
    wait()
    u.choose(f=[]) ; u.draw(mode, page); wait(); say('no frequency, clicked again', page)
    u.choose(**sel); wait(); say('selection back, not clicked', page)
    u.draw(mode, page); wait(); say('clicked again', page)
    w.table.item(u.row('One'), 0).setText('Renamed'); u.p.pump(); say('One renamed', page); w.table.item(u.row('Renamed'), 0).setText('One'); u.p.pump()
