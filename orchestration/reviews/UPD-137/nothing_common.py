"""UPD-137: what the line above the plot says when datasets A and B have no sample in common, in the real window.

    WORK=EMPTY_FOLDER PYTHONPATH=CHECKOUT:CHECKOUT/tools/GHOST python nothing_common.py PICTURES [PART ...]

pairs     every pair of files on each axis, in the three views that compare A and B, with all samples and with a region
selected  the same with samples of A selected in Parameters, and with such samples and a region
hold      held curves, then a dataset B without a common sample, then one with some
looks     long names in a low window, in all four themes (pictures)
unusable  common samples without data: only printed

What should be said comes from the coordinates of the files alone, in deg and GHz.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
pattern = HERE.parent / 'UPD-135' / 'kept_choices.py'
asked, sys.argv[2:] = sys.argv[2:] or ['pairs', 'selected', 'hold', 'looks', 'unusable'], ['each']
exec(compile(pattern.read_text(encoding='utf-8').split("\nfor part in parts:")[0], str(pattern), 'exec'), globals())
VIEW = ('Phase residual A − B', 'I/Q overlay A / B', 'I/Q difference A − B')
AZ, EL = np.arange(0., 360., 10.), np.arange(-10., 11., 2.)
LONG = 'sounding rocket with four large fins | second day, run 3 | cable moved to the other side of the turntable'


from PySide6.QtWidgets import QPushButton
apply_options = next(each for each in analysis.findChildren(QPushButton) if each.text() == 'Apply options')


def more_files():
    return {
        'frequency': [File(0, 'base', AZ, EL, GHZ, ('VV', 'HH')), File(1, 'between', AZ, EL, GHZ + .1, ('VV', 'HH')), File(2, 'megahertz', AZ, EL, GHZ, ('VV',), frequency='MHz'),
                      File(3, 'high', AZ, EL, GHZ + 5., ('VV',)), File(4, 'wide steps', AZ, EL, GHZ[::4], ('VV',)), File(5, LONG, AZ, EL, GHZ[1::2], ('VV',))],
        'azimuth': [File(0, 'az base', AZ, EL, GHZ, ('VV', 'HH')), File(1, 'az between', np.r_[0.5, AZ + 5.], EL, GHZ, ('VV',)), File(2, 'az signed', AZ - 180., EL, GHZ, ('VV',)),
                    File(3, 'az radians', AZ - 90., EL, GHZ, ('VV',), angle='rad'), File(4, 'az negative', np.arange(-355., 0., 10.), EL, GHZ, ('VV',))],
        'elevation': [File(0, 'el base', AZ, EL, GHZ, ('VV',)), File(1, 'el between', AZ, EL + 1., GHZ, ('VV',)), File(2, 'el few', AZ, EL[1::3], GHZ, ('VV',))]}


def load(axis, only=None):
    window.table.setRowCount(0)
    settle(window, .05)
    files[:] = [file for file in more_files()[axis] if only is None or file.name in only]
    for row, file in enumerate(files):
        add(window, file.grid, file.name)
        file.grid = window.table.item(row, 0).data(Qt.UserRole)
    window.btn_auto_plot.setChecked(False)
    hold(False)
    select(*(file.name for file in files))
    parameters(azimuth='all', elevation='all', frequency='all')          # A new file has one sample of each selected.


def sweep(axis):
    analysis.axis_combo.setCurrentIndex(analysis.axis_combo.findData(axis))
    calm()


def fixed_place(axis):
    """A place that all files have on the axes that are not shown."""
    for name in 'azimuth', 'elevation', 'frequency':
        if name != axis:
            a = of(analysis._datasets[analysis.dataset_combo.currentIndex()][1])
            shared = [n for n, each in enumerate(a.axes[name]) if all(len(at(file, name, each)) for file in files)]
            analysis.fixed[name].setCurrentIndex(shared[0])
    calm()


def at(file, axis, place):
    away = file.axes[axis] - place
    return np.flatnonzero(np.abs((away + 180.) % 360. - 180. if axis == 'azimuth' else away) < 1e-6)


def expected(a, b, axis, view, taken=None, region=None):
    """What the line must say, or None, and how many samples can be seen."""
    rows = np.arange(len(a.axes[axis])) if taken is None else np.asarray(taken)
    common = [each for each in a.axes[axis][rows] if len(at(b, axis, each))]
    seen = [each for each in common if region is None or min(region) <= each <= max(region)]
    if seen:
        return None, len(seen)
    where = (' among the selected samples' if len(rows) < len(a.axes[axis]) else '') + (' in the region' if common else '')
    return ('Analysis unavailable: ' if view.startswith('I/Q') else '') + f'{a.name} and {b.name} have no common {axis}{where}, so there is nothing to compare.', 0


def newest():
    """The curve that was drawn last. Since UPD-140 an empty one has a label that keeps it out of the legend."""
    return [line for line in window.plot_figure.axes[0].lines if hasattr(line, '_grim_cut')][-1]


def look(a, b, axis, view, what, taken=None, region=None):
    want, number = expected(a, b, axis, view, taken, region)
    said, wrong = analysis.summary.text(), list(errors)
    errors.clear()
    if want is not None and said != want:
        wrong.append(f'says {said!r} and not {want!r}')
    if want is None and ('no common' in said or 'unavailable' in said):
        wrong.append(f'says {said!r}, but {number} samples can be compared')
    colored = bool(analysis.summary.styleSheet() or analysis.summary.property('unavailable'))         # Since UPD-140 a property.
    if colored != (want is not None and view.startswith('I/Q')):
        wrong.append(f'the line is {"colored" if colored else "not colored"}')
    if view.startswith('Phase'):
        points = int(np.isfinite(np.asarray(newest().get_ydata(), float)).sum())
        table = analysis._panels['phase'][2]
        rows = {table.item(row, 0).text(): table.item(row, 1).text() for row in range(table.rowCount())}
        count = rows.get('Common / usable samples', '')
        if points != number or not count.endswith(f'/ {number}'):
            wrong.append(f'{points} points, {count!r} in Results, and not {number}')
    elif want is None:
        shown = analysis._iq_controller._primary if analysis._iq_controller is not None else dict(x=np.empty(0))
        if int(np.isfinite(shown['x']).sum()) < number:
            wrong.append(f'{np.isfinite(shown["x"]).sum()} samples, and not {number}')
    say(not wrong, f'{what}: {"; ".join(wrong) or (want or f"{number} samples")}')
    return want


def set_region(a, axis, region):
    analysis.use_region.setChecked(False)
    if region is not None:
        lo, hi = (each * a.scale(axis) for each in region)
        analysis.region_start.setValue(lo)
        analysis.region_stop.setValue(hi)
        analysis.use_region.setChecked(True)
    apply_options.click()
    calm()


def some_region(a, b, axis, kind):
    """Bounds between the samples of A: around one common sample, or around samples that B does not have."""
    values = np.sort(a.axes[axis])
    step = np.diff(values).min()
    for each in values[1:-1]:
        near_ = [other for other in values if abs(other - each) < step * 1.4]
        has = [bool(len(at(b, axis, other))) for other in near_]
        if (kind == 'with' and any(has)) or (kind == 'without' and not any(has)):
            return each - step * 1.4, each + step * 1.4


def pairs():
    for axis in 'frequency', 'azimuth', 'elevation':
        load(axis)
        page('phase', VIEW[0])
        sweep(axis)
        for a in files:
            choose(analysis.dataset_combo, a.name)
            fixed_place(axis)
            for b in files:
                if b is a:
                    continue
                for view in VIEW:
                    show(view)
                    choose(analysis.reference_combo, b.name)
                    set_region(a, axis, None)
                    look(a, b, axis, view, f'{axis}, {a.name[:12]} and {b.name[:12]}, {view}, all samples')
                    for kind in 'with', 'without':
                        region = some_region(a, b, axis, kind)
                        if region is not None:
                            set_region(a, axis, region)
                            look(a, b, axis, view, f'{axis}, {a.name[:12]} and {b.name[:12]}, {view}, region {region[0]:.4g} to {region[1]:.4g}', region=region)
                set_region(a, axis, None)


def selected():
    for axis in 'frequency', 'azimuth', 'elevation':
        load(axis)
        page('phase', VIEW[0])
        listing = listing_of(axis)
        for number, a in enumerate(files[:3]):
            select(a.name, *(file.name for file in files if file is not a))
            active = of(window.active_dataset)
            values = active.axes[axis] * active.scale(axis)
            texts = [float(listing.item(n).text().split()[0]) for n in range(listing.count())]
            for taken in ([1], [0, 1, 2, 3], [n for n in range(len(values)) if n % 2]):
                taken = [n for n in taken if n < len(values)]
                listing.clearSelection()
                for n in taken:
                    listing.item(int(np.argmin(np.abs(np.asarray(texts) - values[n])))).setSelected(True)
                update()
                sweep(axis)
                choose(analysis.dataset_combo, a.name)
                fixed_place(axis)
                restricted = taken if a.grid is analysis._snapshot_dataset and analysis._selected_sweep_preference else None
                for b in files:
                    if b is not a:
                        for view in VIEW:
                            show(view)
                            choose(analysis.reference_combo, b.name)
                            set_region(a, axis, None)
                            text = f'{axis}, {len(taken)} samples of {active.name[:12]} selected, {a.name[:12]} and {b.name[:12]}, {view}'
                            look(a, b, axis, view, text, restricted)
                            region = some_region(a, b, axis, 'without' if len(taken) > 1 else 'with')
                            if region is not None:
                                chosen = np.arange(len(a.axes[axis])) if restricted is None else np.asarray(restricted)
                                set_region(a, axis, region)
                                look(a, b, axis, view, f'{text}, region {region[0]:.4g} to {region[1]:.4g}', chosen if restricted is not None else None, region)
                                set_region(a, axis, None)


def legend():
    found = [ax.get_legend() for ax in window.plot_figure.axes if ax.get_legend() is not None]
    return [text.get_text().replace('\n', ' ') for text in found[0].get_texts()] if found else None


def hold_():
    load('frequency')
    page('phase', VIEW[0])
    window.chk_plot_legend.setChecked(True)
    a, between, megahertz, high, wide = files[:5]
    choose(analysis.dataset_combo, a.name)
    choose(analysis.reference_combo, megahertz.name)
    sweep('frequency')
    fixed_place('frequency')
    hold(True)
    choose(analysis.reference_combo, wide.name)
    before = [np.array(line.get_xydata()) for line in drawn()]
    say(len(before) == 2, f'two held curves {legend()}')
    choose(analysis.reference_combo, between.name)
    after = [np.array(line.get_xydata()) for line in drawn()]
    look(a, between, 'frequency', VIEW[0], 'Hold, then a dataset B with nothing in common')
    say(all(any(np.array_equal(one, other, equal_nan=True) for other in after) for one in before), f'the held curves are still there; {len(after)} curves, legend {legend()}')
    save('hold, nothing in common')
    choose(analysis.reference_combo, megahertz.name)
    look(a, megahertz, 'frequency', VIEW[0], 'Hold, then a dataset B with all in common')
    print('legend at the end', legend(), len(drawn()), 'curves', flush=True)
    hold(False)
    choose(analysis.reference_combo, between.name)
    look(a, between, 'frequency', VIEW[0], 'Hold off, nothing in common')
    say(len(drawn()) <= 1 and not np.isfinite(newest().get_ydata()).any(), f'{len(drawn())} curve in the legend after Hold is off, {legend()}')
    for view in VIEW[1:]:
        show(view)
        choose(analysis.reference_combo, between.name)
        look(a, between, 'frequency', view, f'{view}, nothing in common')
        choose(analysis.reference_combo, megahertz.name)
        look(a, megahertz, 'frequency', view, f'{view}, all in common')
        choose(analysis.reference_combo, between.name)
        look(a, between, 'frequency', view, f'{view}, nothing in common again')
        save(f'{view}, nothing in common'.replace('/', '-'))


def save(name):
    window.grab().save(str(pictures / f'{name}.png'))


def looks():
    load('frequency')
    window.resize(1100, 700)
    page('phase', VIEW[0])
    sweep('frequency')
    choose(analysis.dataset_combo, 'megahertz')
    set_region(files[2], 'frequency', None)
    for theme in ('Dark', 'Neutral Dark', 'Colorful', 'Windows Classic'):
        window._apply_application_palette(theme, persist=False)
        for view in VIEW[:2]:
            show(view)
            choose(analysis.reference_combo, 'megahertz' if theme == 'none' else 'high')
            choose(analysis.reference_combo, LONG)
            settle(window, .1)
            wide = files[5]
            a = files[2]
            want, number = expected(a, wide, 'frequency', view)
            say(want is None, f'{theme}, {view}: {number} samples in common, {analysis.summary.text()[:80]}')
            choose(analysis.dataset_combo, 'wide steps')
            look(files[4], wide, 'frequency', view, f'{theme}, {view}, a long name')
            line = analysis.summary
            needs, has = line.heightForWidth(line.width()) if line.wordWrap() else line.sizeHint().height(), line.height()
            say(needs <= has + 1 and window.width() <= 1120, f'{theme}, {view}: the line has {line.width()} x {has}, and its text needs {needs}; the window is {window.width()} wide')
            save(f'{theme}, {view}, a long name'.replace('/', '-'))
            choose(analysis.dataset_combo, 'megahertz')
    window._apply_application_palette('Dark', persist=False)
    window.resize(1500, 900)
    settle(window, .2)


def unusable():
    load('frequency', only=('base', 'wide steps'))
    base, wide = files
    field = np.array(base.grid.rcs, dtype=complex)
    field[:, :, ::4, :] = np.nan
    grid = RcsGrid(base.grid.azimuths, base.grid.elevations, base.grid.frequencies, ['VV', 'HH'], rcs=field, units=dict(base.units))
    add(window, grid, 'with gaps')
    select('wide steps', 'with gaps')
    parameters(azimuth='all', elevation='all', frequency='all')
    page('phase', VIEW[0])
    update()
    sweep('frequency')
    for view in VIEW:
        show(view)
        table = analysis._panels['phase'][2]
        print(view, '|', analysis.dataset_combo.currentText(), analysis.reference_combo.currentText(), '|', analysis.summary.text(), '|',
              {table.item(row, 0).text(): table.item(row, 1).text() for row in range(table.rowCount())}.get('Common / usable samples'), flush=True)


for part in asked:
    try:
        {'pairs': pairs, 'selected': selected, 'hold': hold_, 'looks': looks, 'unusable': unusable}[part]()
    except Exception:
        say(False, f'{part}: {traceback.format_exc()[-900:]}')
print(bad, 'WRONG', flush=True)
from probe_kit import leave
leave(0)
