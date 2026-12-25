"""How long one drawing of each plot takes: ../UPD-024_to_028/run.sh CHECKOUT ../UPD-062/draw_time.py. Compare with main. Half a minute."""
import sys
import time
from pathlib import Path

sys.path[1:1] = [str(Path(__file__).resolve().parent.parent / 'UPD-024_to_028')]
import numpy as np
from window import add, choose_rows, noise, open_window, settle

window = open_window(1550, 900)
for seed in (1, 2):
    add(window, *noise(f'set {seed}', seed=seed))
for name, rows in (('azimuth_rect', 2), ('frequency', 2), ('waterfall', 1), ('compare', 2), ('cdf', 2), ('range_freq', 1)):
    choose_rows(window, *range(rows))
    for listing in (window.list_az, window.list_freq):
        listing.selectAll()
    if name in ('azimuth_rect', 'compare', 'cdf'):
        window.list_freq.select_rows([0], clear=True)
    getattr(window, f'_plot_{name}')()
    settle(window, .4)
    times = []
    for _ in range(25):
        began = time.perf_counter(); window.plot_canvas.draw(); times.append(1e3 * (time.perf_counter() - began))
    print(f'{name:13s} {np.median(times):6.1f} ms, fastest {min(times):6.1f}')
