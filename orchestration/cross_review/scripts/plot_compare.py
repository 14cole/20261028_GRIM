"""Findings 5 and 6: RF Compare and Delta Map in the window, with files that number the azimuths differently."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '.'))
from window import *
from PySide6.QtCore import Qt


def grid(az, power, fr=(9., 10.)):
    p = np.repeat(np.asarray(power, float)[:, None, None, None], len(fr), axis=2)
    return RcsGrid(np.asarray(az, float), [0.], list(fr), ['VV'], np.sqrt(p).astype(complex), units=UNITS)


def text_of(w):
    out = []
    for ax in w.plot_figure.axes:
        out += [ax.get_title()] + [t.get_text() for t in ax.texts]
    out += [w.plot_figure._suptitle.get_text()] if w.plot_figure._suptitle else []
    return ' / '.join(x.replace('\n', ' ; ') for x in out if x)


def compare(name, a, b, all_az=True):
    w = open_window(); add(w, a, 'A'); add(w, b, 'B'); choose_rows(w, 0, 1); w.table.setCurrentCell(0, 0, QItemSelectionModel.NoUpdate); settle(w)
    pick(w.list_pol, [0]); w.list_az.selectAll(); pick(w.list_freq, [0]); pick(w.list_elev, [0]); settle(w, .3)
    names = [n for n in dir(w) if n.startswith('_plot_') and ('compare' in n or 'delta' in n)]
    if not getattr(compare, 'told', 0): print(names); compare.told = 1
    w.status.clearMessage(); w._plot_compare(); settle(w, .8)
    lines = [(l.get_label(), len(l.get_xdata())) for ax in w.plot_figure.axes for l in ax.lines if len(l.get_xdata()) > 2]
    print(f'{name}: RF Compare | {text_of(w)[:420]} | lines {lines} | {w.status.currentMessage()[:260]}')
    for i in range(w.list_freq.count()): w.list_freq.item(i).setSelected(True)
    settle(w, .3); w.status.clearMessage()
    try: w._plot_delta_map(); settle(w, .8); print(f'   Delta Map | {text_of(w)[:300]} | {w.status.currentMessage()[:260]}')
    except Exception as e: print('   Delta Map', type(e).__name__, e)
    w.close(); settle(w, .1)


compare('5: 0, 10, 350 beside -10, 0, 10', grid([0,10,350], [1,1,100]), grid([-10,0,10], [1,1,1]))
az = np.arange(0, 360, 5.); shape = lambda x: 1 + 50*np.exp(-((np.mod(x-90+180, 360)-180)/9)**2) + 50*np.exp(-((np.mod(x-270+180, 360)-180)/9)**2)
wrong = lambda x: shape(x)*np.where(np.mod(x, 360) > 180, 100., 1.)
compare('SENTRi 0..355 beside PO -180..175, the left side 20 dB off', grid(az, wrong(az)), grid(az-180, shape(az-180)))
compare('the same, both numbered 0..355', grid(az, wrong(az)), grid(az, shape(az)))
compare('6: more than one turn', grid([0,90,180,270,360,450], [1,1,1,1,1,1]), grid([0,90,180,270,360,450], [1,1,1,1,100,100]))
os._exit(0)
