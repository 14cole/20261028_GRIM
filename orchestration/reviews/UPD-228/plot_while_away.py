"""plot_while_away.py CHECKOUT out: a large plot is being prepared, and another main tab is opened. Is it there on coming back, the same as without leaving?
Every kind of plot, every other tab; PPT's "Add Plotting figure" meanwhile and afterward; another theme meanwhile; the slider; two clicks; closing GRIM meanwhile.
Start: orchestration/cross_review/results/second_round/scripts/run.sh CHECKOUT ../../../../reviews/UPD-228/plot_while_away.py CHECKOUT out"""
from win import *
import time
from GRIM_Backend.datasets.grid import RcsGrid
W._confirm_python_script_close = lambda *_: True
ppt = W.ppt_workspace; bad = []; buttons = W._plot_controls_by_tab['plotting']; context = W._plot_contexts['plotting']
u = dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_log_unit='dBsm', rcs_linear_quantity='sigma_3d')
def file(name, az, f, scale=1.):
    v = scale*np.asarray(point_targets(az, np.array([0.]), f), complex); RcsGrid(az, [0.], f, ['VV'], v[..., :1], units=u).save(str(FILES/name)); return FILES/name
def pending(): return bool(getattr(W, '_ordinary_plot_pending', False))
def drawn(limit=40): p.pump(lambda: not pending(), what='the plot', timeout=limit); wait()
def show(label): W.main_tabs.setCurrentIndex(next(i for i in range(W.main_tabs.count()) if W.main_tabs.tabText(i).startswith(label))); QtWidgets.QApplication.processEvents()     # "Python*" with recorded actions
def look():
    """What the figure shows: titles, limits, lines and images."""
    return [(ax.get_title(), ax.get_xlabel(), ax.get_ylabel(), np.round(ax.get_xlim()+ax.get_ylim(), 6).tolist(), [np.nan_to_num(np.asarray(l.get_ydata(), float)).round(6).tolist() for l in ax.lines],
             [np.ma.filled(m.get_array(), -999.).round(4).ravel()[::97].tolist() for m in ax.collections if m.get_array() is not None], [np.asarray(i.get_array()).ravel()[::97].tolist() for i in ax.images]) for ax in W.plot_figure.axes]
def check(ok, label, more=''):
    print(f'   {"" if ok else "WRONG "}{label:70s} {more}'); sys.stdout.flush()
    if not ok: bad.append(label)
one, two = file('one.grim', np.round(np.arange(-90, 90.05, .1), 9), np.round(np.linspace(8, 12, 401), 9)), file('two.grim', np.round(np.arange(-90, 90.05, .1), 9), np.round(np.linspace(8, 12, 401), 9), .5)
load(one, two); tabs = [W.main_tabs.tabText(i) for i in range(W.main_tabs.count())]; print('   tabs', tabs); others = [t for t in tabs if t != 'Plotting']
for t in others: show(t); p.pump()
show('Plotting'); at = 0
for role in ('waterfall', 'azimuth_rect', 'azimuth_polar', 'frequency', 'delta_map', 'compare', 'polarization', 'phase'):
    if role not in buttons: continue
    pick(0, 1, pols='VV', el=0.) if role in ('delta_map', 'compare') else pick(0, pols='VV', el=0.)
    n = len(p.problems), len(p.dialogs); buttons[role].click(); was = pending(); drawn(); first = look(); told = say()
    if not W._plot_is_drawn() or not was: print(f'   ({role}: {"not drawn" if not W._plot_is_drawn() else "drawn at once, not in the background"}: {told[:80]})'); continue
    away = others[at % len(others)]; at += 1
    buttons['clear'].click(); p.pump(); buttons[role].click(); still = pending(); show(away); after = pending(); drawn(); told2 = say(); show('Plotting'); p.pump()
    check(still and look() == first and W._plot_is_drawn() and 'Preparing' not in told2, f'{role}, left for {away}', f'pending {still}, after the change {after}; {told2[:60]!r}')
pick(0, pols='VV', el=0.); buttons['waterfall'].click(); drawn(); first = look(); buttons['clear'].click(); p.pump()
def taken():
    before = ppt.deck_list.count(); ppt.add_figure_to_deck('plotting'); p.pump(); return ppt.deck_list.count() > before
buttons['waterfall'].click(); show('PPT'); still = pending(); early = taken() if still else None; drawn(); late = taken(); check(still and early is False and late, 'PPT adds the figure once it is drawn, not before', f'meanwhile {early}, afterward {late}; {ppt.deck_list.item(ppt.deck_list.count()-1).text() if ppt.deck_list.count() else None!r}')
show('Plotting'); buttons['waterfall'].click(); show('Python'); still = pending(); W._apply_application_palette('Windows Classic', persist=False); drawn(); show('Plotting'); p.pump(); check(still and W._plot_is_drawn() and [a[5] for a in look()] == [a[5] for a in first], 'another theme meanwhile', f'pending {still}, face {W.plot_figure.get_facecolor()}')
face = W.plot_figure.get_facecolor(); buttons['waterfall'].click(); drawn(); check(W.plot_figure.get_facecolor() == face, '   its colors are those of the new theme'); W._apply_application_palette('Dark', persist=False); p.pump()
buttons['waterfall'].click(); buttons['azimuth_rect'].click(); show('Assembly'); drawn(); show('Plotting'); told = W.last_plot_mode; buttons['azimuth_rect'].click(); drawn(); check(told == W.last_plot_mode, 'two clicks, the last one counts', told)
buttons['waterfall'].click(); show('GHOST'); show('Plotting'); show('FREDDY'); show('Plotting'); drawn(); check(look() == first, 'there and back twice while it is being prepared')
pick(1, pols='VV', el=0.); buttons['waterfall'].click(); drawn(); second = look(); pick(0, pols='VV', el=0.); buttons['waterfall'].click(); show('Python'); drawn(); show('Plotting'); check(look() == first != second, 'the new plot replaces the old one')
for label, act in (('the ISAR page', lambda: W._activate_plot_tab('isar')), ('Clear', lambda: buttons['clear'].click())):
    W._activate_plot_tab('plotting'); p.pump(); buttons['waterfall'].click(); act(); QtWidgets.QApplication.processEvents(); print(f'   ({label} while it is being prepared: pending {pending()}, {say()[:70]!r})'); drawn()
W._activate_plot_tab('plotting'); p.pump(); slider = buttons['slider']; pick(0, pols='VV', el=0., f=[9., 9.01, 9.02]); buttons['azimuth_rect'].click(); drawn(); slider.setChecked(True); p.pump(); drawn(); bar = W.plot_slider
if bar is not None:
    W._on_plot_slider_moved(1); was = pending(); show('PPT'); drawn(); show('Plotting'); p.pump(); W._on_plot_slider_moved(2); drawn(); check(W._plot_is_drawn(), 'the slider moves on after coming back', f'pending {was}; {say()[:60]!r}')
    slider.setChecked(False); p.pump()
ppt.deck_list.selectAll(); ppt.remove_selected_sections(); p.pump()          # GRIM asks about slides that aren't exported
pick(0, pols='VV', el=0.); buttons['waterfall'].click(); show('Python'); still = pending(); start = time.perf_counter(); W._dirty_dataset_rows = lambda *a, **k: []; closed = W.close(); QtWidgets.QApplication.processEvents(); check(still and closed, 'GRIM closes while a plot is being prepared', f'pending {still}, closed {closed} in {time.perf_counter()-start:.2f} s')
print('===', len(bad), 'wrong', bad); done()
