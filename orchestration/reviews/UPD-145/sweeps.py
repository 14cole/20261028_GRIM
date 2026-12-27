"""UPD-145: every picture of an exported sweep shows its own step, for every kind of plot, in the real window.

    WORK=EMPTY_FOLDER PYTHONPATH=orchestration/checks:CHECKOUT:CHECKOUT/tools/GHOST python sweeps.py PICTURES [PART ...]

each=plots|phase|polarization|measure
          every kind of plot (or every view of an analysis page), swept over every axis that it has, calculated directly and in the
          background, with ordinary names and with names that contain "updated": each saved picture is compared, dot for dot, with
          the plot that is drawn by hand for the same samples
missing=plots|phase|polarization
          the same with a second dataset that lacks the last two steps: the export ends there and says why, whatever its name is
play      with a calculation in the background, Play goes on when the plot of a step is there, and each plot is that of its step
busy=N    N random steps while the calculation is slow (SEED): slider, Play, views, datasets, other plots, pages, themes, Hold, a removed
          dataset, an export that is canceled; whenever GRIM is idle again, the plot is that of the last choice, and nothing waits
only_a=AXIS   what the views that show only dataset A say about files without data or phase, with all samples and in a region

each=plots:waterfall,compare or each=phase:0,1 takes only these plots, or the views with these numbers.
"""
import io
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

HERE_145 = Path(__file__).resolve().parent
mine_145, sys.argv[2:] = sys.argv[2:] or ['each=plots', 'each=phase', 'each=polarization', 'each=measure', 'missing=plots', 'missing=phase', 'play', 'busy=60', 'only_a=frequency'], ['tools']
only_a_first = any(each.startswith('only_a') for each in mine_145)
if only_a_first:                                    # The files of UPD-140 that lack data or phase.
    sys.argv[2:] = ['none']
    __file__ = str(HERE_145.parent / 'UPD-141' / 'iq_without_data.py')
    exec(compile(Path(__file__).read_text(encoding='utf-8').split('\n\nfor part in mine_:')[0], __file__, 'exec'), globals())
else:
    __file__ = str(HERE_145.parent / 'UPD-138' / 'cleared_plot.py')
    exec(compile(Path(__file__).read_text(encoding='utf-8').split('\n\nfor part in asked:')[0], __file__, 'exec'), globals())
from PIL import Image
from GRIM_Backend.execution import plot_jobs
from GRIM_Backend.plotting.slider import slider_axis_error
from GRIM_Backend.ui.sweep_export import SweepExporter
AXES = 'azimuth', 'elevation', 'frequency'
KINDS = []          # Only these plots, or the views with these numbers.
bar = window.plot_slider
if not only_a_first:            # Sector Stats asks for a box otherwise.
    window.analysis_controls.set_sector_settings(boxes=[dict(name=name, azimuth_band=band, frequency_band=(8e9, 12e9)) for name, band in (('front', (0., 120.)), ('back', (120., 300.)))])


def idle(longest=30.):
    """Nothing is calculated or waits to be drawn."""
    end, quiet = time.monotonic() + longest, 0
    while time.monotonic() < end and quiet < 3:
        app.processEvents()
        calculating = (analysis._analysis_runner.busy or window._background_job_active() or getattr(window, '_ordinary_plot_pending', False)
                       or bar._debounce.isActive() or getattr(window, '_isar_busy', False)
                       or (getattr(window, '_autoplot_timer', None) is not None and window._autoplot_timer.isActive()))
        quiet = 0 if calculating else quiet + 1
        time.sleep(.004)
    settle(window, .05)
    return quiet >= 3


def thresholds(background):
    """Calculate every plot in the background, or as usual."""
    window._plot_async_threshold = 0 if background else 100_000
    analysis._analysis_async_threshold = 0 if background else 25_000


def picture():
    data = io.BytesIO()
    figure.savefig(data, format='png', dpi=figure.dpi)
    data.seek(0)
    with Image.open(data) as source:
        return np.asarray(source.convert('RGB')).copy()


