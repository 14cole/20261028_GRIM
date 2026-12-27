"""UPD-138: an analysis that is unavailable leaves no other plot on screen, in the real window.

    WORK=EMPTY_FOLDER PYTHONPATH=orchestration/checks:CHECKOUT:CHECKOUT/tools/GHOST python cleared_plot.py PICTURES [PART ...]

views     every view, with every way in which it becomes unavailable, without and with Hold, and the analysis as before
others    plots of other kinds before it, and the same plot again afterward
limits    limits and markers with Auto Scale off, also when the plot was cleared in another way in between
sweep     slider, Play, and sweep export with a step that has no result
tools     the tools above the plot, themes, and window sizes while the plot is cleared
random=N  N random steps (SEED in the environment): the plot is what was asked for, or it is cleared
"""
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
pattern = HERE.parent / 'UPD-135' / 'kept_choices.py'
asked, sys.argv[2:] = sys.argv[2:] or ['views', 'others', 'limits', 'sweep', 'tools', 'random=150'], ['each']
exec(compile(pattern.read_text(encoding='utf-8').split("\nfor part in parts:")[0], str(pattern), 'exec'), globals())
from matplotlib.colors import to_hex
from PySide6.QtWidgets import QMessageBox
from GRIM_Backend.ui.sweep_export import SweepExporter
for kind in 'question', 'warning', 'information', 'critical':
    setattr(QMessageBox, kind, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Ok))
figure = window.plot_figure
KEEPS_NOTHING = 'iq_compare', 'iq_difference', 'iq_compensated', 'iq_repeat'


def left():
    """What a plot that should be cleared still has."""
    found, axes = [], figure.axes
    if len(axes) != 1:
        found.append(f'{len(axes)} axes')
    for ax in axes:
        found += [f'{len(getattr(ax, kind))} {kind}' for kind in ('lines', 'collections', 'images', 'texts', 'patches') if len(getattr(ax, kind))]
        found += [f'the title {ax.get_title()!r}'] * bool(ax.get_title()) + ['a legend'] * bool(ax.get_legend())
        found += [f'the label {text!r}' for text in (ax.get_xlabel(), ax.get_ylabel()) if text]
    found += ['a title above all'] * bool(figure.texts) + ['a legend beside the plot'] * bool(figure.legends)
    if window.plot_ax not in axes:
        found.append('the window works with axes that are not on the figure')
    return found


def state():
    """What the plot shows."""
    numbers = lambda values: tuple(np.round(np.asarray(values, float), 6).ravel().tolist())
    return [dict(title=ax.get_title(), labels=(ax.get_xlabel(), ax.get_ylabel()), limits=numbers(ax.get_xlim()) + numbers(ax.get_ylim()),
                 curves=[(str(line.get_label()), numbers(line.get_xdata()), numbers(line.get_ydata()), to_hex(line.get_color())) for line in ax.lines],
                 images=[(numbers(image.get_extent()), numbers(np.ma.filled(image.get_array(), np.nan))) for image in ax.images],
                 legend=[text.get_text() for text in ax.get_legend().get_texts()] if ax.get_legend() else None) for ax in figure.axes]


def differs(one, two):
    if len(one) != len(two):
        return [f'{len(two)} panels instead of {len(one)}']
    return [f'panel {n + 1}: other {name}' + (f' {two[n][name]!r:.80} instead of {one[n][name]!r:.80}' if name not in ('curves', 'images') else f' ({len(two[n][name])}, {len(one[n][name])} before)')
            for n in range(len(one)) for name in one[n] if repr(one[n][name]) != repr(two[n][name])]


def unavailable():
    return 'Analysis unavailable' in analysis.summary.text()


def view_of():
    return (analysis.phase_view if (analysis.active_key or 'phase') == 'phase' else analysis.pol_view).currentData()


