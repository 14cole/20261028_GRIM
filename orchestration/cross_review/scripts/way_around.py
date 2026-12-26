"""Plotting 5: is RF Compare right once both files count azimuth alike? After the operation of the button Wrap."""
import os, sys
from window import *
az = np.arange(0, 360, 5.); shape = lambda x: 1+50*np.exp(-((np.mod(x-90+180, 360)-180)/9)**2)+50*np.exp(-((np.mod(x-270+180, 360)-180)/9)**2)
def grid(a, wrong): p = np.repeat((shape(a)*np.where(wrong & (np.mod(a, 360) > 180), 100., 1.))[:, None, None, None], 2, axis=2); return RcsGrid(a, [0.], [9., 10.], ['VV'], np.sqrt(p).astype(complex), units=UNITS)
def show(w, rows, name):
    choose_rows(w, *rows); w.table.setCurrentCell(rows[0], 0, QItemSelectionModel.NoUpdate); settle(w); pick(w.list_pol, [0]); w.list_az.selectAll(); pick(w.list_freq, [0]); pick(w.list_elev, [0]); settle(w, .3)
    w._plot_azimuth_rect(); settle(w, .6); lines = [(l.get_label()[:22], len(l.get_xdata())) for ax in w.plot_figure.axes for l in ax.lines if len(l.get_xdata()) > 2]
    w._plot_compare(); settle(w, 1.); text = ' '.join([t.get_text() for t in w.plot_figure.texts]+[x for ax in w.plot_figure.axes for x in [ax.get_title()]+[t.get_text() for t in ax.texts]]).replace('\n', ' ; '); print(name, '|', lines, '|', text[:120], flush=True)
w = open_window(); a, b = grid(az, True), grid(az-180, False); add(w, a, 'A 0..355'); add(w, b, 'B -180..175')
c = b.wrap_azimuth('0_360'); add(w, c, 'B after Wrap to 0..360'); settle(w); print('after Wrap', np.asarray(c.azimuths)[[0, 1, -1]], 'looks', len(c.azimuths))
show(w, (0, 1), 'as they are'); show(w, (0, 2), 'after Wrap'); show(w, (2, 0), 'after Wrap, other order')
sys.stdout.flush(); os._exit(0)
