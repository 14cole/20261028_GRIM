"""UPD-140: Phase residual A − B without a sample that can be compared, in the real window.

    WORK=EMPTY_FOLDER PYTHONPATH=orchestration/checks:CHECKOUT:CHECKOUT/tools/GHOST python empty_residual.py PICTURES [PART ...]

says      every pair of ten files that lack data or phase at some or all samples, over frequency and azimuth, with all
          samples, with selected ones, and in a region: what the line above the plot says, and how many samples are drawn
held=N    N random changes of A and B with Hold: the curves, their names, colors, the legend, the title, and the list of Measure
looks     pictures in all four themes

What is right comes from the samples of the files, not from GRIM.
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
pattern = HERE.parent / 'UPD-137' / 'nothing_common.py'
asked_, sys.argv[2:] = sys.argv[2:] or ['says', 'held=120', 'looks'], ['none']
source = pattern.read_text(encoding='utf-8').replace('Path(__file__).resolve().parent', f'Path({str(pattern.parent)!r})').split('\n\nfor part in asked:')[0]
exec(compile(source, str(pattern), 'exec'), globals())
from matplotlib.colors import to_hex
AZ, F = np.arange(0., 360., 10.), np.linspace(8., 12., 21)
COUNT = {'frequency': len(F), 'azimuth': len(AZ)}


class Case:
    """A file whose samples have a field, only a level, or nothing. ``have`` tells it for each sample of the swept axis."""

    def __init__(self, number, name, have, axis, shift=0., size=None):
        self.number, self.name, self.axis, n = number, name, axis, COUNT[axis]
        self.have = np.array(['field'] * n if have is None else have, dtype=object)
        self.axes = dict(azimuth=AZ + (shift if axis == 'azimuth' else 0.), elevation=np.array([0.]), frequency=F + (shift if axis == 'frequency' else 0.))
        self.units, self.channels = dict(azimuth='deg', elevation='deg', frequency='GHz'), ['VV']
        rng = np.random.default_rng(number)
        self.size, self.phase = np.ones(n) if size is None else np.asarray(size, float), rng.uniform(-3., 3., n)
        field = np.where(self.have == 'field', self.size * np.exp(1j * self.phase), np.nan + 0j)
        field = np.where(self.have == 'zero', 0j, field)
        shape = (1, 1, n) if axis == 'frequency' else (n, 1, 1)
        full = np.broadcast_to(field.reshape(shape), (len(AZ), 1, len(F)))[..., None]
        if np.any(self.have == 'level'):
            power = np.broadcast_to(np.where((self.have == 'field') | (self.have == 'level'), self.size ** 2, np.nan).reshape(shape), (len(AZ), 1, len(F)))[..., None]
            assert not np.any(self.have == 'field')
            self.grid = RcsGrid(self.axes['azimuth'], self.axes['elevation'], self.axes['frequency'], ['VV'], rcs_power=np.array(power), units=dict(self.units))
        else:
            self.grid = RcsGrid(self.axes['azimuth'], self.axes['elevation'], self.axes['frequency'], ['VV'], rcs=np.array(full), units=dict(self.units))

    def scale(self, _axis):
        return 1.

    def text(self, axis, row, digits=9):
        return f'{axis}={self.axes[axis][row]:.{digits}g} {self.units[axis]}'


def cases(axis):
    n = COUNT[axis]
    half, odd = np.arange(n) < n // 2, np.arange(n) % 2 == 1
    only = lambda which, kind='field': np.where(which, kind, 'none').tolist()
    step = 0.2 if axis == 'frequency' else 10.
    weak = np.where(np.arange(n) == 0, 1., 1e-5)
    return [Case(0, 'full', None, axis), Case(1, 'other', None, axis), Case(2, 'empty', only(np.zeros(n, bool)), axis), Case(3, 'levels', ['level'] * n, axis),
            Case(4, 'early', only(half), axis), Case(5, 'late', only(~half), axis), Case(6, 'odd', only(odd), axis), Case(7, 'early levels', only(half, 'level'), axis),
            Case(8, 'zeros', ['zero'] * n, axis), Case(9, 'between', None, axis, shift=step / 2.), Case(10, 'weak but for one', None, axis, size=weak),
            Case(11, 'all but the first', only(np.arange(n) > 0), axis)]


def compared(a, b, axis, taken, region):
    """What can be drawn, and else what the line has to say."""
    rows = np.arange(len(a.axes[axis])) if taken is None else np.asarray(taken)
    pairs = [(n, m) for n in rows for m in np.flatnonzero(np.abs((b.axes[axis] - a.axes[axis][n] + 180.) % 360. - 180.) < 1e-9)]
    where = ' among the selected samples' if len(rows) < len(a.axes[axis]) else ''
    inside = [(n, m) for n, m in pairs if region is None or region[0] <= a.axes[axis][n] <= region[1]]
    if not inside:
        return [], f'{a.name} and {b.name} have no common {axis}{where + (" in the region" if pairs else "")}, so there is nothing to compare.'
    where += ' in the region' if region is not None else ''

    def usable(file, rows_):
        strong = [n for n in rows_ if file.have[n] == 'field']
        top = max((file.size[n] for n in strong), default=0.)
        return {n for n in strong if file.size[n] >= top * 1e-3 * (1 - 1e-9)}         # 60 dB below the peak is the usual limit.
    good_a, good_b = usable(a, [n for n, _ in inside]), usable(b, [m for _, m in inside])
    both = [(n, m) for n, m in inside if n in good_a and m in good_b]
    if both:
        return both, None
    lacks = {}
    for file, rows_ in (a, [n for n, _ in inside]), (b, [m for _, m in inside]):
        kinds = {file.have[n] for n in rows_}
        if 'field' not in kinds:
            lacks.setdefault('phase' if kinds & {'level', 'zero'} else 'data', []).append(file.name)
    if not lacks:
        return [], f'{a.name} and {b.name} have no usable phase at the same {axis}{where}, so there is nothing to compare.'
    said = ' and '.join(f'{" and ".join(names)} {"has" if len(names) == 1 else "have"} no {what}' for what, names in lacks.items())
    return [], f'{said} at the common {"frequencies" if axis == "frequency" else axis + "s"}{where}, so there is nothing to compare.'


def fill(axis):
    window.table.setRowCount(0)
    settle(window, .05)
    files[:] = cases(axis)
    for row, file in enumerate(files):
        add(window, file.grid, file.name)
        file.grid = window.table.item(row, 0).data(Qt.UserRole)
    window.btn_auto_plot.setChecked(False)
    hold(False)
    select(*(file.name for file in files))
    parameters(azimuth='all' if axis == 'azimuth' else 0, frequency='all' if axis == 'frequency' else 0)
    page('phase', 'Phase residual A − B')
    update()
    sweep(axis)


def curves():
    return [line for line in figure.axes[0].lines if hasattr(line, '_grim_cut')]


def visible():
    return [line for line in curves() if np.isfinite(np.asarray(line.get_ydata(), float)).any()]


def holds(line, a, b, both, axis):
    x, y = np.asarray(line.get_xdata(), float), np.asarray(line.get_ydata(), float)
    keep = np.isfinite(y)
    want = np.degrees(np.angle(np.exp(1j * np.array([a.phase[n] - b.phase[m] for n, m in both]))))
    order, other = np.argsort(x[keep]), np.argsort([a.axes[axis][n] for n, _ in both])
    return keep.sum() == len(both) and np.abs(x[keep][order] - a.axes[axis][[n for n, _ in both]][other]).max() < 1e-9 and np.abs(y[keep][order] - want[other]).max() < 1e-6


def look_(a, b, axis, what, taken=None, region=None):
    both, want = compared(a, b, axis, taken, region)
    said, wrong = analysis.summary.text(), list(errors)
    errors.clear()
    if want is not None and said != want:
        wrong.append(f'says {said!r} and not {want!r}')
    if want is None and 'nothing to compare' in said or 'unavailable' in said:
        wrong.append(f'says {said!r}, but {len(both)} samples can be compared')
    line = curves()[-1]
    if want is None and not holds(line, a, b, both, axis):
        wrong.append(f'the curve does not hold the {len(both)} differences')
    if want is not None and np.isfinite(np.asarray(line.get_ydata(), float)).any():
        wrong.append('there is a curve')
    if title().replace('\n', ' ') != f'{a.name} | VV | {others(a, axis)} minus {b.name} | VV | {others(a, axis)}':
        wrong.append(f'the title is {title()!r}')
    say(not wrong, f'{what}: {"; ".join(wrong) or want or f"{len(both)} samples"}')
    return want


def others(file, axis):
    """The place on the other axes, as it stands in the title."""
    rows = {name: analysis.fixed[name].currentIndex() for name in ('azimuth', 'elevation', 'frequency')}
    return ', '.join(file.text(name, rows[name]) for name in ('azimuth', 'elevation', 'frequency') if name != axis)


def says():
    kinds = set()
    for axis in 'frequency', 'azimuth':
        fill(axis)
        n = COUNT[axis]
        first, last = cases(axis)[0].axes[axis][[1, n // 2 - 2]]
        step = np.diff(cases(axis)[0].axes[axis])[0]
        for taken in None, np.arange(n // 2 + 1, n):
            if taken is not None:
                # Samples that are selected in Parameters count for A if it is the active dataset.
                parameters(**{axis: 'all'})
                listing = listing_of(axis)
                listing.clearSelection()
                texts = [float(listing.item(each).text().split()[0]) for each in range(listing.count())]
                for each in taken:
                    listing.item(int(np.argmin(np.abs(np.asarray(texts) - files[0].axes[axis][each])))).setSelected(True)
                update()
                sweep(axis)
            for a in files if taken is None else files[:1]:
                choose(analysis.dataset_combo, a.name)
                for region in (None, (first, last)) if taken is None else (None, (files[0].axes[axis][n // 2 - 3], files[0].axes[axis][n // 2 + 4])):
                    set_region(a, axis, None if region is None else (region[0] - step * .3, region[1] + step * .3))
                    for b in files:
                        if b is not a:
                            choose(analysis.reference_combo, b.name)
                            text = f'{axis}, {a.name} minus {b.name}{"" if taken is None else ", selected samples"}{"" if region is None else ", in a region"}'
                            kinds.add((look_(a, b, axis, text, taken, region and (region[0] - step * .3, region[1] + step * .3)) or '').replace(a.name, 'A').replace(b.name, 'B'))
                set_region(a, axis, None)
    print(len(kinds), 'different sentences:', *sorted(kinds), sep='\n  ', flush=True)


def held_(number):
    seed = int(os.environ.get('SEED', 1))
    rng = np.random.default_rng(seed)
    axis = 'frequency'
    fill(axis)
    window.chk_plot_legend.setChecked(True)
    choose(analysis.dataset_combo, 'full')
    choose(analysis.reference_combo, 'empty')
    hold(True)
    order, count = [], dict(steps=0, empty=0, wrong=0, most=0)
    by_name = {file.name: file for file in files}
    for step in range(number):
        combo = analysis.dataset_combo if rng.random() < .35 else analysis.reference_combo
        if rng.random() < .06:
            hold(False)
            update()         # Only the difference that is chosen now stays.
            hold(True)
            pair = by_name[analysis.dataset_combo.currentText()], by_name[analysis.reference_combo.currentText()]
            order[:] = [pair] if compared(*pair, axis, None, None)[0] else []
        choose(combo, files[int(rng.integers(len(files)))].name)
        a, b = by_name[analysis.dataset_combo.currentText()], by_name[analysis.reference_combo.currentText()]
        both, want = compared(a, b, axis, None, None)
        if (a, b) in order:
            order.remove((a, b))
        if both:
            order.append((a, b))
        else:
            count['empty'] += 1
        wrong, lines = list(errors), visible()
        errors.clear()
        if len(lines) != len(order):
            wrong.append(f'{len(lines)} curves instead of {len(order)}')
        for line, pair in zip(lines, order):
            if not holds(line, *pair, compared(*pair, axis, None, None)[0], axis):
                wrong.append(f'a curve does not hold {pair[0].name} minus {pair[1].name}')
        said = analysis.summary.text()
        if want is not None and said != want:
            wrong.append(f'says {said!r} and not {want!r}')
        shown = legend()
        if (len(lines) >= 2) != (shown is not None) or shown is not None and len(shown) != len(lines):
            wrong.append(f'{len(lines)} curves and the legend {shown}')
        if shown is not None and len(shown) == len(lines):
            for entry, pair in zip(legend_of_lines(lines), order):
                missing = [file.name for file, all_ in ((pair[0], {one.name for one, _ in order}), (pair[1], {two.name for _, two in order})) if len(all_) > 1 and file.name not in entry]
                if missing:
                    wrong.append(f'the entry {entry!r} does not name {missing}')
        of_title = order[-1] if order else (a, b)
        if title().replace('\n', ' ') != f'{of_title[0].name} | VV | {others(a, axis)} minus {of_title[1].name} | VV | {others(a, axis)}':
            wrong.append(f'the title is {title()!r}, and the last curve is {of_title[0].name} minus {of_title[1].name}')
        inks = [to_hex(line.get_color()) for line in lines]
        if len(lines) <= 10 and len(set(inks)) != len(lines):
            wrong.append(f'colors {inks}')
        count['steps'] += 1
        count['most'] = max(count['most'], len(lines))
        if wrong:
            count['wrong'] += 1
            print(f'WRONG step {step}, {a.name} minus {b.name}: ' + '; '.join(str(each)[-300:] for each in wrong[:4]), flush=True)
        if step == number // 2:
            window.grab().save(str(pictures / f'held, step {step}.png'))
    page('measure')
    texts = [analysis.trace_combo.itemText(n) for n in range(analysis.trace_combo.count())]
    say(len(texts) == 1 + len(visible()), f'Measure offers {len(texts) - 1} curves for {len(visible())} on the plot')
    page('phase')
    hold(False)
    say(not count['wrong'], f'random use with Hold, seed {seed}: {count}')


def legend_of_lines(lines):
    """The text of the legend's entry for each curve, found by its color. With more than ten curves, colors repeat."""
    found = [ax.get_legend() for ax in figure.axes if ax.get_legend() is not None][0]
    if len(lines) > 10:
        return [text.get_text().replace('\n', ' ') for text in found.get_texts()]
    by_color = {to_hex(handle.get_color()): text.get_text().replace('\n', ' ') for handle, text in zip(found.legend_handles, found.get_texts())}
    return [by_color.get(to_hex(line.get_color()), '') for line in lines]