def two_files(names, elevations=((0., 5., 10., 15.),) * 2, azimuths=(np.arange(5., 360., 30.),) * 2, ghz=(np.linspace(8., 12., 9),) * 2, channels=ALL):
    window.table.setRowCount(0)
    settle(window, .05)
    files[:] = [File(n, name, azimuths[n], elevations[n], ghz[n], channels) for n, name in enumerate(names)]
    for row, file in enumerate(files):
        add(window, file.grid, file.name)
        file.grid = window.table.item(row, 0).data(Qt.UserRole)
    window.btn_auto_plot.setChecked(False)
    hold(False)
    window.table.setCurrentCell(0, 0)
    select(*names)


def slide_over(axis):
    if not button_('slider').isChecked():
        button_('slider').click()
    settle(window, .05)
    bar.combo_axis.setCurrentIndex(bar.combo_axis.findData(axis))
    settle(window, .1)


def export(stop_after=None):
    folder = Path(tempfile.mkdtemp(dir=work)) / 'sweep'
    exporter = SweepExporter(window, folder, kind='images', seconds=.1)
    exporter.start()
    began = time.monotonic()
    while not exporter.finished and time.monotonic() < began + 60.:
        app.processEvents()
        if stop_after is not None and time.monotonic() > began + stop_after:
            exporter.progress.cancel()
        time.sleep(.002)
    ended = exporter.finished
    if not ended:
        exporter.cancel()
    idle()
    manifest = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
    shown = []
    for frame in manifest['frames']:
        with Image.open(folder / frame['file']) as image:
            shown.append(np.asarray(image.convert('RGB'))[:-32].copy())
    return (manifest['status'] if ended else 'never ended'), manifest['detail'], [frame['label'] for frame in manifest['frames']], shown


def how_many(axis):
    return bar.slider.maximum() + 1


# For each plot: what the lists have to hold, and a page (analysis views) or a button.
def plot_kinds(which):
    if which == 'plots':
        # The other views need several samples of what they sweep; the slider takes one after another of another axis.
        swept = {'azimuth_rect': 'azimuth', 'azimuth_polar': 'azimuth', 'frequency': 'frequency', 'elevation_sweep': 'elevation', 'waterfall': 'azimuth frequency',
                 'cdf': 'azimuth', 'sector_stats': 'azimuth', 'compare': 'azimuth', 'delta_map': 'azimuth frequency', 'range_freq': 'frequency', 'az_vs_range': 'azimuth frequency'}
        there = window._plot_controls_by_tab['plotting']
        known = {name: needs.split() for name, needs in swept.items() if name in there and (not KINDS or name in KINDS)}
        others_ = [name for name in there if name not in swept]
        print('  controls without a sweep here:', others_, flush=True)
        return [(name, None, needs) for name, needs in known.items()]
    if which == 'measure':
        return [('measure', None, [axis]) for axis in ('azimuth', 'frequency')]
    combo = analysis.phase_view if which == 'phase' else analysis.pol_view
    page(which)
    views = [combo.itemText(n) for n in range(combo.count()) if not KINDS or str(n) in KINDS]
    return [(which, view, [axis]) for view in views for axis in ('frequency', 'azimuth') if not (view == 'Frequency phase-slope fit' and axis == 'azimuth')]


def lists(needs, axis=None, row=0):
    """All samples of the axes that the plot needs, one of the others, and row ``row`` of the slider's axis."""
    parameters(**{name: 'all' if name in needs else (row if name == axis else 1) for name in AXES}, polarization='VV')


def draw(name, view, needs):
    if view is None and name != 'measure':
        button_(name).click()
    elif name == 'measure':
        if analysis.active_key != 'measure' or not analysis.isVisible():
            page('measure')
        update()
        analysis.trace_combo.setCurrentIndex(0)
    else:
        if analysis.active_key != name or not analysis.isVisible():
            page(name)
        combo = analysis.phase_view if name == 'phase' else analysis.pol_view
        if combo.currentText() != view:
            show(view)
        update()
    if name in ('measure', 'phase', 'polarization'):
        wanted_ = needs[0].capitalize()
        if analysis.axis_combo.currentText() != wanted_:
            choose(analysis.axis_combo, wanted_)
    idle()