def cleared(what, before=None, panel=True):
    """``before``: the curves that Hold keeps."""
    wrong = list(errors)
    errors.clear()
    said = analysis.summary.text()
    if before is None:
        wrong += left()
    else:
        wrong += differs(before, state())
    if window.status.currentMessage() != said:
        wrong.append(f'the status bar says {window.status.currentMessage()[:60]!r}')
    if analysis.isVisible() != panel:
        wrong.append(f'the panel is {"open" if analysis.isVisible() else "closed"}')
    say(not wrong, f'{what}: {said[:100]!r}' + ''.join(f'; {each}' for each in wrong[:5]))
    return not wrong


def same(what, before, analyzed=True, colors=True):
    now = state()
    if not colors:         # With Hold, a curve that is drawn again gets the next color, in the version before, too.
        before, now = ([dict(panel, curves=sorted(curve[:3] for curve in panel['curves'])) for panel in each] for each in (before, now))
    wrong = [*errors, *differs(before, now)]
    errors.clear()
    if analyzed and unavailable():
        wrong.append(analysis.summary.text()[:80])
    say(not wrong, f'{what}' + ''.join(f'; {each}' for each in wrong[:4]))


def save(name):
    window.grab().save(str(pictures / f'{name}.png'.replace('/', '-')))


def start(*names, auto=False):
    begin(auto=auto)
    # Without samples: every value of this one is missing.
    empty = File(6, 'empty', np.arange(0., 360., 10.), [0., 5.], GHZ, ALL)
    field = np.full(np.shape(empty.grid.rcs), np.nan + 1j * np.nan)
    empty.grid = RcsGrid(empty.grid.azimuths, empty.grid.elevations, empty.grid.frequencies, list(ALL), rcs=field, units=dict(empty.units))
    add(window, empty.grid, 'empty')
    empty.grid = window.table.item(window.table.rowCount() - 1, 0).data(Qt.UserRole)
    files.append(empty)
    settle(window, .05)
    select(*(names or ('turn', 'signed', 'coarse', 'cut', 'empty')))
    parameters(frequency='all', azimuth=0, elevation=0, polarization='VV')


def ways():
    """How an analysis of 'turn' against 'signed' becomes unavailable, and what takes that back."""
    everything = 'turn', 'signed', 'coarse', 'cut', 'empty'
    dataset = lambda combo, name: lambda: choose(combo, name)
    a, b = analysis.dataset_combo, analysis.reference_combo
    return {'B without this cut': (dataset(b, 'coarse'), dataset(b, 'signed')),
            'A without values': (dataset(a, 'empty'), dataset(a, 'turn')),
            'A with one channel': (dataset(a, 'cut'), dataset(a, 'turn')),
            'over azimuth': (lambda: choose(analysis.axis_combo, 'Azimuth'), lambda: choose(analysis.axis_combo, 'Frequency')),
            'no dataset': (lambda: (select(), update()), lambda: (select(*everything), parameters(frequency='all', azimuth=0, elevation=0, polarization='VV'), update()))}