def looks_():
    fill('frequency')
    window.chk_plot_legend.setChecked(True)
    for theme in 'Dark', 'Neutral Dark', 'Colorful', 'Windows Classic':
        window._apply_application_palette(theme, persist=False)
        hold(False)
        choose(analysis.dataset_combo, 'full')
        choose(analysis.reference_combo, 'empty')
        look_(files[0], files[2], 'frequency', theme)
        window.grab().save(str(pictures / f'{theme}, nothing.png'))
        choose(analysis.reference_combo, 'other')
        hold(True)
        choose(analysis.reference_combo, 'early')
        choose(analysis.reference_combo, 'levels')
        say(len(visible()) == 2 and len(legend() or ()) == 2, f'{theme}: with Hold, {len(visible())} curves, {legend()}, {title()!r}')
        window.grab().save(str(pictures / f'{theme}, with Hold.png'))
    window._apply_application_palette('Dark', persist=False)
    hold(False)


figure = window.plot_figure
for part in asked_:
    name, _, number = part.partition('=')
    try:
        held_(int(number)) if name == 'held' else {'says': says, 'looks': looks_}[name]()
    except Exception:
        say(False, f'{part}: {traceback.format_exc()[-900:]}')
print(bad, 'WRONG', flush=True)
from probe_kit import leave
window._confirm_python_script_close = lambda *_: True
leave(0)
