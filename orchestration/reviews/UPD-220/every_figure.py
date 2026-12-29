"""every_figure.py CHECKOUT out: does "Add Plotting figure" take every kind of plot that is drawn, also after changes to it, and refuse one that was refused?
Start: orchestration/cross_review/results/second_round/scripts/run.sh CHECKOUT ../../../../reviews/UPD-220/every_figure.py CHECKOUT out"""
from win import *
from GRIM_Backend.reports import figure_capture as fc
ppt = W.ppt_workspace; tabs = W.main_tabs; contexts = W._plot_contexts; bad = []
def show(label): tabs.setCurrentIndex([tabs.tabText(i) for i in range(tabs.count())].index(label)); p.pump()
def takes(where='plotting'):
    """What the PPT page does with the figure as it is now."""
    before = ppt.deck_list.count()
    try: ppt.add_figure_to_deck(where)
    except Exception as e: return f'{type(e).__name__}: {e}'
    p.pump(); return 'taken' if ppt.deck_list.count() > before else 'refused: '+ppt.status_label.text()[:110]
def told(label, want, where='plotting'):
    got = takes(where); ok = got == 'taken' if want else got.startswith('refused'); print(f'   {"" if ok else "WRONG "}{label:58s} {got}'); sys.stdout.flush()
    if not ok: bad.append(label)
from GRIM_Backend.datasets.grid import RcsGrid
u = dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_log_unit='dBsm', rcs_linear_quantity='sigma_3d'); az, el, f = np.arange(-30., 30.5, .5), np.array([0., 5., 10.]), np.round(np.linspace(8, 12, 81), 9)
for n, s in (('one', 1.), ('two', .6)):
    v = np.asarray(point_targets(az, el, f), complex); RcsGrid(az, el, f, ['VV', 'HH'], np.concatenate([v[..., :1]*s, v[..., 1:2]*s*np.exp(.4j)], axis=-1) if v.shape[-1] > 1 else np.repeat(v, 2, -1)*s, units=u).save(str(FILES/f'{n}.grim'))
load(FILES/'one.grim', FILES/'two.grim'); show('PPT'); show('Plotting'); buttons = W._plot_controls_by_tab['plotting']; print(sorted(k for k, b in buttons.items() if hasattr(b, 'click')))
one = dict(pols='VV', el=0., f=10.)
kinds = {'azimuth_rect': one, 'azimuth_polar': one, 'frequency': dict(pols='VV', el=0., az=0.), 'elevation_sweep': dict(pols='VV', az=0., f=10.), 'waterfall': dict(pols='VV', el=0.), 'cdf': one, 'compare': one, 'phase_analysis': dict(pols='VV', el=0., f=10.), 'polarization': dict(el=0., f=10.), 'range': dict(pols='VV', el=0., az=0.), 'az_vs_range': dict(pols='VV', el=0.), 'image_compare': dict(pols='VV', el=0.), 'delta_map': dict(pols='VV', el=0.)}
drawn = {}
for kind, chosen in kinds.items():
    if kind not in buttons: print('   no button', kind); continue
    pick(0, 1, **chosen) if kind in ('compare', 'image_compare', 'delta_map') else pick(0, **chosen); buttons[kind].click(); wait(); drawn[kind] = W._plot_is_drawn(); told(kind+': '+say()[:44].replace('\n', ' '), drawn[kind])
    if not drawn[kind]: continue
    ax = W.plot_ax
    if ax is not None and ax.lines: ax.lines[0].set_color('#aa3300')
    if ax is not None and kind != 'azimuth_polar': ax.set_xlim(*[.9*v for v in ax.get_xlim()]); W.plot_canvas.draw(); p.pump(); told(kind+', zoomed and recolored', True)
    W._apply_application_palette('Windows Classic', persist=False); p.pump(); wait(); told(kind+', after another theme', True); W._apply_application_palette('Dark', persist=False); p.pump(); wait()
# Hold: a second curve on top; clear; a refused plot of the same type after a good one
pick(0, **one); buttons['azimuth_rect'].click(); wait(); hold = buttons.get('hold') or getattr(W, 'btn_hold', None); print('hold', hold is not None)
if hold is not None: hold.setChecked(True); pick(1, **one); buttons['azimuth_rect'].click(); wait(); told('azimuth with Hold, two curves', True); hold.setChecked(False)
pick(0, **one); buttons['azimuth_rect'].click(); wait(); told('azimuth again', True)
for name, how in (('no frequency chosen', lambda: W.list_freq.clearSelection()), ('no polarization chosen', lambda: W.list_pol.clearSelection()), ('no dataset chosen', lambda: W.table.clearSelection())):
    pick(0, **one); buttons['azimuth_rect'].click(); wait(); how(); p.pump(); buttons['azimuth_rect'].click(); wait(); told(f'azimuth refused, {name}: {say()[:40]}', False)
pick(0, **one); buttons['azimuth_rect'].click(); wait(); W.table.item(0, 0).setText('renamed'); p.pump(); told('azimuth, dataset renamed after it', True)
W._activate_plot_tab('isar'); p.pump(); isar = W._plot_controls_by_tab['isar']; print(sorted(k for k, b in isar.items() if hasattr(b, 'click')))
pick(0, pols='VV', el=0.); isar['isar_image'].click(); p.pump(lambda: W._plot_contexts['isar'].last_plot_mode and jobs_done(), what='image', timeout=40); wait(); told('ISAR image: '+say()[:40], True, 'isar')
ax = W._isar_meshes[0].axes; ax.set_xlim(-1, 1); p.pump(); told('ISAR image, zoomed', True, 'isar')
isar['isar_composite'].click(); wait(); p.pump(jobs_done, what='composite', timeout=60); wait(); told('ISAR composite: '+say()[:40], True, 'isar')
pick(0, pols='VV', el=0.); isar['az_vs_range'].click(); wait(); p.pump(jobs_done, what='range', timeout=60); wait(); told('azimuth against range: '+say()[:40], True, 'isar')
W.list_pol.clearSelection(); p.pump(); isar['isar_image'].click(); wait(); told('ISAR refused, no polarization: '+say()[:40], False, 'isar')
told('the azimuth plot of the other page, still there', True)
print('===', len(bad), 'wrong', bad); done()