def views():
    count = {}
    for on in False, True:
        start()
        hold(False)
        for name, combo in ('phase', analysis.phase_view), ('polarization', analysis.pol_view):
            for view in [combo.itemText(n) for n in range(combo.count())]:
                hold(False)
                page(name, view)
                choose(analysis.dataset_combo, 'turn')
                choose(analysis.reference_combo, 'signed')
                choose(analysis.axis_combo, 'Frequency')
                if unavailable():
                    say(False, f'{view}: {analysis.summary.text()}')
                    continue
                hold(on)
                for way, (go, back) in ways().items():
                    before = state()
                    go()
                    text = f'{view}, {way}{", Hold" if on else ""}'
                    if unavailable():
                        count[view] = count.get(view, 0) + 1
                        keeps = on and view_of() not in KEEPS_NOTHING
                        # Without a dataset, Hold keeps the curves of the view, too.
                        cleared(text, before if keeps else None)
                        if (view, way, on) in (('I/Q overlay A / B', 'B without this cut', False), ('Phase residual A − B', 'B without this cut', True)):
                            save(text)
                        go_back = True
                    else:
                        say(not errors, f'{text}: available, {analysis.summary.text()[:70]!r}' + ''.join(errors[:1]))
                        errors.clear()
                        go_back = not on         # Its curves stay with Hold.
                    back()
                    if go_back:
                        same(f'... and back', before, colors=not on)
                    else:
                        hold(False)
                        update()
                        choose(analysis.dataset_combo, 'turn')
                        choose(analysis.reference_combo, 'signed')
                        hold(on)
                # Another view was shown before.
                hold(on)
        # From one view directly to another one that is unavailable.
        page('phase', 'Magnitude + phase')
        hold(on)
        choose(analysis.reference_combo, 'coarse')
        for view in 'Phase residual A − B', 'I/Q overlay A / B', 'I/Q difference A − B':
            show('Magnitude + phase')
            if unavailable():
                say(False, analysis.summary.text())
            show(view)
            cleared(f'Magnitude + phase, then {view}{", Hold" if on else ""}')
        choose(analysis.reference_combo, 'signed')
        hold(False)
    print('unavailable in', count, flush=True)


def others():
    kinds = [name for name in window._plot_controls_by_tab['plotting'] if name not in ('phase_analysis', 'polarization', 'measure')]
    print('controls', kinds, flush=True)
    start('turn', 'signed')
    page('phase', 'Frequency phase-slope fit')
    choose(analysis.axis_combo, 'Azimuth')        # An analysis that is drawn would take the markers of another plot away.
    for kind in 'azimuth_rect', 'azimuth_polar', 'frequency', 'elevation_sweep', 'waterfall', 'compare', 'delta_map':
        if kind not in kinds:
            print('  there is no', kind, flush=True)
            continue
        if kind == 'frequency':                   # After this plot, the analysis opens over frequency.
            select('turn', 'coarse')
            page('phase', 'Phase residual A − B')
        elif kind == 'elevation_sweep':
            select('turn', 'signed')
            page('phase', 'Frequency phase-slope fit')
        parameters(frequency='all' if kind in ('frequency', 'waterfall', 'delta_map') else 10, azimuth='all' if kind != 'elevation_sweep' else 0,
                   elevation='all' if kind == 'elevation_sweep' else 0, polarization='VV')
        button_(kind).click()
        calm()
        settle(window, .2)
        before, message = state(), window.status.currentMessage()
        lines = window._marker_lines()
        if lines:
            window._add_plot_marker(lines[0], 0)
        settle(window, .05)
        marks = len(window._plot_marker_list())
        before = state()
        if not any(each['curves'] or each['images'] for each in before):
            print('  nothing drawn for', kind, message, flush=True)
        page('phase')
        if not unavailable():
            say(False, f'{kind}: {analysis.summary.text()}')
        cleared(f'{kind}, then an analysis without a result')
        save(f'{kind}, then an analysis without a result')
        button_(kind).click()
        calm()
        settle(window, .2)
        same(f'... {kind} again: {window.status.currentMessage()[:60]!r}', before, analyzed=False)
        now = len(window._plot_marker_list())
        say(now == marks, f'... with {now} markers, {marks} before')
        window._clear_plot_markers(redraw=False)


