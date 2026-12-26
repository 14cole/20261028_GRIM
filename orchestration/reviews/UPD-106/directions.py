"""Two files that number their azimuths differently, in the plots of the real window: is every drawn level that of its direction, and is no shared direction left out?

Every direction has a level of its own (0.1 dB per degree), a direction stored again has 0.03 dB more, and file B lies 3 dB above file A, so a drawn point tells which look
it came from. What must be drawn is worked out here from the angles alone, without GRIM's own functions.

    directions.py [SEED] [SECONDS]
"""
import collections
import sys
import warnings
from probe_kit import leave
from window import *
from GRIM_Backend.plotting.image_analysis import records_from_figure

warnings.simplefilter('ignore')
seed, seconds = int(sys.argv[1]) if len(sys.argv) > 1 else 1, float(sys.argv[2]) if len(sys.argv) > 2 else 50.
rng, right, wrong = np.random.default_rng(seed), collections.Counter(), collections.Counter()
FREQUENCIES, NEAR, B_ABOVE_A = np.linspace(9., 11., 5), 1e-4, 3.


def turned(degrees):
    """The direction, from 0 up to just below 360."""
    return np.mod(np.round(np.asarray(degrees, float), 4), 360.)


def looks(degrees):
    """How often each look's direction was stored before it."""
    seen, times = collections.Counter(), []
    for direction in turned(degrees):
        times.append(seen[direction])
        seen[direction] += 1
    return np.array(times)


def make(degrees, above, unit):
    level = turned(degrees) / 10. + .03 * looks(degrees) + above
    field = np.repeat(np.sqrt(10. ** (level / 10.))[:, None, None, None], len(FREQUENCIES), axis=2).astype(complex)
    stored = np.deg2rad(degrees) if unit == 'rad' else np.asarray(degrees, float)
    if unit == 'rad' and rng.random() < .5:
        stored = np.round(stored, 7)
    return RcsGrid(stored, [0.], FREQUENCIES, ['VV'], field, units=dict(UNITS, azimuth=unit))


def sweep():
    kind = rng.choice(['turn', 'turn', 'closed', 'closed', 'sector', 'sector', 'sector', 'irregular', 'long'])
    step = float(rng.choice([2.5, 5., 5., 10., 7.5]))
    start = float(rng.choice([0., 0., -180., -180., 90., -90., 180., 360., -360., 2.5, -177.5]))
    if kind == 'turn':
        degrees = start + np.arange(0., 360. - 1e-6, step)
    elif kind == 'closed':
        degrees = start + np.arange(0., 360. + 1e-6, step)
    elif kind == 'long':
        degrees = start + np.arange(0., 360. + 5. * rng.integers(2, 40), step)
    elif kind == 'sector':
        degrees = 2.5 * rng.integers(-160, 160) + np.arange(0., 2.5 * rng.integers(8, 140), step)
    else:
        degrees = start + 2.5 * np.sort(rng.choice(144, rng.integers(12, 90), replace=False))
    order = rng.choice(['up', 'up', 'up', 'down', 'mixed'])
    degrees = degrees[::-1] if order == 'down' else rng.permutation(degrees) if order == 'mixed' else degrees
    return degrees, str(kind), str(order)


def selection(degrees):
    """Rows of file A: all, one run, or two runs."""
    order, how = np.argsort(degrees, kind='stable'), rng.random()
    if how < .45 or len(order) < 12:
        return np.sort(order), 'all'
    ends = np.sort(rng.choice(len(order), 4, replace=False))
    chosen = order[ends[0]:ends[1] + 1] if how < .75 else np.r_[order[ends[0]:ends[1] + 1], order[ends[2]:ends[3] + 1]]
    return np.unique(chosen), 'one run' if how < .75 else 'two runs'


