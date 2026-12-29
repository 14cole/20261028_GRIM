import sys
exec(open(__import__('pathlib').Path(__file__).with_name('plot_hold_base.py'), encoding='utf-8').read().split("window.table.setCurrentCell(0, 0); rows(0)")[0])
C = window._plot_controls_by_tab['plotting']
def ready2(): return not getattr(window, '_ordinary_plot_pending', False)
def press(role): C[role].click(); p.pump(ready2); p.pump()
rows(0); sel(window.list_freq, None); sel(window.list_az, [0, 1, 2, 3, 4]); press('frequency'); C['hold'].click(); p.pump()
sel(window.list_az, [9, 10, 11, 12, 13]); press('frequency')
sel(window.list_az, [18, 19, 20, 21, 22]); press('frequency')
leg = window.plot_ax.get_legend()
print('Frequency plot, three sectors held:'); [print('  ', t.get_text().replace('\n', ' ')) for t in leg.get_texts()]
print('   curves', [np.round(np.asarray(l.get_ydata())[:3], 2) for l in window.plot_ax.lines if not l.get_label().startswith('_')], 'title', window.plot_ax.get_title(), '| status', status()[:200])
C['hold'].click(); C['pbp'].click(); p.pump(ready2)
print('pbp', C['pbp'].isChecked())
p.problems.clear(); p.finish()