def limits():
    start('turn', 'signed', 'coarse')
    page('phase', 'Magnitude + phase')
    window.btn_auto_scale.setChecked(False)

    def zoom(low, high):
        figure.axes[0].set_xlim(low, high)
        window._sync_plot_limit_spins_from_axes(figure.axes[0]) if hasattr(window, '_sync_plot_limit_spins_from_axes') else None
        window.plot_canvas.draw()

    def seen():
        return tuple(round(each, 4) for each in figure.axes[0].get_xlim())

    show('Phase residual A − B')
    zoom(9., 10.)
    window._add_plot_marker(window._marker_lines()[0], 8)
    for number in 1, 2:
        choose(analysis.reference_combo, 'coarse')
        cleared(f'limits 9 to 10, unavailable ({number})')
        choose(analysis.reference_combo, 'signed')
        say(seen() == (9., 10.) and len(window._plot_marker_list()) == 1, f'... and back: limits {seen()}, {len(window._plot_marker_list())} markers')
    zoom(10.5, 11.)
    choose(analysis.reference_combo, 'coarse')
    choose(analysis.reference_combo, 'signed')
    say(seen() == (10.5, 11.), f'other limits, unavailable, and back: {seen()}')
    zoom(8.5, 9.5)
    # The plot is cleared because no dataset is selected.
    for auto_ in False, True:
        window.btn_auto_plot.setChecked(auto_)
        select()
        settle(window, .5)
        text = f'cleared by selecting nothing{", Auto Plot" if auto_ else ""}: {len(figure.axes[0].lines)} curves, the panel is {"open" if analysis.isVisible() else "closed"}'
        select('turn', 'signed', 'coarse')
        parameters(frequency='all', azimuth=0, elevation=0, polarization='VV')
        settle(window, .5)
        if not analysis.isVisible():
            page('phase')
        update()
        if analysis.reference_combo.currentText() != 'signed':
            choose(analysis.reference_combo, 'signed')
        say(seen() != (10.5, 11.) and seen() != (9., 10.), f'{text}; limits {seen()} afterward, 8.5 to 9.5 before, and never those of an older clearing')
        zoom(8.5, 9.5)
    window.btn_auto_plot.setChecked(False)
    # Limits that are set while the plot is empty.
    choose(analysis.reference_combo, 'coarse')
    print('  the empty plot has limits', seen(), flush=True)
    choose(analysis.reference_combo, 'signed')
    print('  afterward', seen(), flush=True)
    window.btn_auto_scale.setChecked(True)
    calm()
    choose(analysis.reference_combo, 'coarse')
    choose(analysis.reference_combo, 'signed')
    say(seen()[0] <= 8. and seen()[1] >= 12., f'Auto Scale on: {seen()}')