def each_(which):
    count, kinds_ = dict(sweeps=0, pictures=0, wrong=0), []
    for name, view, needs in plot_kinds(which):
        for axis in AXES:
            if axis in needs or slider_axis_error('engineering_' + name if view is not None or name == 'measure' else name, axis):
                continue
            truth = []
            for names in (('one', 'two'), ('one updated', 'updated two')):
                for background in (False, True) if names[0] == 'one' else (which != 'plots',):
                    thresholds(False)
                    two_files(names)
                    slide_over(axis)
                    steps = {'azimuth': 12, 'elevation': 4, 'frequency': 9}[axis]
                    taken = [0, 1, steps - 1] if steps > 4 else list(range(steps))
                    if names[0] == 'one' and not background:
                        for row in taken:
                            lists(needs, axis, row)
                            draw(name, view, needs)
                            truth.append((picture(), window.status.currentMessage()))
                    lists(needs, axis, 0)
                    draw(name, view, needs)
                    thresholds(background)
                    text = f'{view or name}{" over " + needs[0] if view or name == "measure" else ""}, slider over {axis}{", in the background" if background else ""}{", names with updated" if names[0] != "one" else ""}'
                    if unavailable():
                        print(f'  {text}: {analysis.summary.text()[:100]}', flush=True)
                        continue
                    if window.last_plot_mode != ('engineering_' + name if view is not None or name == 'measure' else name):
                        say(False, f'{text}: the plot is {window.last_plot_mode}, {window.status.currentMessage()[:200]!r}')
                        continue
                    status, detail, labels, shown = export()
                    count['sweeps'] += 1
                    kinds_.append(view or name)
                    faults = [] if status == 'complete' and len(shown) == steps else [f'{status} {detail!r}, {len(shown)} pictures of {steps}']
                    if names[0] == 'one':
                        for (want, _), row in zip(truth, taken):
                            if row >= len(shown):
                                continue
                            count['pictures'] += 1
                            found = shown[row]
                            if found.shape != want.shape or np.any(found != want):
                                part = 'another size' if found.shape != want.shape else f'{np.any(found != want, axis=2).mean():.2%} of the dots'
                                which_ = [other for (each, _), other in zip(truth, taken) if each.shape == found.shape and not np.any(each != found)]
                                faults.append(f'picture {row + 1} differs from the plot by hand in {part}' + (f'; it is that of step {which_[0] + 1}' if which_ else ''))
                    if len({each.tobytes() for each in shown}) < len(shown):
                        same_ = len(shown) - len({each.tobytes() for each in shown})
                        faults.append(f'{same_} pictures are the same as another one')
                    if faults:
                        count['wrong'] += 1
                        Image.fromarray(shown[0] if shown else truth[0][0]).save(pictures / f'{text}.png'.replace('/', '-'))
                        print('WRONG', text + ':', '; '.join(faults)[:600], *errors[:1], flush=True)
                        errors.clear()
    say(not count['wrong'] and not errors and count['sweeps'], f'{which}: {count}, by kind {Counter(kinds_)}' + ''.join(errors[:1]))


