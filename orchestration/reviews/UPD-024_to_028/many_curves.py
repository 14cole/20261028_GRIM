"""Azimuth (Rect), Azimuth (Polar) and Frequency with more and more curves: does the plot keep its size, on screen and in the saved file?

    many_curves.py [WIDTHxHEIGHT] [DPI] [NAME OF THE DATASET]
"""
import os
import sys
from unittest.mock import patch

from window import add, app, button, choose_rows, noise, open_window, pick, settle, work
from PIL import Image
from PySide6.QtWidgets import QFileDialog

size = sys.argv[1] if len(sys.argv) > 1 else '1400x900'
dpi = int(sys.argv[2]) if len(sys.argv) > 2 else 100
name = sys.argv[3] if len(sys.argv) > 3 else 'Baseline'
w = open_window(*(int(n) for n in size.split('x')), dpi)
add(w, *noise(name))
if button(w, 'auto_plot').isChecked():
    button(w, 'auto_plot').click()
choose_rows(w, 0)
for kind, curves, along in (('azimuth_rect', w.list_freq, w.list_az), ('azimuth_polar', w.list_freq, w.list_az), ('frequency', w.list_az, w.list_freq)):
    for count in (1, 8, 16, 24, 41):
        along.selectAll()
        pick(curves, range(count)), pick(w.list_elev, [0]), pick(w.list_pol, [0])
        settle(w, .3)
        button(w, kind).click()
        settle(w, .3)
        w.plot_canvas.draw()
        ax = w.plot_figure.axes[0]
        box, whole, legend = ax.get_window_extent(), w.plot_figure.bbox, ax.get_legend().get_window_extent()
        saved = str(work / f'{kind}_{count}.png')
        with patch.object(QFileDialog, 'getSaveFileName', staticmethod(lambda *_, **__: (saved, ''))):
            w._export_plot()
        bad = '  <-- SQUEEZED' if box.height < .5 * whole.height or box.width < .5 * whole.width and ax.name != 'polar' else ''
        print(f'{kind:12s} {count:2d} curves: axes {box.width:4.0f} x {box.height:3.0f} of {whole.width:.0f} x {whole.height:.0f}, '
              f'legend {legend.width:4.0f} x {legend.height:4.0f}, saved file {Image.open(saved).size}{bad}')
sys.stdout.flush()
os._exit(0)