def sweep():
    bar = window.plot_slider
    for name, view in (('other', 'Phase residual A − B'), ('other', 'I/Q overlay A / B'), ('other_updated', 'I/Q overlay A / B')):
        begin()
        window.table.setRowCount(0)
        settle(window, .05)
        files[:] = [File(0, 'steps', np.arange(0., 60., 10.), [0.], GHZ, ('VV',)), File(1, name, [0., 10., 30., 40.], [0.], GHZ, ('VV',))]
        for row, file in enumerate(files):
            add(window, file.grid, file.name)
            file.grid = window.table.item(row, 0).data(Qt.UserRole)
        select('steps', name)
        parameters(frequency='all', azimuth=0, elevation=0, polarization='VV')
        page('phase', view)
        slider = button_('slider')
        if not slider.isChecked():
            slider.click()
        settle(window, .1)
        bar.findChildren(type(analysis.axis_combo))[0].setCurrentIndex(bar.findChildren(type(analysis.axis_combo))[0].findData('azimuth'))
        settle(window, .2)
        at_ = lambda: bar.value_label.text()
        print(f'{view}, B is {name}: slider over {bar.axis()}, {bar.slider.maximum() + 1} steps, at {at_()}', flush=True)

        def shows(azimuth):
            """The curves of this step, from the formula of the files."""
            one, two = value(0, azimuth, 0., GHZ, 'VV'), value(1, azimuth, 0., GHZ, 'VV')
            if view.startswith('Phase'):
                return any(near(line.get_xdata(), line.get_ydata(), GHZ, np.degrees(np.angle(one * two.conj())), 360.) for line in drawn())
            points = np.concatenate([np.asarray(line.get_xdata(), float) + 1j * np.asarray(line.get_ydata(), float) for line in figure.axes[0].lines] or [np.zeros(0)])
            points = points[np.isfinite(points)]
            return bool(len(points)) and all(np.abs(each[:, None] - points[None, :]).min(axis=1).max() < 1e-4 * np.abs(each).max() for each in (one, two))

        for step in 1, 2, 3, 2, 0:
            bar.slider.setValue(step)
            settle(window, .3)
            calm()
            if step == 2:
                cleared(f'slider at {at_()}')
            else:
                say(shows(10. * step) and not unavailable(), f'slider at {at_()}: {len(figure.axes[0].lines)} curves')
        bar.btn_play.click()
        end = time.monotonic() + 15.
        while time.monotonic() < end and bar.btn_play.isChecked() and bar.slider.value() < 4:
            app.processEvents()
            time.sleep(.004)
        settle(window, .3)
        say(not bar.btn_play.isChecked() and at_().startswith('20'), f'Play stops at the step without a result: {at_()}, {"still playing" if bar.btn_play.isChecked() else "stopped"}')
        bar.stop_play()
        cleared('... and shows')
        bar.slider.setValue(0)
        settle(window, .3)
        folder, seen, capture = Path(tempfile.mkdtemp(dir=work)) / 'sweep', [], SweepExporter._capture

        def record(self, ok, detail):
            place = 10. * self.positions[self.index]
            seen.append((place, shows(place)))
            capture(self, ok, detail)
        SweepExporter._capture = record
        exporter = SweepExporter(window, folder, kind='images', seconds=.1)
        exporter.start()
        end = time.monotonic() + 30.
        while not exporter.finished and time.monotonic() < end:
            app.processEvents()
            time.sleep(.004)
        SweepExporter._capture = capture
        settle(window, .2)
        manifest = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
        saved = [frame['label'] for frame in manifest['frames']]
        wrong = [f'{place:g} deg' for place, right in seen[:len(saved)] if not right]
        say(manifest['status'] == 'failed' and 'Frame 3: Analysis unavailable' in str(manifest['detail']) and not wrong and len(saved) == 2,
            f'export: {manifest["status"]}, {manifest["detail"]!r}, saved {saved}, {len(list(folder.rglob("*.png")))} pictures, of these with another plot: {wrong}')
        say(window._sweep_export is None, 'the export is over')
        slider.click()
        settle(window, .1)


def tools():
    start('turn', 'signed', 'coarse')
    page('phase', 'I/Q overlay A / B')
    good = state()
    choose(analysis.reference_combo, 'coarse')
    cleared('the plot is cleared')
    controls = window._plot_controls_by_tab['plotting']
    for name in 'legend', 'grid', 'auto_scale', 'markers', 'slider':
        control = controls.get(name)
        if control is None or not control.isEnabled():
            print('  no control', name, control is not None and control.isEnabled(), flush=True)
            continue
        for _ in range(2):
            control.click()
            settle(window, .1)
        say(not errors and not left(), f'{name} pressed twice' + ''.join(errors[:1]) + '; '.join(left()))
        errors.clear()
    window.chk_plot_legend.setChecked(not window.chk_plot_legend.isChecked())
    settle(window, .05)
    window.chk_plot_legend.setChecked(not window.chk_plot_legend.isChecked())
    for theme in 'Windows Classic', 'Neutral Dark', 'Colorful', 'Dark':
        window._apply_application_palette(theme, persist=False)
        settle(window, .1)
        say(not errors and not left(), f'{theme}' + ''.join(errors[:1]) + '; '.join(left()))
        errors.clear()
        save(f'cleared, {theme}')
    for size in (900, 600), (1700, 1000), (1500, 900):
        window.resize(*size)
        settle(window, .1)
        say(not errors and not left(), f'window {size}' + ''.join(errors[:1]) + '; '.join(left()))
        errors.clear()
    figure.savefig(work / 'cleared.png')
    from types import SimpleNamespace
    window.plot_canvas.draw()
    x, y = figure.axes[0].transAxes.transform((.5, .5))
    from matplotlib.backend_bases import MouseEvent
    for kind, more in ('motion_notify_event', {}), ('button_press_event', dict(button=1)), ('button_release_event', dict(button=1)), ('scroll_event', dict(step=1)):
        figure.canvas.callbacks.process(kind, MouseEvent(kind, figure.canvas, x, y, **more))
        settle(window, .05)
    say(not errors, 'the mouse over the empty plot' + ''.join(errors[:1]))
    errors.clear()
    for key in 'measure', 'polarization', 'phase':
        page(key)
        say(not errors, f'{key}: {analysis.summary.text()[:80]!r}, {len(figure.axes)} panels' + ''.join(errors[:1]))
        errors.clear()
    choose(analysis.reference_combo, 'signed')
    show('I/Q overlay A / B')
    same('the first plot again', good)
    # A closed panel, and plots that follow the lists.
    choose(analysis.reference_combo, 'coarse')
    choose(analysis.reference_combo, 'signed')
    analysis.deactivate()
    window.btn_auto_plot.setChecked(True)
    parameters(polarization='HV')
    settle(window, .5)
    calm()
    say(len(figure.axes[0].lines) > 0 and not analysis.isVisible(), f'closed panel, Auto Plot: {len(figure.axes[0].lines)} curves, {window.status.currentMessage()!r}')
    select('empty') if 'empty' in [file.name for file in files] else None
    settle(window, .5)
    calm()
    print('  a dataset without values, closed panel:', window.status.currentMessage(), '|', left(), flush=True)
    window.btn_auto_plot.setChecked(False)