def runs(a, rows):
    """First and last number of each selected run of neighbors in file A."""
    axis, ranks = np.sort(a), np.sort(np.searchsorted(np.sort(a), a[rows]))
    parts = np.split(ranks, np.flatnonzero(np.diff(ranks) > 1) + 1)
    return [(axis[part[0]], axis[part[-1]]) for part in parts]


def numbers(direction, a):
    """All numbers that the range of file A has for a direction."""
    low, high = a.min(), a.max()
    first = direction + 360. * np.ceil((low - NEAR - direction) / 360.)
    return np.arange(first, high + NEAR, 360.)


def expected(a, rows, b, *, on_samples):
    """Directions of file B that belong into the plot. ``on_samples``: only at the selected numbers of file A, otherwise anywhere in a selected run."""
    places = runs(a, rows) if not on_samples else [(x, x) for x in a[rows]]
    return {float(d) for d in np.unique(turned(b)) if any(low - NEAR <= n <= high + NEAR for n in numbers(d, a) for low, high in places)}


def judge(name, good, what=''):
    (right if good else wrong)[name] += 1
    if not good and wrong[name] <= 4:
        print('WRONG', name, '|', case, '|', what, flush=True)


def check(name, x, level, a, rows, b, above, *, on_samples, whole):
    """Drawn points (x in the numbers of file A, level in dB) of one file."""
    x, level = np.asarray(x, float), np.asarray(level, float)
    there = np.isfinite(x) & np.isfinite(level)
    x, level = x[there], level[there]
    known = collections.defaultdict(list)
    for direction, times in zip(turned(b), looks(b)):
        known[float(direction)].append(round(float(direction) / 10. + .03 * times + above, 6))
    off = [(round(p, 3), round(v, 4)) for p, v in zip(x, level) if not any(abs(v - one) < 2e-3 for one in known.get(float(turned(p)), ()))]
    judge(name + ': level of its direction', not off, f'{len(off)} of {len(x)} points, such as {off[:3]}')
    judge(name + ': each place once', len(np.unique(np.round(x, 4))) == len(x), 'a place twice')
    places = runs(a, rows)
    outside = [round(p, 3) for p in x if not any(low - NEAR <= p <= high + NEAR for low, high in places)]
    judge(name + ': inside the selection', not outside, f'outside: {outside[:5]}')
    if whole:
        drawn, wanted = {float(d) for d in turned(x)}, expected(a, rows, b, on_samples=on_samples)
        judge(name + ': no shared direction missing', drawn == wanted, f'missing {sorted(wanted - drawn)[:5]}, too many {sorted(drawn - wanted)[:5]} (drawn {len(drawn)}, wanted {len(wanted)})')
        first = {direction: values[0] for direction, values in known.items()}
        if name.endswith('B') and np.ptp(a) < 360. - NEAR:
            other = [(round(p, 3), round(v, 3)) for p, v in zip(x, level) if abs(v - first[float(turned(p))]) > 2e-3]
            judge(name + ': the look stored first', not other, f'{other[:3]}')
    return len(x)


def quiet(window):
    end = time.monotonic() + 15.
    while time.monotonic() < end:
        app.processEvents()
        timer = getattr(window, '_autoplot_timer', None)
        if not (timer is not None and timer.isActive() or getattr(window, '_ordinary_plot_pending', False) or getattr(window, '_isar_busy', False) or window._background_job_active()):
            break
        time.sleep(.003)
    for _ in range(3):
        app.processEvents()


def lines(window, scale=1.):
    """x and y of the curve of each file."""
    found = {}
    for line in window.plot_figure.axes[0].lines:
        name = str(line.get_label())[:1]
        if name in 'AB' and len(line.get_xdata()) > 1 and name not in found:
            found[name] = np.asarray(line.get_xdata(), float) * scale, np.asarray(line.get_ydata(), float)
    return found


