"""The I/Q views in many states, as pictures: same_pictures.py OUT.npz, and same_pictures.py compare OLD.npz NEW.npz.

With PYTHONPATH, TREE and WORK as run.sh in UPD-024_to_028 sets them. Every view, with and without linked panels, three scalings, one to
six datasets with short and long names, three heights of the window, Hold, the Legend button off and on again, and three themes.
"""
import sys

import numpy as np

if sys.argv[1] == 'compare':
    with np.load(sys.argv[2]) as a, np.load(sys.argv[3]) as b:
        other = [name for name in a.files if name not in b.files or a[name].shape != b[name].shape or (a[name] != b[name]).any()]
        print(f'{len(a.files)} pictures, {len(other)} differ' + ''.join(f'\n   {name}: {int((a[name] != b[name]).any(axis=-1).sum()) if name in b.files and a[name].shape == b[name].shape else "another size"} pixels' for name in other[:40]))
    raise SystemExit

from probe_kit import leave
from window import *

pictures = {}
window = open_window(1100, 850)
f, az = np.linspace(8., 12., 9), np.linspace(-10., 10., 21)
names = ['run 1', 'run 2', 'a much longer name of a dataset, third run of the day', 'run 4 after the offset', 'run 5', 'x']
for number, name in enumerate(names):
    phase = 2. * f * (1. + .02 * number) + .1 * az[:, None] * (1 + number)
    add(window, RcsGrid(az, [0.], f, ['HH', 'VV'], rcs=((1. + .1 * number + .3 * np.cos(az[:, None] / 3.)) * np.exp(1j * phase))[:, None, :, None] * np.array([1., .5j]), units=UNITS), name)


def shot(name):
    settle(window, .03)
    window.plot_canvas.draw()
    pictures[name] = np.asarray(window.plot_canvas.buffer_rgba())[..., :3].copy()


choose_rows(window, 0, 1)
pick(window.list_pol, [0]), pick(window.list_elev, [0]), pick(window.list_az, [3]), window.list_freq.selectAll()
settle(window)
button(window, 'phase_analysis').click()
settle(window, .1)
page = window.inline_analysis
views = [page.phase_view.itemText(k) for k in range(page.phase_view.count()) if page.phase_view.itemText(k).startswith('I/Q')]
legend = window.chk_plot_legend
for theme in ('Dark', 'Windows Classic', 'Colorful'):
    window._apply_application_palette(theme, persist=False)
    for view in views:
        page.phase_view.setCurrentIndex(page.phase_view.findText(view))
        for count in ((1, 2, 6) if theme == 'Dark' else (2,)):
            choose_rows(window, *range(count))
            for linked in (False, True):
                page.iq_controls.linked_checkbox.setChecked(linked)
                for scaling in (range(3) if theme == 'Dark' and count == 2 else (0,)):
                    page.iq_controls.scale_combo.setCurrentIndex(scaling)
                    for height in ((850, 600, 480) if theme == 'Dark' else (850,)):
                        window.resize(1100, height)
                        shot(f'{theme}, {view}, {count} datasets, linked {linked}, scaling {scaling}, height {height}')
                    if theme == 'Dark' and scaling == 0:
                        for on in (False, True):
                            legend.setChecked(not legend.isChecked())
                            shot(f'{theme}, {view}, {count} datasets, linked {linked}, Legend pressed {on}')
        window.resize(1100, 850)
choose_rows(window, 0, 1)
hold = button(window, 'hold')
hold.click()
for rows in ((0, 1), (1, 2), (3, 4)):
    choose_rows(window, *rows)
    shot(f'Hold {rows}')
np.savez(sys.argv[1], **{name.replace('/', '|'): picture for name, picture in pictures.items()})
print(len(pictures), 'pictures', len({picture.tobytes() for picture in pictures.values()}), 'of them different', flush=True)
leave(0)