def steps(number):
    """Random use. What is right for a plot that is there comes from ../UPD-135/kept_choices.py."""
    seed = int(os.environ.get('SEED', 1))
    rng = np.random.default_rng(seed)
    choose_samples = globals()['parameters']

    def parameters(**rows):
        try:
            choose_samples(**rows)
        except ValueError:          # The lists of the dataset without values are empty.
            assert of(window.active_dataset).name == 'empty'
    start('turn', 'signed', 'coarse', 'empty')
    page('phase', VIEWS[0])
    model.update()
    model.channels.update(A='HH', B='VV')
    count = dict(steps=0, unavailable=0, kept=0, wrong=0)
    views_ = [analysis.phase_view.itemText(n) for n in range(analysis.phase_view.count())]
    for step in range(number):
        kind = str(rng.choice(['A', 'A', 'A', 'A', 'B', 'B', 'B', 'B', 'view', 'view', 'view', 'axis', 'axis', 'page', 'hold', 'select', 'lists', 'update', 'plot', 'scale', 'zoom'] + ['none'] * (step % 3 == 0)))
        if not window._selected_datasets() and rng.random() < .8:
            kind = 'select and update'
        before, was = state(), (analysis.active_key, view_of() if analysis.active_key in ('phase', 'polarization') else None)
        had = getattr(figure, '_grim_engineering_signature', None)
        choices = lambda: [combo.currentIndex() for combo in (analysis.dataset_combo, analysis.reference_combo, analysis.axis_combo, analysis.phase_view, analysis.pol_view)]
        chosen, text = choices(), kind
        if kind in 'AB':
            combo = analysis.dataset_combo if kind == 'A' else analysis.reference_combo
            if combo.count():
                combo.setCurrentIndex(int(rng.integers(combo.count())))
                text = f'{kind} is {combo.currentText()}'
        elif kind == 'view':
            text = str(rng.choice(views_ if (analysis.active_key or 'phase') == 'phase' else POLS))
            show(text)
        elif kind == 'axis':
            text = str(rng.choice(['Azimuth', 'Elevation', 'Frequency', 'Frequency']))
            choose(analysis.axis_combo, text)
        elif kind == 'page':
            text = str(rng.choice(['phase', 'phase', 'polarization']))
            page(text)
        elif kind == 'hold':
            hold(not window.btn_hold.isChecked())
            text = f'Hold {window.btn_hold.isChecked()}'
        elif kind.startswith('select'):
            names = [file.name for file in rng.permutation(np.array(files, dtype=object))[:rng.integers(1, 7)]]
            select(*names)
            text = f'select {names}'
            if kind != 'select':
                parameters(azimuth=0, frequency='all')
                page('phase' if (analysis.active_key or 'phase') == 'phase' else 'polarization')
                update()
        elif kind == 'none':
            select()
        elif kind == 'lists':
            if window.active_dataset is None or not window._selected_datasets():
                continue
            name = str(rng.choice(['azimuth', 'elevation', 'polarization']))
            active = of(window.active_dataset)
            row = int(rng.integers(len(active.channels) if name == 'polarization' else len(active.axes[name])))
            parameters(**{name: row})
            text = f'{name} {row} in the lists'
        elif kind == 'update':
            if window._selected_datasets() and not window.list_freq.selectedIndexes():
                parameters(frequency='all')
            update()
        elif kind == 'plot':
            if not window._selected_datasets():
                continue
            parameters(azimuth='all', frequency=0)
            text = str(rng.choice(['azimuth_rect', 'waterfall', 'azimuth_polar']))
            button_(text).click()
            calm()
            parameters(azimuth=0, frequency='all')
            page('phase')
            before, had = state(), None
        elif kind == 'scale':
            window.btn_auto_scale.setChecked(not window.btn_auto_scale.isChecked())
        elif kind == 'zoom':
            low, high = figure.axes[0].get_xlim()
            figure.axes[0].set_xlim(low + .1 * (high - low), high - .2 * (high - low))
            window.plot_canvas.draw()
        calm()
        if os.environ.get('SAY'):
            print(step, text, '|', analysis.active_key, view_of(), 'Hold' if window.btn_hold.isChecked() else '', had and had[:2], analysis.summary.text()[:50], flush=True)
        count['steps'] += 1
        wrong = list(errors)
        errors.clear()
        # What was chosen already draws nothing. So a plot that Hold kept stays after Hold is off, until something draws.
        analyzed = kind not in ('hold', 'select', 'none', 'lists', 'scale', 'zoom') and (kind not in ('A', 'B', 'view', 'axis') or choices() != chosen)
        if analysis.active_key in ('phase', 'polarization') and analysis.isVisible() and analyzed:
            on = window.btn_hold.isChecked()
            if unavailable():
                count['unavailable'] += 1
                if on and view_of() not in KEEPS_NOTHING and had is not None and had[:2] == (analysis.active_key, view_of()):
                    count['kept'] += 1
                    wrong += [f'with Hold {each}' for each in differs(before, state())]
                else:
                    wrong += left()
                if window.status.currentMessage() != analysis.summary.text() and 'Selection adjusted' not in window.status.currentMessage():
                    wrong.append(f'the status bar says {window.status.currentMessage()[:60]!r}')
            else:
                if left() == [] and 'nothing to compare' not in analysis.summary.text():
                    wrong.append(f'nothing is drawn: {analysis.summary.text()[:80]!r}')
                # The same analysis drawn on a plot without anything before it has the same newest values.
                if not on:
                    now = state()
                    update_ = [each['curves'] for each in now]
                    analysis._update_current()
                    calm()
                    if repr([each['curves'] for each in state()]) != repr(update_):
                        wrong.append('drawn once more, it has other curves')
        if wrong:
            count['wrong'] += 1
            print(f'WRONG step {step}, {text}: ' + '; '.join(str(each)[-300:] for each in wrong[:4]), flush=True)
    say(not count['wrong'], f'random use, seed {seed}: {count}')


for part in asked:
    name, _, number = part.partition('=')
    try:
        steps(int(number)) if name == 'random' else {'views': views, 'others': others, 'limits': limits, 'sweep': sweep, 'tools': tools}[name]()
    except Exception:
        say(False, f'{part}: {traceback.format_exc()[-900:]}')
print(bad, 'WRONG', flush=True)
from probe_kit import leave
window._confirm_python_script_close = lambda *_: True
leave(0)
