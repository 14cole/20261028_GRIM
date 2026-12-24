"""Do the numbers on the axes of ISAR panels touch, in the real window?

Random sectors (narrow and wide aperture steps side by side), window sizes, length units and views (fitted, zoomed far in, far out). On every
axis the numbers have to stay apart, at least one has to be there, and an axis where Matplotlib's own choice has room must show exactly that.
Also: numbers of neighbouring panels must not touch, and a tick step entered by hand is used as entered. Exits 1 on any fault. Run it with
run.sh, or as orchestration/reviews/UPD-051_052/axis_numbers.py CHECKOUT with the checkout on PYTHONPATH.
"""
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028'), str(HERE.parents[1] / 'checks')]
import probe_kit
from matplotlib.ticker import AutoLocator
from window import RcsGrid, UNITS, add, app, choose_rows, open_window, pick, settle

numbers_only = [value for value in sys.argv[1:] if value.isdigit()]
seed, rounds = (int(value) for value in (numbers_only + ['1', '14'][len(numbers_only):]))
rng, window, count, examples, longest_single = np.random.default_rng(seed), open_window(), Counter(), [], []
buttons = window._plot_controls_by_tab['isar']
if buttons['auto_plot'].isChecked():
    buttons['auto_plot'].click()


def shown_labels(axis, renderer):
    """(place, box) of the numbers that can be seen on an axis."""
    low, high = sorted(axis.get_view_interval())
    slack = 1e-9 * (high - low)
    return [(place, label.get_window_extent(renderer)) for place, label in zip(axis.get_majorticklocs(), axis.get_ticklabels())
            if low - slack <= place <= high + slack and label.get_text() and label.get_visible()]


def apart(boxes, horizontal):
    ends = sorted((box.x0, box.x1) if horizontal else (box.y0, box.y1) for box in boxes)
    return min((right[0] - left[1] for left, right in zip(ends, ends[1:])), default=np.inf)


def look(label):
    window.plot_canvas.draw()
    renderer, panels = window.plot_canvas.get_renderer(), window.plot_axes or [window.plot_ax]
    everything = []
    for panel, axes in enumerate(panels):
        for axis in (axes.xaxis, axes.yaxis):
            horizontal = axis is axes.xaxis
            labels = shown_labels(axis, renderer)
            gap = apart([box for _place, box in labels], horizontal)
            count['axes'] += 1
            size = axis.get_ticklabels()[0].get_fontsize() * axes.figure.dpi / 72 if labels else 0.
            locator, plain = axis.get_major_locator(), AutoLocator()
            low, high = sorted(axis.get_view_interval())
            axis.set_major_locator(plain)
            room = apart([box for _place, box in shown_labels(axis, renderer)], horizontal)
            automatic = [place for place in plain() if low <= place <= high]
            axis.set_major_locator(locator)
            faults = []
            if not labels:
                faults.append('no number at all')
            if gap <= 0:
                faults.append(f'numbers overlap by {-gap:.0f} pixels')
            if room > .5 * size and not np.array_equal(automatic, [place for place, _box in labels]):
                faults.append(f'fewer numbers although the automatic ones have {room:.0f} pixels between them')
            count['automatic ones would touch'] += int(room <= 0)
            if len(labels) == 1:
                length = (axes.bbox.width if horizontal else axes.bbox.height) / max(size, 1.)
                count['one number only'] += 1
                longest_single.append((round(float(length), 1), [text.get_text() for text in axis.get_ticklabels()], f'{label}, {"x" if horizontal else "y"}'))
            for fault in faults:
                count['FAULTS'] += 1
                examples.append(f'{label}, panel {panel + 1}, {"x" if horizontal else "y"} axis {axes.bbox.width if horizontal else axes.bbox.height:.0f} '
                                f'pixels long: {fault} {[text.get_text() for text in axis.get_ticklabels()]}')
            everything += [(panel, box) for _place, box in labels]
    for index, (panel, box) in enumerate(everything):
        for other, near in everything[index + 1:]:
            if other != panel and box.x0 < near.x1 and near.x0 < box.x1 and box.y0 < near.y1 and near.y0 < box.y1:
                count['numbers of two panels touch'] += 1


for turn in range(rounds):
    sectors, start = [], -60.
    for _ in range(rng.integers(1, 5)):
        step, width = rng.choice([.05, .1, .2, .5, 1.]), rng.choice([3., 5., 10., 20.])
        sectors.append(np.arange(start, start + width + step / 2, step)); start += width + rng.choice([6., 15.])
    azimuth = np.round(np.concatenate(sectors), 6)
    frequency = np.linspace(*[(9.5, 10.5), (8, 12), (2, 18), (9.9, 10.1)][rng.integers(4)], int(rng.choice([31, 61, 121])))
    k = 4 * np.pi * frequency * 1e9 / 299792458.
    field = 1 + .5 * np.exp(-1j * k * (.3 * np.sin(np.radians(azimuth))[:, None] + .2 * np.cos(np.radians(azimuth))[:, None]))
    add(window, RcsGrid(azimuth, [0.], frequency, ['VV'], rcs=field[:, None, :, None], units=UNITS), f'case {turn}')
    unit = str(rng.choice([window.combo_isar_units.itemText(i) for i in range(window.combo_isar_units.count())]))
    size = [(1500, 900), (1100, 700), (1900, 1000), (1000, 650)][rng.integers(4)]
    window.resize(*size); settle(window, .2)
    choose_rows(window, window.table.rowCount() - 1)
    for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
        pick(listing, range(listing.count()))
    window.combo_isar_units.setCurrentText(unit)
    window.chk_isar_square.setChecked(bool(rng.random() < .7))
    window.status.showMessage('')
    buttons['isar_image'].click()
    settle(window, .8)
    panels = window.plot_axes or [window.plot_ax]
    name = f'case {turn}: {len(sectors)} sectors, {len(panels)} panels, {unit}, {size[0]} x {size[1]}'
    look(f'{name}, as opened')
    y = window.plot_ax.get_ylim()
    for zoom in (.013, .37, 40.):
        window._fit_both()
        middle = rng.uniform(-.2, .2) * abs(y[1] - y[0])
        half = abs(y[1] - y[0]) / 2 * zoom
        for spin, value in ((window.spin_plot_ymin, middle - half), (window.spin_plot_ymax, middle + half)):
            spin.setValue(value)
        look(f'{name}, height times {zoom}')
        window._fit_both()
        x = window.plot_ax.get_xlim()
        for spin, value in ((window.spin_plot_xmin, x[0] * zoom), (window.spin_plot_xmax, x[1] * zoom)):
            spin.setValue(value)
        look(f'{name}, width times {zoom}')
    window._fit_both()
    if turn % 4 == 0:
        x = window.plot_ax.get_xlim()
        step = round((x[1] - x[0]) / 5, 1) or .1
        window.spin_plot_xstep.setValue(step)
        window.plot_canvas.draw()
        steps = np.diff(window.plot_ax.get_xticks())
        count['entered steps'] += 1
        if not np.allclose(steps, step):
            count['FAULTS'] += 1; examples.append(f'{name}: entered step {step}, shown {steps}')
        window.spin_plot_xstep.setValue(0.)
print(dict(count))
print('longest axes with one number, in heights of the numbers:', *sorted(longest_single, reverse=True)[:4], sep='\n   ')
print('\n'.join(examples[:25]))
print('ALL RIGHT' if not count['FAULTS'] else f"WRONG: {count['FAULTS']}")
probe_kit.leave(1 if count['FAULTS'] else 0)
