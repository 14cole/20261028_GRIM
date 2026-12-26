"""RF Compare in the real window with files that number their azimuths differently, random levels, missing looks, and a start and end azimuth of its own, also across the seam:
are the average level error, the 95 percent bound, the typical difference and the peak shift those of the directions in the sector, each counted once?

The numbers are worked out here from the angles and levels alone. A direction counts with the first stored look that both files have; where both store it twice under the same
two numbers, -180 is compared with -180 and 180 with 180.

    compare_numbers.py [SEED] [SECONDS]
"""
import re
import sys
import warnings
from probe_kit import leave
from window import *

warnings.simplefilter('ignore')
seed, seconds = int(sys.argv[1]) if len(sys.argv) > 1 else 1, float(sys.argv[2]) if len(sys.argv) > 2 else 45.
rng, right, wrong = np.random.default_rng(seed), 0, 0
turned = lambda degrees: np.mod(np.round(np.asarray(degrees, float), 4), 360.)


def make(degrees, level):
    field = np.repeat(np.sqrt(10. ** (level / 10.))[:, None, None, None], 2, axis=2).astype(complex)
    return RcsGrid(degrees, [0.], [9., 10.], ['VV'], field, units=UNITS)


def sweep():
    step, start = float(rng.choice([5., 10., 15.])), float(rng.choice([0., -180., -180., 90., -90., 360.]))
    degrees = start + np.arange(0., 360. + (1e-6 if rng.random() < .5 else -1e-6), step)
    if rng.random() < .25:
        degrees = degrees[::-1]
    level = rng.uniform(-30., 10., len(degrees))
    if rng.random() < .4:
        level[rng.choice(len(degrees), 3, replace=False)] = np.nan
    if len(degrees) % 2 and rng.random() < .5:  # a first look without data beside its repeat
        level[0] = np.nan
    return degrees, level


def quiet(window):
    end = time.monotonic() + 15.
    while time.monotonic() < end:
        app.processEvents()
        timer = getattr(window, '_autoplot_timer', None)
        if not (timer is not None and timer.isActive() or getattr(window, '_ordinary_plot_pending', False) or window._background_job_active()):
            break
        time.sleep(.003)
    for _ in range(3):
        app.processEvents()


window = open_window()
quiet(window)
began = time.monotonic()
while time.monotonic() - began < seconds:
    (a, level_a), (b, level_b) = sweep(), sweep()
    window.table.setRowCount(0)
    add(window, make(a, level_a), 'A')
    add(window, make(b, level_b), 'B')
    choose_rows(window, 0)
    window.table.setCurrentCell(0, 0, QItemSelectionModel.NoUpdate)
    choose_rows(window, 0, 1)
    pick(window.list_pol, [0]), pick(window.list_elev, [0]), pick(window.list_freq, [0]), window.list_az.selectAll()
    quiet(window)
    window._plot_compare()
    quiet(window)
    whole = rng.random() < .25
    listed = a[np.isfinite(level_a)]  # the list leaves out angles without data
    start, stop = (float(listed.min()), float(listed.max())) if whole else (float(x) for x in rng.choice(a, 2, replace=False))
    if not whole:
        window.spin_compare_az_min.setValue(start)
        window.spin_compare_az_max.setValue(stop)
        window._plot_compare()
        quiet(window)
    # Directions of the sector: up from start to stop, through the seam if stop lies below start.
    width = 360. if stop - start >= 360. - 1e-6 else (stop - start) % 360.
    inside = lambda number: (start - 1e-6 <= number <= stop + 1e-6) if stop >= start else ((number - start) % 360. <= width + 1e-6)
    pairs = []
    for direction in sorted(set(turned(a).tolist()) & set(turned(b).tolist())):
        own = [(number, value) for number, value in zip(a, level_a) if turned(number) == direction and inside(number)]
        other = [(number, value) for number, value in zip(b, level_b) if turned(number) == direction]
        by_number = len(other) > 1 and all(a.min() - 1e-6 <= number <= a.max() + 1e-6 for number, _value in other)  # -180 with -180, and 180 with 180
        first = next((value for _number, value in other if np.isfinite(value)), np.nan)  # an empty first look is filled from its repeat
        both = [(value, dict(other)[number] if by_number else first) for number, value in own]
        both = [(one, two) for one, two in both if np.isfinite(one) and np.isfinite(two)]
        if both:
            pairs.append((direction, *both[0]))
    title = ' '.join(ax.get_title() for ax in window.plot_figure.axes).replace('\n', ' ')
    case = f'A {a[0]:g}..{a[-1]:g} n={len(a)}, B {b[0]:g}..{b[-1]:g} n={len(b)}, sector {start:g}..{stop:g}'
    if len(pairs) < 2:
        continue
    d, la, lb = np.array(pairs).T
    shift = (d[np.argmax(la)] - d[np.argmax(lb)] + 180.) % 360. - 180.
    wanted = [np.mean(np.abs(la - lb)), np.percentile(np.abs(la - lb), 95), np.median(la - lb), shift]
    shown = [re.search(pattern, title) for pattern in (r'Average level error: ([-+0-9.e]+)', r'95% of points within: ([-+0-9.e]+)', r'\(first minus second\): ([-+0-9.e]+)', r'Peak shift: ([-+0-9.e]+)')]
    if None in shown:
        wrong += 1
        print('WRONG', case, 'no numbers:', title[:150], '|', window.status.currentMessage()[:150], flush=True)
        continue
    shown = [float(one[1]) for one in shown]
    good = all(abs(s - w) < .0051 for s, w in zip(shown[:3], wanted[:3])) and abs((shown[3] - wanted[3] + 180.) % 360. - 180.) < 1e-3
    right, wrong = right + good, wrong + (not good)
    if not good and wrong < 7:
        print('WRONG', case, f'{len(pairs)} directions | shown', np.round(shown, 3), 'wanted', np.round(wanted, 3), flush=True)
print(f'seed {seed}: {right} right, {wrong} wrong')
leave(0)
