"""UPD-141: I/Q overlay A / B and I/Q difference A − B at common samples without data, in the real window.

    WORK=EMPTY_FOLDER PYTHONPATH=orchestration/checks:CHECKOUT:CHECKOUT/tools/GHOST python iq_without_data.py PICTURES [PART ...]

says=AXIS:VIEW  every pair of twelve files that lack data or phase at some or all samples, in one view (overlay or difference)
            and all three display scalings, with all samples and (half of the pairs) in a region: what the line above the
            plot says, and which points are drawn
selected    the same with samples of A that are selected in Parameters
random=N    N random changes of the files, the view, the axis, the scaling, the region, the linked plots, the legend, Hold and the theme
looks       pictures: all four themes, linked plots, and long names in a low window
others      what the other I/Q views say about a dataset without data (only printed)

What is right comes from the samples of the files, not from GRIM. The files are those of UPD-140/empty_residual.py.
"""
import os
import sys
from pathlib import Path

HERE_ = Path(__file__).resolve().parent
mine_, sys.argv[2:] = sys.argv[2:] or ['says=frequency:overlay', 'says=frequency:difference', 'says=azimuth:overlay', 'says=azimuth:difference', 'selected', 'random=150', 'looks', 'others'], ['none']
__file__ = str(HERE_.parent / 'UPD-140' / 'empty_residual.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\n\nfigure = window.plot_figure')[0], __file__, 'exec'), globals())
from matplotlib.collections import PathCollection
OVERLAY, DIFFERENCE, SCALES = 'I/Q overlay A / B', 'I/Q difference A − B', ('native', 'common_peak', 'phase_only')
figure = window.plot_figure
controls = analysis.iq_controls
usual = {}


def scale_(name):
    controls.scale_combo.setCurrentIndex(controls.scale_combo.findData(name))
    calm()


def linked_(on):
    controls.linked_checkbox.setChecked(on)
    calm()


def wanted(a, b, axis, view, scaling, taken=None, region=None):
    """What the line has to say, or None for the usual line, and the samples of each series that can be drawn."""
    rows = np.arange(len(a.axes[axis])) if taken is None else np.asarray(taken)
    pairs = [(n, m) for n in rows for m in np.flatnonzero(np.abs((b.axes[axis] - a.axes[axis][n] + 180.) % 360. - 180.) < 1e-9)]
    where = ' among the selected samples' if len(rows) < len(a.axes[axis]) else ''
    inside = [(n, m) for n, m in pairs if region is None or region[0] <= a.axes[axis][n] <= region[1]]
    if not inside:
        return f'Analysis unavailable: {a.name} and {b.name} have no common {axis}{where + (" in the region" if pairs else "")}, so there is nothing to compare.', None
    where += ' in the region' if region is not None else ''
    phase_only = scaling == 'phase_only'
    # A zero is a value. Only a view of directions alone has no place for it.
    drawn = {'field'} if view == OVERLAY and phase_only else {'field', 'zero'}
    value = lambda file, n: file.size[n] * np.exp(1j * file.phase[n]) if file.have[n] == 'field' else 0j
    in_a, in_b = [n for n, _ in inside if a.have[n] in drawn], [m for _, m in inside if b.have[m] in drawn]
    both = [(n, m) for n, m in inside if a.have[n] in drawn and b.have[m] in drawn]
    peak = max([abs(value(file, n)) for file, ns in ((a, [n for n, _ in inside]), (b, [m for _, m in inside])) for n in ns], default=0.) or 1.
    fields = [[value(a, n) for n in in_a], [value(b, m) for m in in_b]] if view == OVERLAY else [[value(a, n) - value(b, m) for n, m in both]]
    fields = [np.array([z / abs(z) if phase_only else z / peak if scaling == 'common_peak' else z for z in each if not phase_only or abs(z) > 0], complex) for each in fields]
    if (in_a and in_b) if view == OVERLAY else both:
        return None, fields
    lacks = {}
    for file, rows_, seen in (a, [n for n, _ in inside], in_a), (b, [m for _, m in inside], in_b):
        if not seen:
            lacks.setdefault('data' if {file.have[n] for n in rows_} == {'none'} else 'phase', []).append(file.name)
    if not lacks:
        return f'{a.name} and {b.name} have no usable phase at the same {axis}{where}, so there is nothing to compare.', fields
    said = ' and '.join(f'{" and ".join(names)} {"has" if len(names) == 1 else "have"} no {what}' for what, names in lacks.items())
    return f'{said} at the common {"frequencies" if axis == "frequency" else axis + "s"}{where}, so there is nothing to compare.', fields