def missing_(which):
    """The second dataset lacks the last two steps of the slider's axis."""
    count = dict(sweeps=0, failed=0, complete=0, wrong=0)
    for name, view, needs in plot_kinds(which):
        for axis in AXES:
            if axis in needs or slider_axis_error('engineering_' + name if view is not None else name, axis):
                continue
            seen = {}
            for names in ('one', 'two'), ('one', 'updated'), ('updated', 'two'):
                for background in False, True:
                    thresholds(False)
                    full = dict(azimuth=np.arange(5., 360., 30.), elevation=np.array([0., 5., 10., 15.]), frequency=np.linspace(8., 12., 9))
                    less = {key: values[:-2] if key == axis else values for key, values in full.items()}
                    two_files(names, elevations=(full['elevation'], less['elevation']), azimuths=(full['azimuth'], less['azimuth']), ghz=(full['frequency'], less['frequency']))
                    slide_over(axis)
                    lists(needs, axis, 0)
                    draw(name, view, needs)
                    if unavailable() and view is not None:
                        continue
                    thresholds(background)
                    status, detail, labels, shown = export()
                    count['sweeps'] += 1
                    plain = detail
                    for real, short in zip(names, 'AB'):
                        plain = re.sub(rf"(?<![\w]){re.escape(real)}(?![\w])(?! \()", short, plain, count=0) if real != 'updated' else plain.replace("'updated'", "'" + short + "'").replace('updated:', short + ':').replace('updated has', short + ' has').replace('updated and', short + ' and').replace('and updated', 'and ' + short)
                    seen[names, background] = status, plain, len(labels)
            if not seen:
                continue
            first = seen.get((('one', 'two'), False))
            different = {key: value for key, value in seen.items() if value != first}
            count['failed' if first and first[0] == 'failed' else 'complete'] += 1
            text = f'{view or name}{" over " + needs[0] if view else ""}, slider over {axis}'
            if different:
                count['wrong'] += 1
                print('WRONG', text, 'plain names, directly:', first, '| others:', different, flush=True)
            else:
                print('     ', text + ':', first, flush=True)
    say(not count['wrong'] and not errors, f'{which} with a dataset that lacks two steps: {count}' + ''.join(errors[:1]))


def play_():
    """What is on screen when Play goes on to the next step."""
    count = dict(plots=0, steps=0, wrong=0)
    for name, view, needs in [('azimuth_rect', None, ['azimuth']), ('waterfall', None, ['azimuth', 'frequency']), ('delta_map', None, ['azimuth', 'frequency']),
                              ('phase', 'Magnitude + phase', ['azimuth']), ('phase', 'Phase residual A − B', ['azimuth']), ('phase', 'I/Q overlay A / B', ['azimuth']),
                              ('phase', 'I/Q repeated runs', ['azimuth']), ('polarization', None, ['azimuth']), ('measure', None, ['azimuth'])]:
        for background in False, True:
            thresholds(False)
            two_files(('one', 'two updated'))
            slide_over('elevation')
            if name == 'polarization':
                view = analysis.pol_view.itemText(0)
            own = []
            for row in range(4):
                lists(needs, 'elevation', row)
                draw(name, view, needs)
                own.append(state())
            lists(needs, 'elevation', 0)
            draw(name, view, needs)
            thresholds(background)
            seen, ended = [], bar.render_finished

            def finished(ok=True):
                window.plot_canvas.draw()           # Legends beside the panels get their final names when the plot is drawn.
                seen.append((ok, bar.slider.value(), state()))
                ended(ok)
            bar.render_finished = finished
            bar.btn_play.click()
            end = time.monotonic() + 40.
            while len(seen) < 7 and time.monotonic() < end and bar.btn_play.isChecked():
                app.processEvents()
                time.sleep(.002)
            bar.stop_play()
            idle()
            del bar.render_finished
            faults = [f'step {row + 1} {"drawn" if ok else "not drawn"}: {differs(own[row], shown)[:2]}' for ok, row, shown in seen[:7] if not ok or differs(own[row], shown)]
            order = [row for _, row, _ in seen[:7]]
            count['plots'] += 1
            count['steps'] += len(seen[:7])
            if faults or order != [1, 2, 3, 0, 1, 2, 3]:
                count['wrong'] += 1
                print('WRONG', view or name, 'in the background' if background else 'directly', order, faults[:3], flush=True)
    say(not count['wrong'] and not errors, f'Play: {count}' + ''.join(errors[:1]))


