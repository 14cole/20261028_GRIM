"""Every plot type as "copied to a slide" in the PPT tab: the picture for the slide, and is the plot on screen unchanged afterwards?

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-030_to_037/slide_pictures.py OUT_FOLDER [WIDTHxHEIGHT]
"""
import faulthandler
import io
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from window import add, app, button, choose_rows, noise, open_window, pick, settle

faulthandler.dump_traceback_later(120, exit=True)
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
w = open_window(*(int(n) for n in (sys.argv[2] if len(sys.argv) > 2 else '1400x900').split('x')), 100)
for seed, name in ((1, 'Baseline'), (2, 'Coated')):
    add(w, *noise(name, seed=seed))
if button(w, 'auto_plot').isChecked():
    button(w, 'auto_plot').click()
w.main_tabs.setCurrentIndex([w.main_tabs.tabText(i) for i in range(w.main_tabs.count())].index('PPT'))
settle(w)
w.main_tabs.setCurrentIndex(0)
settle(w)
w.analysis_controls.set_sector_settings(boxes=[
    dict(name=n, azimuth_band=b, frequency_band=(8e9, 12e9)) for n, b in (('Front', (-10., 0.)), ('Side', (5., 15.)))])
source, canvas = w.ppt_workspace._figure_source, w.plot_canvas
for kind in ('azimuth_rect', 'azimuth_polar', 'frequency', 'waterfall', 'compare', 'delta_map', 'sector_stats'):
    choose_rows(w, 0, 1)
    w.list_az.selectAll()
    pick(w.list_elev, [0]), pick(w.list_pol, [0])
    w.list_freq.selectAll() if kind in ('waterfall', 'delta_map', 'frequency', 'sector_stats') else pick(w.list_freq, [40])
    settle(w, .3)
    button(w, kind).click()
    settle(w, .8)
    canvas.draw()
    before = np.asarray(canvas.buffer_rgba()).copy()
    try:
        label, plot = source.capture('plotting')
    except ValueError as refusal:
        print(f'{kind:14s} refused: {refusal}')
        continue
    canvas.draw()
    same = np.array_equal(before, np.asarray(canvas.buffer_rgba()))
    picture = Image.open(io.BytesIO(plot.image_png)).convert('RGB')
    picture.save(out / f'{kind}.png')
    edge = np.asarray(picture).astype(int)
    frame = np.concatenate([edge[0], edge[-1], edge[:, 0], edge[:, -1]])
    print(f'{kind:14s} {picture.size}, screen {"unchanged" if same else "CHANGED"}, ink on the frame {np.mean((abs(frame - frame[0]) > 40).any(-1)):.1%} | {label} | {plot.title}')
w.hide()
app.processEvents()
sys.stdout.flush()
import os
os._exit(0)