def points_():
    """The points that are drawn for A (circles) and for B (triangles)."""
    found = {True: np.empty(0, complex), False: np.empty(0, complex)}
    for each in figure.axes[0].collections:
        if isinstance(each, PathCollection):
            xy = np.asarray(each.get_offsets(), float)
            found[len(each.get_paths()[0].vertices) > 10] = xy[:, 0] + 1j * xy[:, 1]
    return found[True], found[False]


def the_same(drawn, want):
    near = lambda one, many: np.abs(many - one).min() if len(many) else np.inf
    return len(drawn) == len(want) and all(near(z, drawn) < 1e-9 for z in want) and all(near(z, want) < 1e-9 for z in drawn)


def check(a, b, axis, view, scaling, taken=None, region=None, linked=False):
    want, fields = wanted(a, b, axis, view, scaling, taken, region)
    said, wrong = analysis.summary.text(), list(errors)
    errors.clear()
    if said != (want or usual[view, scaling]):
        wrong.append(f'says {said!r} and not {want or usual[view, scaling]!r}')
    colored = bool(analysis.summary.property('unavailable'))
    if colored != (fields is None):
        wrong.append(f'the line is {"colored" if colored else "not colored"}')
    if fields is None:
        if figure.axes and any(len(ax.lines) or len(ax.collections) for ax in figure.axes):
            wrong.append('there is still a plot')
    else:
        drawn = points_()
        for name, have, need in zip('AB' if view == OVERLAY else ('A − B',), drawn, fields):
            if not the_same(have, need):
                wrong.append(f'{name} has {len(have)} points and not {len(need)}, or others')
        if len([ax for ax in figure.axes if ax.get_label() != '<colorbar>']) != (3 if linked else 1):
            wrong.append(f'{len(figure.axes)} axes')
        entry = figure.axes[0].get_legend()
        if window.chk_plot_legend.isChecked() and view == OVERLAY and (entry is None or len(entry.get_texts()) != 2):
            wrong.append('the legend does not list A and B')
        table = analysis._panels['phase'][2]
        counts = [table.item(row, 1).text() for row in range(table.rowCount()) if table.item(row, 0).text() == 'Native I/Q samples']
        if counts != [str(len(each)) for each in fields]:
            wrong.append(f'Results counts {counts}, and not {[len(each) for each in fields]}')
    return wrong, want


def ready(axis):
    fill(axis)
    window.chk_plot_legend.setChecked(True)
    choose(analysis.dataset_combo, 'full')
    choose(analysis.reference_combo, 'other')
    for view in OVERLAY, DIFFERENCE:
        page('phase', view)
        for scaling in SCALES:
            scale_(scaling)
            usual[view, scaling] = analysis.summary.text()
    say(len(set(usual.values())) == 4 and not any('nothing' in text or 'unavailable' in text for text in usual.values()), f'{axis}, the usual lines: {sorted(set(usual.values()))}')