def busy_(number):
    seed = int(os.environ.get('SEED', 1))
    rng = np.random.default_rng(seed)
    submit = plot_jobs.PlotJobRunner.submit

    def slow(self, compute, publish):
        wait_ = float(rng.uniform(0., .15))

        def later(cancelled):
            time.sleep(wait_)
            return compute(cancelled)
        submit(self, later, publish)
    plot_jobs.PlotJobRunner.submit = slow
    thresholds(True)
    names = 'one', 'two', 'three updated', 'four'

    def fresh():
        window.table.setRowCount(0)
        settle(window, .05)
        files[:] = [File(n, name, np.arange(5., 360., 30.), (0., 5., 10., 15.), np.linspace(8., 12., 9), ALL) for n, name in enumerate(names)]
        for row, file in enumerate(files):
            add(window, file.grid, file.name)
            file.grid = window.table.item(row, 0).data(Qt.UserRole)
        window.btn_auto_plot.setChecked(False)
        hold(False)
        window.table.setCurrentCell(0, 0)
        select(*names[:3])
        lists(['azimuth'], 'elevation', 0)
        thresholds(True)
    fresh()
    slide_over('elevation')
    page('phase', 'Magnitude + phase')
    choose(analysis.axis_combo, 'Azimuth')
    idle()
    views = [analysis.phase_view.itemText(n) for n in range(analysis.phase_view.count())]
    count, done, plots = dict(steps=0, checked=0, exports=0, wrong=0), [], ('azimuth_rect', 'azimuth_polar', 'waterfall', 'sector_stats', 'compare', 'delta_map')
    in_analysis = lambda: str(window.last_plot_mode).startswith('engineering_')

    def ask():
        """Ask for the plot once more, without waiting for it."""
        mode = str(window.last_plot_mode or '')
        if mode.startswith('engineering_'):
            if analysis.isVisible() and analysis.active_key == mode.removeprefix('engineering_'):
                analysis.refresh_button.click()
            else:
                window._render_plot_mode(mode)
        elif mode:
            button_(mode).click()

    def again():
        """The same choice, drawn by hand once more."""
        ask()
        idle()

    trail = []

    def trace(step, what):
        """What there was after each action, for a step with a fault."""
        curves = [[str(line.get_label())[:24] for line in ax.lines][:4] for ax in figure.axes[:3]]
        chosen = [window.table.item(index.row(), 0).text() for index in window.table.selectionModel().selectedRows()]
        trail.append(f'     {step} {what}: {window.last_plot_mode}, page {analysis.active_key if analysis.isVisible() else None}, chosen {chosen}, A {analysis.dataset_combo.currentText()}, '
                     f'curve {analysis.trace_combo.currentText()[:30]!r}, slider {bar.axis()} {bar.slider.value()}, lists {[len(listing_of(axis).selectedItems()) for axis in AXES]}, '
                     f'hold {window.btn_hold.isChecked()}, titles {[ax.get_title() for ax in figure.axes][:2]}, curves {curves}, bar {window.status.currentMessage()[:60]!r}')

    for step in range(number):
        stopped, trail[:] = False, []
        for _ in range(int(rng.integers(1, 5))):             # Several choices before the first is drawn.
            kind = str(rng.choice(['slide', 'slide', 'slide', 'slide', 'play', 'view', 'view', 'A', 'B', 'plot', 'analysis', 'axis', 'region', 'hold', 'theme', 'select', 'remove',
                                   'close', 'update', 'polarization', 'measure', 'export', 'slider axis', 'threshold', 'list']))
            done.append(kind)
            if kind == 'slide':
                bar.slider.setValue(int(rng.integers(0, bar.slider.maximum() + 1)))
            elif kind == 'play':
                bar.btn_play.click()
            elif kind == 'view' and analysis.isVisible() and analysis.active_key == 'phase':
                analysis.phase_view.setCurrentIndex(int(rng.integers(len(views))))
            elif kind in 'AB' and analysis.isVisible():
                combo = analysis.dataset_combo if kind == 'A' else analysis.reference_combo
                if combo.count():
                    combo.setCurrentIndex(int(rng.integers(combo.count())))
            elif kind == 'plot':
                button_(str(rng.choice(plots))).click()
            elif kind == 'analysis':
                button_('phase_analysis').click()
            elif kind == 'polarization':
                button_('polarization').click()
            elif kind == 'measure':
                button_('measure').click()
            elif kind == 'axis' and analysis.isVisible():
                analysis.axis_combo.setCurrentIndex(int(rng.integers(analysis.axis_combo.count())))
            elif kind == 'region' and analysis.isVisible() and analysis.use_region.isEnabled():
                analysis.use_region.setChecked(not analysis.use_region.isChecked())
            elif kind == 'hold':
                hold(not window.btn_hold.isChecked())
            elif kind == 'theme':
                window._apply_application_palette(str(rng.choice(['Dark', 'Neutral Dark', 'Colorful', 'Windows Classic'])), persist=False)
            elif kind == 'select':
                chosen = [name for name in names if rng.random() < .7] or [names[0]]
                window.table.clearSelection()
                for row in rows_of(chosen):
                    window.table.selectionModel().select(window.table.model().index(row, 0), QItemSelectionModel.Select | QItemSelectionModel.Rows)
            elif kind == 'remove' and window.table.rowCount() > 2:
                window.table.removeRow(int(rng.integers(1, window.table.rowCount())))
            elif kind == 'close' and analysis.isVisible():
                stopped |= analysis._analysis_runner.busy or bar._debounce.isActive()       # Its calculation ends with it.
                analysis.deactivate()
            elif kind == 'update' and analysis.isVisible():
                analysis.refresh_button.click()
            elif kind == 'slider axis':
                bar.combo_axis.setCurrentIndex(int(rng.integers(bar.combo_axis.count())))
            elif kind == 'threshold':
                thresholds(bool(rng.integers(2)))
            elif kind == 'list':
                listing = listing_of(str(rng.choice(AXES)))
                listing.clearSelection()
                listing.item(int(rng.integers(listing.count()))).setSelected(True)
            elif kind == 'export' and not window.btn_hold.isChecked() and not slider_axis_error(window.last_plot_mode, bar.axis()) and getattr(window, '_sweep_export', None) is None:
                status, detail, labels, shown = export(stop_after=float(rng.uniform(0., .6)))
                count['exports'] += 1
                if status not in ('canceled', 'complete', 'failed') or getattr(window, '_sweep_export', None) is not None:
                    count['wrong'] += 1
                    print(f'WRONG step {step} ({", ".join(done[-6:])}): the export {status}', flush=True)
            if kind in ('hold', 'select', 'remove', 'list', 'region', 'threshold'):         # GRIM draws after these when it is asked to.
                ask()
            trace(step, kind)
            end = time.monotonic() + float(rng.choice([0., 0., .01, .05, .1]))
            while time.monotonic() < end:
                app.processEvents()
                time.sleep(.002)
        bar.stop_play()
        rest = idle()
        trace(step, 'idle')
        count['steps'] += 1
        faults = [] if rest else ['still busy']
        if getattr(window, '_slider_request', None) is not None:
            faults.append('a step of the slider still waits')
        if 'Preparing' in analysis.summary.text() and analysis.isVisible() and in_analysis():
            faults.append(f'the line says {analysis.summary.text()!r}')
        faults += errors
        errors.clear()
        if not window.btn_hold.isChecked() and window.last_plot_mode and window._selected_datasets():
            if analysis.isVisible() and analysis.active_key == 'measure' and window.last_plot_mode != 'engineering_measure':
                analysis.deactivate()                   # Its markers on the plot of before, and its line of text, are not a part of that plot.
                again()
            if stopped:
                again()
            before, said = state(), analysis.summary.text() if in_analysis() else window.status.currentMessage()
            again()
            trace(step, 'drawn again')
            now, says_ = state(), analysis.summary.text() if in_analysis() else window.status.currentMessage()
            count['checked'] += 1
            if differs(before, now):
                faults.append(f'{window.last_plot_mode}, drawn again: {differs(before, now)[:3]}; titles {[ax.get_title() for ax in figure.axes][:6]}; before {[each["title"] for each in before][:6]}')
            if in_analysis() and said != says_:
                faults.append(f'the line said {said!r}, and now {says_!r}')
        if faults:
            count['wrong'] += 1
            print(f'WRONG step {step} ({", ".join(done[-8:])}), {window.last_plot_mode}: ' + '; '.join(str(each)[-400:] for each in faults[:4]), *trail, sep='\n', flush=True)
            if count['wrong'] > 6:
                break
        if window.table.rowCount() < 3 or rng.random() < .1:
            fresh()
            again()
    plot_jobs.PlotJobRunner.submit = submit
    say(not count['wrong'], f'busy, seed {seed}: {count}')