window = open_window()
quiet(window)
began, cases = time.monotonic(), 0
while time.monotonic() - began < seconds:
    (a, kind_a, order_a), (b, kind_b, order_b) = sweep(), sweep()
    unit_a, unit_b = (('rad' if rng.random() < .2 else 'deg') for _ in 'ab')
    rows, how = selection(a)
    case = f'A {kind_a} {a.min():g}..{a.max():g} {order_a} {unit_a} n={len(a)}, B {kind_b} {b.min():g}..{b.max():g} {order_b} {unit_b} n={len(b)}, {how}'
    plain = 'long' not in (kind_a, kind_b)
    per_degree = np.pi / 180. if unit_a == 'rad' else 1.
    window.table.setRowCount(0)
    add(window, make(a, 0., unit_a), 'A')
    add(window, make(b, B_ABOVE_A, unit_b), 'B')
    choose_rows(window, 0)
    window.table.setCurrentCell(0, 0, QItemSelectionModel.NoUpdate)
    choose_rows(window, 0, 1)
    pick(window.list_pol, [0]), pick(window.list_elev, [0]), pick(window.list_freq, [0]), pick(window.list_az, rows.tolist())
    quiet(window)
    shared = expected(a, rows, b, on_samples=False)
    cases += 1

    for mode, scale in (('azimuth_rect', 1. / per_degree), ('azimuth_polar', 180. / np.pi)):
        getattr(window, '_plot_' + mode)()
        quiet(window)
        curves = lines(window, scale)
        for name, axis, above in (('A', a, 0.), ('B', b, B_ABOVE_A)):
            if name in curves:
                x, y = curves[name]
                if mode == 'azimuth_polar':  # the polar plot has no number of its own: back to the one of file A
                    x = np.array([next((n for n in numbers(float(turned(p)), a)), p) if np.isfinite(p) else np.nan for p in x])
                    keep = np.unique(np.round(x[np.isfinite(x)], 4), return_index=True)[1]
                    keep = np.flatnonzero(np.isfinite(x))[keep]
                    x, y = x[keep], y[keep]
                    if np.ptp(a) >= 360. - NEAR:
                        continue
                check(f'{mode} {name}', x, y, a, rows, axis, above, on_samples=False, whole=plain)
            elif name == 'B':
                judge(f'{mode} B: left out only if nothing is shared', len(shared) < 2 or not plain, f'{len(shared)} shared directions, status: {window.status.currentMessage()[:140]}')

    pick(window.list_freq, range(len(FREQUENCIES)))
    quiet(window)
    window._plot_waterfall()
    quiet(window)
    drawn = [record.name[:1] for record in records_from_figure(window)]
    every = expected(a, rows, b, on_samples=True) == {float(d) for d in turned(a[rows])}  # a file without one of the selected angles is skipped, as before
    judge('waterfall: a file is there if it has every selected direction', set(drawn) == ({'A', 'B'} if every else {'A'}) or not plain, f'{drawn}: {window.status.currentMessage()[:200]}')
    for record in records_from_figure(window):
        name = record.name[:1]
        axis = record.x if record.x_axis == 'azimuth' else record.y
        values = np.ma.filled(np.ma.asarray(record.values, float), np.nan)
        values = values if record.x_axis == 'azimuth' else values.T
        judge('waterfall: the same at every frequency', float(np.nanmax(np.ptp(values, axis=0))) < 2e-3)
        check(f'waterfall {name}', np.asarray(axis, float) / per_degree, values[0], a, rows, a if name == 'A' else b, 0. if name == 'A' else B_ABOVE_A, on_samples=True, whole=plain)

    pairs = expected(a, rows, b, on_samples=True)
    window._plot_delta_map()
    quiet(window)
    map_ = getattr(window.plot_ax, '_grim_delta_map', None)
    if map_ is not None:
        values = np.ma.filled(np.ma.asarray(map_.delta_db, float), np.nan)
        axis, values = (map_.x, values) if map_.x_axis == 'azimuth' else (map_.y, values.T)
        finite = np.isfinite(values[0])
        x, delta = np.asarray(axis, float)[finite] / per_degree, values[0][finite]
        judge('delta map: difference of one direction', np.all(np.abs(np.abs(delta) - B_ABOVE_A) < .13), f'{[(round(p, 2), round(v, 3)) for p, v in zip(x, delta) if abs(abs(v) - B_ABOVE_A) >= .13][:3]}')
        if plain:
            judge('delta map: every shared direction', {float(d) for d in turned(x)} == pairs, f'{len(set(turned(x)))} of {len(pairs)}')
    elif plain and pairs:
        judge('delta map: drawn', False, window.status.currentMessage()[:140])
    pick(window.list_freq, [0])
    quiet(window)

    window._plot_compare()
    quiet(window)
    chosen = np.sort(a[rows])
    pairs = expected(a, np.flatnonzero((a >= chosen[0]) & (a <= chosen[-1])), b, on_samples=True)  # it takes the whole stretch from the first to the last angle
    if len(pairs) >= 3 and plain:
        curve = next((line for ax in window.plot_figure.axes for line in ax.lines if str(line.get_label()).replace(' ', '') in ('A-B', 'B-A')), None)
        if curve is None:
            judge('RF Compare: drawn', False, window.status.currentMessage()[:140])
        else:
            x, delta = np.asarray(curve.get_xdata(), float) / per_degree, np.asarray(curve.get_ydata(), float)
            x, delta = x[np.isfinite(delta)], delta[np.isfinite(delta)]
            judge('RF Compare: difference of one direction', np.all(np.abs(np.abs(delta) - B_ABOVE_A) < .13), f'{delta[np.abs(np.abs(delta) - B_ABOVE_A) >= .13][:4]}')
            judge('RF Compare: every shared direction', {float(d) for d in turned(x)} == pairs, f'{len(set(turned(x)))} of {len(pairs)}, status {window.status.currentMessage()[:100]}')

    window._plot_cdf()
    quiet(window)
    for name, (levels, share) in lines(window).items():
        axis, above = (a, 0.) if name == 'A' else (b, B_ABOVE_A)
        if not plain:
            continue
        wanted = np.sort([d / 10. + above for d in (expected(a, rows, b, on_samples=False) if name == 'B' else {float(d) for d in turned(a[rows])})])
        steps = np.unique(np.round(share[np.isfinite(share)], 9))
        shown = np.unique(np.round(levels[1:-1], 6))
        judge(f'CDF {name}: levels of the shared directions', len(shown) and abs(shown.min() - wanted.min()) < .07 and abs(shown.max() - wanted.max()) < .07,
              f'{shown.min() if len(shown) else None}..{shown.max() if len(shown) else None}, wanted {wanted.min()}..{wanted.max()}')

    row = int(rng.integers(len(a)))
    pick(window.list_az, [row]), pick(window.list_freq, range(len(FREQUENCIES)))
    quiet(window)
    window._plot_frequency()
    quiet(window)
    curves, direction = lines(window), float(turned(a[row]))
    if direction in set(turned(b).tolist()) and plain:
        if 'B' not in curves:
            judge('frequency sweep B: drawn', False, f'{direction}: {window.status.currentMessage()[:140]}')
        else:
            judge('frequency sweep B: level of its direction', np.all(np.abs(curves['B'][1] - direction / 10. - B_ABOVE_A) < .07), f"{direction}: {curves['B'][1][:2]}")
    elif 'B' in curves:
        judge('frequency sweep B: left out', direction in set(turned(b).tolist()), f'{direction} is not in B')

print(f'seed {seed}: {cases} pairs of files, {sum(right.values())} right, {sum(wrong.values())} wrong')
for name in sorted(set(right) | set(wrong)):
    print('  ', 'WRONG' if wrong[name] else 'right', name, right[name], wrong[name])
leave(0)
