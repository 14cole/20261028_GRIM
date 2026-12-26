"""Two whole turns, numbered 0..355 and -180..175, in the ordinary azimuth plots and in the CDF: how much of the second file is drawn?"""
import os, sys
from window import *
az = np.arange(0, 360, 5.); shape = lambda x: 1+50*np.exp(-((np.mod(x-90+180, 360)-180)/9)**2)+20*np.exp(-((np.mod(x-250+180, 360)-180)/9)**2)
def grid(a, scale=1.): p = np.repeat((scale*shape(a))[:, None, None, None], 2, axis=2); return RcsGrid(a, [0.], [9., 10.], ['VV'], np.sqrt(p).astype(complex), units=UNITS)
w = open_window(); add(w, grid(az), 'A 0..355'); add(w, grid(az-180, 1.2), 'B -180..175'); choose_rows(w, 0, 1); w.table.setCurrentCell(0, 0, QItemSelectionModel.NoUpdate); settle(w)
pick(w.list_pol, [0]); w.list_az.selectAll(); pick(w.list_freq, [0]); pick(w.list_elev, [0]); settle(w, .3)
for name in ('_plot_azimuth_rect', '_plot_azimuth_polar', '_plot_cdf'):
    if not hasattr(w, name): print(name, 'not there'); continue
    w.status.clearMessage()
    try: getattr(w, name)(); settle(w, .8)
    except Exception as e: print(name, type(e).__name__, e); continue
    print(name, [(l.get_label()[:14], len(l.get_xdata())) for ax in w.plot_figure.axes for l in ax.lines if len(l.get_xdata()) > 2], '|', w.status.currentMessage()[:200], flush=True)
sys.stdout.flush(); os._exit(0)