def only_a_(axis):
    """What the four views of dataset A alone say; what is right comes from the samples of the files."""
    ready(axis)
    n, count, sentences, usual_ = COUNT[axis], dict(states=0, without=0, wrong=0), set(), {}
    step = np.diff(files[0].axes[axis])[0]
    bounds = files[0].axes[axis][1] - step * .3, files[0].axes[axis][n // 2 - 2] + step * .3       # In the first half.
    window.table.setCurrentCell(0, 0)
    select(*(file.name for file in files))
    parameters(azimuth='all' if axis == 'azimuth' else 0, frequency='all' if axis == 'frequency' else 0)
    update()
    sweep(axis)
    for view in 'I/Q trajectory', 'I/Q phase / delay compensation', 'I/Q repeated runs', 'Frequency phase-slope fit':
        if view.startswith('Freq') and axis != 'frequency':
            continue
        page('phase', view)
        for scaling in SCALES if view.startswith('I/Q') else ('',):
            if scaling:
                scale_(scaling)
            for region in None, bounds:
                for a in files:
                    choose(analysis.dataset_combo, a.name)
                    set_region(a, axis, region)
                    inside = [m for m in range(n) if region is None or region[0] <= a.axes[axis][m] <= region[1]]
                    kinds = {a.have[m] for m in inside}
                    counts_ = {'field'} if scaling in ('phase_only', '') else {'field', 'zero'}
                    want = None
                    if not kinds & counts_:
                        lacks = 'data' if kinds <= {'none'} else 'phase'
                        want = f'{a.name} has no {lacks}{" in the region" if region else ""}, so it has no {"point" if "repeated" in view else "curve"}.'
                    said = analysis.summary.text()
                    count['states'] += 1
                    count['without'] += want is not None
                    if want is None:
                        key = view, scaling
                        usual_.setdefault(key, said if not view.startswith('Freq') else '')
                        right = 'so it has no' not in said and 'unavailable' not in said and (view.startswith('Freq') or said == usual_[key])
                    else:
                        right = said == want
                        sentences.add(want.replace(a.name + ' has', 'A has'))
                    seen_ = sum(int(np.isfinite(np.asarray(line.get_ydata(), float)).any()) for ax in figure.axes[:1] for line in ax.lines)
                    if not right or errors:
                        count['wrong'] += 1
                        print(f'WRONG {view}, {scaling}, {a.name}{", in a region" if region else ""}: says {said!r}, expected {want or usual_.get((view, scaling))!r}, {seen_} curves', *errors[:1], flush=True)
                        errors.clear()
                    set_region(a, axis, None)
    say(not count['wrong'], f'{axis}: {count}')
    print(len(sentences), 'different sentences:', *sorted(sentences), sep='\n  ', flush=True)


for part in mine_145:
    name_, _, number_ = part.partition('=')
    number_, _, kinds_ = number_.partition(':')
    KINDS[:] = [each for each in kinds_.split(',') if each]
    try:
        {'each': each_, 'missing': missing_, 'busy': lambda text: busy_(int(text)), 'only_a': only_a_}[name_](number_) if number_ else {'play': play_}[name_]()
    except Exception:
        say(False, f'{part}: {traceback.format_exc()[-1500:]}')
print(bad, 'WRONG', flush=True)
from probe_kit import leave
window._confirm_python_script_close = lambda *_: True
leave(0)
