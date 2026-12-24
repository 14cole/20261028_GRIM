"""Delta Map right after Waterfall: does it finish, and what does the status line say?"""
import os
import sys

from window import add, button, choose_rows, noise, open_window, settle

w = open_window()
errors = []
sys.excepthook = lambda kind, value, _: errors.append(f'{kind.__name__}: {value}')
add(w, *noise('A', 17, 1)), add(w, *noise('B', 17, 2))
choose_rows(w, 0, 1)
for listing in (w.list_az, w.list_elev, w.list_freq, w.list_pol):
    listing.selectAll()
settle(w)
for kind in ('delta_map', 'waterfall', 'delta_map'):
    errors.clear()
    button(w, kind).click()
    settle(w, 1.5)
    print(f'{kind:10s} | {w.status.currentMessage()[:90]} | {errors[:1] or "no error"}')
sys.stdout.flush()
os._exit(0)
