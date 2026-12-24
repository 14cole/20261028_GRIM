"""Do the numbers of axes and color bars follow the tick step under random use of the real window?

One rule, checked after every action: while a step box shows 0, the axis or color bar chooses its numbers in the way it did when it was drawn
without a step. Otherwise its numbers stand at multiples of the step. Actions: steps entered and set back to 0, limits, all kinds of Fit, color limits, one or several color
bars, drawing anew, another window size. Exits 1 on any fault. Run it with run.sh, or as orchestration/reviews/UPD-054/tick_steps.py
[SEED [ACTIONS PER PLOT]] [PLOT,PLOT] with the checkout on PYTHONPATH.
"""
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028'), str(HERE.parents[1] / 'checks')]
import probe_kit
from window import RcsGrid, UNITS, add, choose_rows, open_window, pick, settle

given = [int(value) for value in sys.argv[1:] if value.isdigit()]
chosen = [name for value in sys.argv[1:] if '_' in value and '/' not in value for name in value.split(',')]
seed, actions = given + [1, 25][len(given):]
rng, window, count, examples = np.random.default_rng(seed), open_window(), Counter(), []
for controls in window._plot_controls_by_tab.values():
    if 'auto_plot' in controls and controls['auto_plot'].isChecked():
        controls['auto_plot'].click()

azimuth, frequency = np.arange(-20., 21.), np.linspace(8., 12., 21)
turn = 40 * np.radians(azimuth)[:, None, None, None] * frequency[:, None]
for name, part in (('a', .5), ('b', .8)):
    add(window, RcsGrid(azimuth, [-1., 0., 1.], frequency, ['HH', 'VV'], units=UNITS,
                        rcs=np.repeat(np.repeat(np.exp(1j * turn) + part, 3, axis=1), 2, axis=3) * [1, 1.3]), name)
window.analysis_controls._sector_boxes = [dict(name=name, azimuth_band=band, frequency_band=(8e9, 12e9)) for name, band in (('left', (-20., 0.)), ('right', (0., 20.)))]
STEP = {name: getattr(window, f'spin_plot_{name}step') for name in 'xyz'}
own = {}


def parts():
    """Every axis and color bar with the letter of its step box."""
    panels = window.plot_axes or [window.plot_ax]
    return ([(letter, getattr(axes, f'{letter}axis'), f'panel {i + 1} {letter}') for i, axes in enumerate(panels) for letter in 'xy']
            + [('z', bar, f'color bar {i + 1}') for i, bar in enumerate(window.plot_colorbars or [])])


def locator(part):
    return part.get_major_locator() if hasattr(part, 'get_major_locator') else part.locator


def plot(name):
    """Draw the plot anew without any step, and remember how its axes choose their numbers."""
    for spin in STEP.values():
        spin.blockSignals(True); spin.setValue(0.); spin.blockSignals(False)
    getattr(window, f'_plot_{name}')()
    settle(window, .15)
    while getattr(window, '_isar_busy', False):
        settle(window, .05)
    own.clear()
    own.update({label: type(locator(part)) for _letter, part, label in parts()})


def check(what):
    settle(window, .03)
    window.plot_canvas.draw()
    for letter, part, label in parts():
        step, now = STEP[letter].value(), locator(part)
        if label not in own:
            continue
        count['checked'] += 1
        if step == 0:
            fault = '' if type(now) is own[label] else f'the step is 0, but its numbers stay at {np.round(now(), 3).tolist()[:8]}'
        else:
            places = np.asarray(part.get_majorticklocs() if hasattr(part, 'get_majorticklocs') else part.get_ticks(), float)
            polar = window.last_plot_mode == 'azimuth_polar' and letter == 'x'
            places = np.degrees(places) if polar else places
            fault = '' if len(places) < 2 or np.allclose(np.diff(np.sort(places)), step, rtol=1e-6, atol=1e-9 + 1e-3 * step) else f'step {step:g}, but numbers at {np.round(places, 3).tolist()[:8]}'
            count['with a step'] += 1
        if fault:
            count['FAULTS'] += 1
            examples.append(f'{window.last_plot_mode}, {label}, after {what}: {fault}')


def span(letter):
    if letter == 'z':
        bars = window.plot_colorbars or []
        low, high = bars[0].mappable.get_clim() if bars else (0., 1.)
    else:
        low, high = (getattr(window, f'spin_plot_{letter}{end}').value() for end in ('min', 'max'))
    return low, high


def act(name):
    letter = str(rng.choice(list('xyzz' if window.plot_colorbars else 'xy')))
    low, high = span(letter)
    kind = rng.choice(['step', 'step', 'step', 'zero', 'zero', 'limits', 'fit', 'fit x', 'fit y', 'anew', 'size', 'shared'])
    if kind == 'step' and high > low:
        STEP[letter].setValue((high - low) / rng.uniform(2, 12))
    elif kind == 'zero':
        STEP[letter].setValue(0.)
    elif kind == 'limits' and letter != 'z' and name != 'azimuth_polar':
        ends = np.sort(rng.uniform(low - .3 * (high - low), high + .3 * (high - low), 2))
        getattr(window, f'spin_plot_{letter}min').setValue(ends[0]); getattr(window, f'spin_plot_{letter}max').setValue(ends[1])
    elif kind == 'fit':
        window._fit_both()
    elif kind in ('fit x', 'fit y'):
        getattr(window, f'_fit_{kind[-1]}')()
    elif kind == 'anew':
        plot(name)
    elif kind == 'size':
        window.resize(int(rng.integers(1000, 1900)), int(rng.integers(650, 1000)))
    elif kind == 'shared':
        window.chk_colorbar_shared.setChecked(not window.chk_colorbar_shared.isChecked())
        plot(name)
    return f'{kind} {letter}' if kind in ('step', 'zero', 'limits') else kind


for name, rows, elevations in (('azimuth_rect', 2, 1), ('azimuth_polar', 2, 1), ('frequency', 2, 1), ('elevation_sweep', 2, 3), ('cdf', 2, 1), ('sector_stats', 2, 1), ('range_freq', 1, 1),
                               ('compare', 2, 1), ('delta_map', 2, 1), ('waterfall', 1, 1), ('az_vs_range', 1, 1), ('isar_image', 1, 1), ('isar_composite', 1, 1)):
    if chosen and name not in chosen:
        continue
    choose_rows(window, *range(rows))
    pick(window.list_pol, range(window.list_pol.count()))
    pick(window.list_az, [20] if name in ('frequency', 'elevation_sweep') else range(window.list_az.count()))
    pick(window.list_freq, [10] if name in ('azimuth_rect', 'azimuth_polar', 'elevation_sweep', 'compare') else range(window.list_freq.count()))
    pick(window.list_elev, range(3) if elevations == 3 else [0])
    plot(name)
    if window.last_plot_mode != name:
        count['FAULTS'] += 1; examples.append(f'{name} was not drawn: {window.status.currentMessage()}')
        continue
    check('drawing')
    history = []
    for _ in range(actions):
        history.append(act(name))
        check(', '.join(history[-3:]))
    count['plots'] += 1
print(dict(count))
print('\n'.join(examples[:25]))
print('ALL RIGHT' if not count['FAULTS'] else f"WRONG: {count['FAULTS']}")
probe_kit.leave(1 if count['FAULTS'] else 0)
