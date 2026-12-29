"""Is a figure that is drawn ever called 'not drawn' (or the other way round) after switches, slider steps, auto plot, hold, clear, removal of a dataset?"""
import sys, warnings, numpy as np; warnings.simplefilter('ignore')
exec(open(sys.argv[3]).read().split("full = dict(")[0])
full = dict(az='all', el=[0.], f='all', pol=['VV'])
sels = dict(azimuth_rect=dict(full, f=[10.]), azimuth_polar=dict(full, f=[10.]), frequency=dict(full, az=[0.]), waterfall=full, compare=dict(full, f=[10.]), isar_image=full, az_vs_range=full, delta_map=full)
import time
_w0 = wait
def wait():
    _w0(); t = time.time() + .45
    while time.time() < t: u.p.pump()
    _w0()
def look(): 
    axs = w.plot_figure.axes; return '%d axes %d lines %d meshes' % (len(axs), sum(len(a.lines) for a in axs), sum(len(a.collections) + len(a.images) for a in axs))
def tell(step, page): print('  %-34s %-88s %-28s %s' % (step, state(page), look(), w.status.currentMessage()[:80].replace('\n', ' ')))
for mode in sys.argv[4:]:
    page = 'isar' if mode in ('isar_image', 'az_vs_range') else 'plotting'; w._activate_plot_tab(page); u.p.pump(); u.select('Two', 'One'); c = w._plot_controls_by_tab[page]
    print(mode); u.choose(**sels[mode]); u.draw(mode, page); wait(); tell('drawn', page)
    for name in ('slider',):
        if name not in c: continue
        b = c[name]
        if not b.isEnabled(): print('  %-34s disabled' % name); continue
        b.click(); wait(); tell(name + (' on' if b.isCheckable() and b.isChecked() else ' off/click'), page)
    sl = getattr(w, 'plot_slider', None) or getattr(w, 'slider_plot', None)
    if c.get('slider') is not None and c['slider'].isChecked():
        from PySide6.QtWidgets import QSlider
        for s in w.findChildren(QSlider):
            if s.isVisible() and s.maximum() > s.minimum(): s.setValue(min(s.maximum(), s.value() + 1)); wait(); tell('slider step', page); s.setValue(min(s.maximum(), s.value() + 1)); wait(); tell('slider step', page); break
        c['slider'].click(); wait(); tell('slider off', page)
    if 'auto_plot' in c:
        if not c['auto_plot'].isChecked(): c['auto_plot'].click()
        u.choose(el=[5.]); wait(); u.p.pump(); tell('auto plot, elevation 5', page); u.choose(el=[]); wait(); tell('auto plot, no elevation', page); u.choose(el=[0.]); wait(); tell('auto plot, elevation 0', page); c['auto_plot'].click()
    if 'hold' in c and mode != 'waterfall':
        c['hold'].click(); u.choose(el=[5.]); u.draw(mode, page); wait(); tell('hold, second elevation', page); c['hold'].click(); wait(); tell('hold off', page)
    c['clear'].click(); wait(); tell('clear', page)
