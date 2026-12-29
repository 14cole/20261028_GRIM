"""Draws every plot type and asks PPT's 'Add Plotting figure' after each: is a drawn plot called not drawn, or an older one offered?"""
import sys, warnings, numpy as np; warnings.simplefilter('ignore')
from ppt_ui import Ui
from GRIM_Backend.datasets.grid import RcsGrid
u = Ui('drawn'); w = u.w
rng = np.random.default_rng(0)
def mk(seed, az=np.arange(-20, 20.01, .5), el=(0., 5., 10.), f=np.round(np.arange(8, 12.01, .1), 6)):
    c = 299792458.; A, E, G = np.meshgrid(np.radians(az), np.radians(el), f*1e9, indexing='ij')
    v = sum(10**(s/20)*np.exp(-1j*4*np.pi*G/c*(x*np.sin(A) + y*np.cos(A))) for x, y, s in ((.3+seed*.1, .2, 0), (-.4, .5, -4), (0, -.3, -8)))
    return RcsGrid(az, list(el), f, ['VV', 'HH', 'HV', 'VH'], np.stack([v, .8*v, .1*v, .1*v], -1), units=dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm'), extra=dict(time_convention='exp(+jwt)'))
u.add('One', mk(0)); u.add('Two', mk(1))
u.tab('Plotting'); u.select('Two', 'One')
print('modes', {k: list(v) for k, v in w._plot_controls_by_tab.items()})
src = u.ppt._figure_source if hasattr(u.ppt, '_figure_source') else None
if src is None:
    from GRIM_Backend.reports.figure_capture import PlotFigureSource; src = PlotFigureSource(w)
def state(): 
    out = []
    for key, label in src.choices():
        try: r = src.capture(key); out.append((key, label, 'captured %d kB' % (len(r[1].image_png)//1000)))
        except Exception as e: out.append((key, label, 'REFUSED ' + str(e)[:110]))
    return out
sel = dict(az='all', el=[0.], f=[10.], pol=['VV'])
for page in ('plotting',):
    for mode in list(w._plot_controls_by_tab[page]):
        s = dict(sel)
        if mode in ('frequency',): s.update(az=[0.], f='all')
        if mode in ('waterfall', 'range_freq', 'az_vs_range', 'compare', 'cdf', 'sector_stats'): s.update(f='all')
        if 'elev' in mode: s.update(az=[0.], el='all')
        try:
            u.choose(**s); msg = u.draw(mode, page)
        except Exception as e: print('%-28s ERROR %s %s' % (mode, type(e).__name__, str(e)[:100])); continue
        print('%-26s %-85s %s' % (mode, msg[:85].replace('\n', ' '), state()))
