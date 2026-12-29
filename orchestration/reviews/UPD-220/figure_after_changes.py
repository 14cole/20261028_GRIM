"""figure_after_changes.py CHECKOUT out: "Add Plotting figure" while a large plot is still being prepared, after it, after Cancel, after the slider moved, with Auto Plot, and after Clear.
Start: orchestration/cross_review/results/second_round/scripts/run.sh CHECKOUT ../../../../reviews/UPD-220/figure_after_changes.py CHECKOUT out"""
from win import *
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports import figure_capture as fc
ppt = W.ppt_workspace; bad = []; buttons = W._plot_controls_by_tab['plotting']; context = W._plot_contexts['plotting']
u = dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_log_unit='dBsm', rcs_linear_quantity='sigma_3d')
def file(name, az, f):
    v = np.asarray(point_targets(az, np.array([0.]), f), complex); RcsGrid(az, [0.], f, ['VV'], v[..., :1], units=u).save(str(FILES/name)); return FILES/name
def drawn():
    p.pump(lambda: not getattr(W, '_ordinary_plot_pending', False), what='the plot', timeout=40); wait()
def show(label): W.main_tabs.setCurrentIndex([W.main_tabs.tabText(i) for i in range(W.main_tabs.count())].index(label)); p.pump()
def tries(label, want):
    """want: the text that must stand in the title of the slide, or None if the figure has to be refused."""
    show('PPT'); before = ppt.deck_list.count(); ppt.add_figure_to_deck('plotting'); p.pump(); taken = ppt.deck_list.count() > before
    got = ppt.deck_list.item(ppt.deck_list.count()-1).text() if taken else 'refused: '+ppt.status_label.text()
    ok = taken == (want is not None) and (want is None or want in got); print(f'   {"" if ok else "WRONG "}{label:62s} {got[:150]}'); sys.stdout.flush()
    if not ok: bad.append(label)
    show('Plotting')
small, large = file('small.grim', np.arange(-30., 30.5, .5), np.array([9., 10., 11.])), file('large.grim', np.round(np.arange(-90, 90.05, .1), 9), np.round(np.linspace(8, 12, 401), 9))
load(small, large); show('PPT'); show('Plotting')
pick(0, pols='VV', el=0.); buttons['waterfall'].click(); wait(); tries('waterfall of the small file', 'Waterfall')
pick(1, pols='VV', el=0.); buttons['waterfall'].click(); print('   being prepared:', bool(getattr(W, '_ordinary_plot_pending', False)), say()[:60])
tries('while the waterfall of the large file is being prepared', None)
buttons['waterfall'].click(); drawn(); tries('the same one, clicked again and drawn', 'Waterfall')     # opening another tab drops a plot that is still being prepared, in every version
pick(1, pols='VV', el=0.); buttons['waterfall'].click(); p.pump(); context.session.runner.cancel(); p.pump(); wait(); print('   after the cancel:', say()[:80]); tries('after a canceled one', None)
buttons['waterfall'].click(); buttons['azimuth_rect'].click(); drawn(); print('   ', say()[:80]); tries('another click while it is prepared: the last one counts', None if not W._plot_is_drawn() else 'Azimuth')
buttons['hold'].setChecked(True); pick(0, pols='VV', el=0., f=9.); buttons['azimuth_rect'].click(); drawn(); pick(0, pols='VV', el=0., f=10.); buttons['azimuth_rect'].click(); drawn(); tries('azimuth with Hold', 'Azimuth'); buttons['hold'].setChecked(False); p.pump()
pick(0, pols='VV', el=0., f=9.); buttons['azimuth_rect'].click(); wait(); tries('azimuth at 9 GHz', 'Azimuth')
bar = getattr(W, 'plot_slider', None); slider = buttons['slider']; slider.setChecked(True); p.pump(); wait(); print('   slider axis:', bar.axis() if bar else None)
if bar is not None:
    for row in (1, 2, 0): W._on_plot_slider_moved(row); wait(); tries(f'slider at step {row}: {say()[:30]}', 'Azimuth')
    slider.setChecked(False); p.pump()
auto = buttons['auto_plot']; auto.setChecked(True); p.pump(); pick(0, pols='VV', el=0., f=11.); p.pump(lambda: W._plot_is_drawn() and jobs_done(), what='auto plot', timeout=10); wait(); tries('Auto Plot after another frequency was chosen', 'Azimuth')
auto.setChecked(False); p.pump(); W.list_freq.clearSelection(); p.pump(); tries('chosen away afterward, the plot still stands', 'Azimuth')
buttons['clear'].click(); p.pump(); tries('after Clear', None)
def marked(label, want):
    show('PPT'); text = ppt.deck_list.item(ppt.deck_list.count()-1).text(); ok = ('data changed' in text) == want; print(f'   {"" if ok else "WRONG "}{label:62s} {text}'); bad.append(label) if not ok else None; show('Plotting')
pick(1, pols='VV', el=0.); buttons['waterfall'].click(); W.table.item(1, 0).setText('new name'); p.pump(); drawn(); tries('renamed while the plot was being prepared', 'Waterfall'); marked('   its slide must be marked', True)
buttons['waterfall'].click(); drawn(); tries('drawn again under the new name', 'Waterfall'); marked('   its slide must not be marked', False); W.table.item(1, 0).setText('third name'); marked('   renamed after it was drawn: marked', True)
W.table.item(1, 0).setText('new name'); marked('   the old name again: not marked', False)
print('===', len(bad), 'wrong', bad); done()