def says_iq(what):
    axis, _, only = what.partition(':')
    ready(axis)
    n, count, sentences = COUNT[axis], dict(states=0, wrong=0, without=0), set()
    step = np.diff(files[0].axes[axis])[0]
    bounds = files[0].axes[axis][1] - step * .3, files[0].axes[axis][n // 2 - 2] + step * .3       # In the first half.
    for view in {'overlay': [OVERLAY], 'difference': [DIFFERENCE]}.get(only, [OVERLAY, DIFFERENCE]):
        page('phase', view)
        for scaling in SCALES:
            scale_(scaling)
            for region in None, bounds:
                for i, a in enumerate(files):
                    chosen = [b for j, b in enumerate(files) if b is not a and (region is None or (i + j) % 2)]
                    choose(analysis.dataset_combo, a.name)
                    set_region(a, axis, region)                  # Each dataset A has a region of its own.
                    for b in chosen:
                        choose(analysis.reference_combo, b.name)
                        wrong, want = check(a, b, axis, view, scaling, None, region)
                        count['states'] += 1
                        count['without'] += want is not None
                        sentences.add((want or '').replace(a.name, 'A').replace(b.name, 'B'))
                        if wrong:
                            count['wrong'] += 1
                            print(f'WRONG {axis}, {view}, {scaling}, {a.name} and {b.name}{", in a region" if region else ""}: ' + '; '.join(str(each)[-300:] for each in wrong[:4]), flush=True)
                    set_region(a, axis, None)
    say(not count['wrong'], f'{what}: {count}')
    print(len(sentences), 'different sentences:', *sorted(sentences), sep='\n  ', flush=True)


def selected_():
    """Samples that are selected in Parameters count for A if it is the active dataset."""
    axis = 'frequency'
    ready(axis)
    n, count = COUNT[axis], dict(states=0, wrong=0, without=0)
    taken = np.arange(n // 2 + 1, n)
    listing = listing_of(axis)
    listing.clearSelection()
    texts = [float(listing.item(each).text().split()[0]) for each in range(listing.count())]
    for each in taken:
        listing.item(int(np.argmin(np.abs(np.asarray(texts) - files[0].axes[axis][each])))).setSelected(True)
    update()
    sweep(axis)
    a, step = files[0], np.diff(files[0].axes[axis])[0]
    choose(analysis.dataset_combo, a.name)
    for region in None, (a.axes[axis][n // 2 - 3] - step * .3, a.axes[axis][n // 2 + 4] + step * .3):
        set_region(a, axis, region)
        for view in OVERLAY, DIFFERENCE:
            page('phase', view)
            for scaling in SCALES:
                scale_(scaling)
                for b in files[1:]:
                    choose(analysis.reference_combo, b.name)
                    wrong, want = check(a, b, axis, view, scaling, taken, region)
                    count['states'] += 1
                    count['without'] += want is not None
                    if wrong:
                        count['wrong'] += 1
                        print(f'WRONG selected samples, {view}, {scaling}, {b.name}{", in a region" if region else ""}: ' + '; '.join(str(each)[-300:] for each in wrong[:4]), flush=True)
    set_region(a, axis, None)
    say(not count['wrong'], f'samples selected in Parameters: {count}')


def random_(number):
    seed = int(os.environ.get('SEED', 1))
    rng = np.random.default_rng(seed)
    axis = 'frequency'
    ready(axis)
    now, regions = dict(view=DIFFERENCE, scaling='phase_only', linked=False, hold=False), {}           # Each dataset A has a region of its own.
    count, done = dict(steps=0, without=0, unavailable=0, wrong=0), []
    for step in range(number):
        kind = str(rng.choice(['A', 'A', 'A', 'B', 'B', 'B', 'view', 'scale', 'region', 'linked', 'legend', 'hold', 'theme', 'page', 'update', 'coordinate', 'plot']))
        if kind in 'AB':
            choose(analysis.dataset_combo if kind == 'A' else analysis.reference_combo, files[int(rng.integers(len(files)))].name)
        elif kind == 'view':
            now['view'] = str(rng.choice([OVERLAY, DIFFERENCE]))
            page('phase', str(rng.choice(['Magnitude + phase', 'I/Q trajectory', 'Phase residual A − B', 'Frequency phase-slope fit'])))
            page('phase', now['view'])
        elif kind == 'scale':
            now['scaling'] = str(rng.choice(SCALES))
            scale_(now['scaling'])
        elif kind == 'region':
            values = files[0].axes[axis]
            first, last = sorted(rng.choice(len(values), 2, replace=False))
            region = None if rng.random() < .5 else (values[first] - .05, values[last] + .05)
            set_region(files[0], axis, region)
            regions[analysis.dataset_combo.currentText()] = region
        elif kind == 'linked':
            now['linked'] = not now['linked']
            linked_(now['linked'])
        elif kind == 'legend':
            window.chk_plot_legend.setChecked(not window.chk_plot_legend.isChecked())
        elif kind == 'hold':
            now['hold'] = not now['hold']
            hold(now['hold'])
        elif kind == 'theme':
            window._apply_application_palette(str(rng.choice(['Dark', 'Neutral Dark', 'Colorful', 'Windows Classic'])), persist=False)
        elif kind == 'page':
            page('polarization')
            page('phase', now['view'])
        elif kind == 'update':
            update()
        elif kind == 'coordinate':
            controls.coordinate.setValue(float(rng.uniform(7.9, 12.1)))
        elif kind == 'plot':                        # An ordinary plot over frequency takes the place of the analysis for a moment.
            window._plot_controls_by_tab['plotting']['frequency'].click()
            calm()
            page('phase', now['view'])
        calm()
        by_name = {file.name: file for file in files}
        a, b = by_name[analysis.dataset_combo.currentText()], by_name[analysis.reference_combo.currentText()]
        done.append(kind)
        count['steps'] += 1
        if a is b:
            continue
        wrong, want = check(a, b, axis, now['view'], now['scaling'], None, regions.get(a.name), now['linked'])
        count['without'] += want is not None and 'unavailable' not in want
        count['unavailable'] += want is not None and 'unavailable' in want
        if wrong:
            count['wrong'] += 1
            print(f'WRONG step {step} ({", ".join(done[-4:])}), {now}, {a.name} and {b.name}: ' + '; '.join(str(each)[-300:] for each in wrong[:4]), flush=True)
            window.grab().save(str(pictures / f'wrong, seed {seed}, step {step}.png'))
    say(not count['wrong'], f'random use, seed {seed}: {count}')
    hold(False)
    linked_(False)


def looks_iq():
    ready('frequency')
    scale_('native')
    for theme in 'Dark', 'Neutral Dark', 'Colorful', 'Windows Classic':
        window._apply_application_palette(theme, persist=False)
        choose(analysis.dataset_combo, 'full')
        for view, name, linked in (OVERLAY, 'empty', False), (OVERLAY, 'levels', True), (DIFFERENCE, 'empty', False), (DIFFERENCE, 'levels', True):
            page('phase', view)
            linked_(linked)
            choose(analysis.reference_combo, name)
            wrong, want = check(files[0], next(file for file in files if file.name == name), 'frequency', view, 'native', None, None, linked)
            say(not wrong and want, f'{theme}, {view}{", linked" if linked else ""}, {name}: {"; ".join(wrong) or want}')
            window.grab().save(str(pictures / f'{theme}, {view[4:7]}, {name}.png'))
        linked_(False)
    window._apply_application_palette('Dark', persist=False)


def others_():
    ready('frequency')
    scale_('native')
    for name in 'empty', 'levels', 'zeros':
        choose(analysis.dataset_combo, name)
        for view in 'Magnitude + phase', 'I/Q trajectory', 'I/Q phase / delay compensation', 'I/Q repeated runs', 'Frequency phase-slope fit':
            page('phase', view)
            curves_ = sum(int(np.isfinite(np.asarray(line.get_ydata(), float)).any()) for ax in figure.axes for line in ax.lines)
            print(f'     {name}, {view}: {analysis.summary.text()!r}, {curves_} curves with samples', flush=True)


for part in mine_:
    name, _, number = part.partition('=')
    try:
        {'says': says_iq, 'random': lambda text: random_(int(text))}[name](number) if number else {'selected': selected_, 'looks': looks_iq, 'others': others_}[name]()
    except Exception:
        say(False, f'{part}: {traceback.format_exc()[-1200:]}')
print(bad, 'WRONG', flush=True)
from probe_kit import leave
window._confirm_python_script_close = lambda *_: True
leave(0)
