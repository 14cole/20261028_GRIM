"""UPD-149, 150 and 152: with Hold, the slider replaces the curve that it added last, and leaves the held ones alone.

    WORK=EMPTY_FOLDER PYTHONPATH=orchestration/checks:CHECKOUT:CHECKOUT/tools/GHOST python held_slider.py PICTURES [PART ...]

each=plots|phase|polarization
          every plot with curves (or every view), the slider over every other axis, calculated directly and in the background: a curve is
          held, and the slider goes to other places, over the held curve, back, and on. After each step the plot shows the held curves and
          that of the slider, compared with the same cuts drawn by hand without Hold. The held ones keep their color, and the
          slider's curves too, which no held curve has (OLD_COLORS=1 for versions before UPD-152)
bands     the same with percentile bands (PBP)
random=N  N random actions against a model of my own (SEED): slider, Play, curves added by hand, Hold off and on, other datasets,
          directly or in the background, some faster than the calculation, and curves by hand while a step is still calculated

each=phase:0,1 takes only the views with these numbers, each=plots:frequency only this plot.
"""
import os
import sys
from pathlib import Path

HERE_149 = Path(__file__).resolve().parent
mine_149, sys.argv[2:] = sys.argv[2:] or ['each=plots', 'each=phase', 'each=polarization', 'bands', 'random=80'], ['play']
__file__ = str(HERE_149.parent / 'UPD-145' / 'sweeps.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\n\nfor part in mine_145:')[0], __file__, 'exec'), globals())
from matplotlib.collections import PolyCollection
KEEP_NOTHING = 'I/Q overlay A / B', 'I/Q difference A − B', 'I/Q phase / delay compensation', 'I/Q repeated runs'      # Hold has nothing to add there.


def through(values):
    return tuple(np.nan_to_num(np.round(np.ravel(values), 5), nan=1e30).tolist())


def curves():
    """{(panel, what a curve or a band goes through): its colors}. Curves of two cuts can lie on each other."""
    found = {}
    for n, ax in enumerate(figure.axes):
        for line in ax.lines:
            x, y = (np.asarray(each, float) for each in (line.get_xdata(), line.get_ydata()))
            if len(x) > 2:
                # The I/Q trajectory colors its points by the swept axis. This line through them only sets the limits.
                found.setdefault((n, 'curve', through(np.r_[x, y])), []).append('' if line.get_label() == '_iq_bounds' else to_hex(line.get_color()))
        for band in ax.collections:
            for path in band.get_paths() if isinstance(band, PolyCollection) else ():       # No markers and no color bars.
                if len(path.vertices) > 4:
                    found.setdefault((n, 'band', through(path.vertices)), []).append(to_hex(band.get_facecolor()[0]) if len(band.get_facecolor()) else '')
    return found


def colors_of(cut, held):
    """The colors of the slider's curves, panel by panel: {panel: [color, ...]}, and those that a held curve has too."""
    own, others_ = {}, set()
    for (n, kind, _path), colors in cut.items():
        if colors != ['']:
            own.setdefault(n, []).extend(colors)
    for (n, kind, _path), colors in held.items():
        others_ |= {(n, color) for color in colors if color}
    return own, [(n, color) for n, colors in own.items() for color in colors if (n, color) in others_]


def names_of(shown, known):
    """Which cuts a plot shows, by the cuts drawn by hand; what belongs to none is told."""
    left, found = set(shown), []
    for name, cut in known.items():
        if cut and set(cut) <= set(shown):
            found.append(name)
            left -= set(cut)
    return found, len(left)


def slide(row):
    bar.slider.setValue(int(row))
    idle()


def each_kind(which):
    count = dict(plots=0, steps=0, wrong=0)
    for name, view, needs in plot_kinds(which):
        if name in ('waterfall', 'compare', 'delta_map', 'az_vs_range', 'range_freq'):
            continue                                            # No curves to hold.
        for axis in AXES:
            if axis in needs or slider_axis_error('engineering_' + name if view is not None else name, axis):
                continue
            for background in False, True:
                thresholds(False)
                two_files(('one', 'two'))
                slide_over(axis)
                known = {}
                for row in range(4):
                    lists(needs, axis, row)
                    draw(name, view, needs)
                    known[row] = curves()
                text = f'{view or name}{" over " + needs[0] if view else ""}, slider over {axis}{", in the background" if background else ""}'
                if view is not None and unavailable() or not known[0]:
                    print('     ', text, 'has no curves:', analysis.summary.text()[:80])
                    continue
                faults = []
                if len({tuple(sorted(cut)) for cut in known.values()}) < 4:
                    faults.append('the four cuts are not different ones')
                lists(needs, axis, 1)
                draw(name, view, needs)
                hold(True)
                thresholds(background)
                held, trail, last_colors = [1], [], None
                colors = curves()
                for row in (2, 0, 1, 3, 1, 1, 0, 'by hand 3', 2, 3, 0):
                    if isinstance(row, str):                    # The user holds another one.
                        row = int(row.split()[-1])
                        shown_before = curves()
                        lists(needs, axis, row)
                        draw(name, view, needs)
                        held.append(row)
                        # What the slider added last stays until its next step.
                        last = trail[-1][0]
                        expected = [*held, last]
                        trail.append((row, 'by hand'))
                    else:
                        slide(row)
                        expected = [*held, row]
                        trail.append((row, 'slider'))
                    if view in KEEP_NOTHING:
                        expected = [row]
                    now = curves()
                    wanted_ = {}
                    for each in expected:
                        wanted_.update(known[each])
                    count['steps'] += 1
                    if set(now) != set(wanted_):
                        found, others_ = names_of(now, known)
                        faults.append(f'after {[f"{r} {how}" for r, how in trail][-4:]} it shows the cuts {found} and {others_} other curves, expected {sorted(set(expected))}')
                    if view not in KEEP_NOTHING:
                        turned = [key for key in now if key in colors and not set(colors[key]) <= set(now[key])]
                        if turned:
                            faults.append(f'after {[f"{r} {how}" for r, how in trail][-3:]} {len(turned)} held curves have another color: {[(colors[key], now[key]) for key in turned][:3]}')
                        colors = {key: colors[key] if key in colors else now[key] for each in held for key in known[each] if key in now}
                        if trail[-1][1] == 'slider' and row not in held and not os.environ.get('OLD_COLORS'):
                            on = {key for each in held for key in known[each]}
                            own = {key: now[key] for key in now if key in known[row] and key not in on}
                            own_colors, same_ = colors_of(own, {key: now[key] for key in now if key in on})
                            if last_colors is not None and own_colors != last_colors:
                                faults.append(f'after {[f"{r} {how}" for r, how in trail][-3:]} the slider draws in {own_colors}, before in {last_colors}')
                            most = max([sum(len(now[key]) for key in now if key[0] == n and now[key] != ['']) for n in range(len(figure.axes))], default=0)
                            if same_ and most <= 10:            # There are ten colors.
                                faults.append(f'after {[f"{r} {how}" for r, how in trail][-3:]} a curve of the slider has the color of a held one: {same_}')
                            last_colors = own_colors
                    if view is not None and unavailable():
                        faults.append(analysis.summary.text()[:100])
                faults += errors
                errors.clear()
                count['plots'] += 1
                if faults:
                    count['wrong'] += 1
                    print('WRONG', text + ':', '; '.join(str(each) for each in faults[:4]), f'({len(faults)} faults)', flush=True)
                else:
                    print('     ', text, 'right', flush=True)
                hold(False)
    say(not count['wrong'] and count['plots'], f'{which}: {count}')


def bands_():
    """Percentile bands: one band for each dataset over all frequencies of the list."""
    count = dict(steps=0, wrong=0)
    for background in False, True:
        thresholds(False)
        two_files(('one', 'two'))
        slide_over('elevation')
        if not button_('pbp').isChecked():
            button_('pbp').click()
        idle()
        known = {}
        def choose_(row):
            parameters(frequency='all', azimuth='all', elevation=row, polarization='VV')
        for row in range(4):
            choose_(row)
            draw('azimuth_rect', None, ['azimuth'])
            known[row] = curves()
        print('      a cut has', len(known[0]), 'curves and bands', sorted(key[1] for key in known[0]))
        choose_(1)
        draw('azimuth_rect', None, ['azimuth'])
        hold(True)
        thresholds(background)
        for row in 2, 0, 1, 3, 1, 0:
            slide(row)
            now, expected = curves(), {**known[1], **known[row]}
            count['steps'] += 1
            if set(now) != set(expected):
                count['wrong'] += 1
                print('WRONG', 'in the background' if background else 'directly', 'at', row, names_of(now, known), flush=True)
        hold(False)
        button_('pbp').click()
        idle()
    say(not count['wrong'], f'percentile bands: {count}')


def random_(number):
    seed = int(os.environ.get('SEED', 1))
    rng = np.random.default_rng(seed)
    kinds = [('azimuth_rect', None, ['azimuth']), ('azimuth_polar', None, ['azimuth']), ('frequency', None, ['frequency']),
             ('phase', 'Magnitude + phase', ['azimuth']), ('phase', 'I/Q trajectory', ['azimuth']), ('phase', 'Phase residual A − B', ['frequency']),
             ('phase', 'Frequency phase-slope fit', ['frequency']), ('polarization', None, ['azimuth'])]
    names = 'one', 'two', 'three'
    count = dict(plots=0, actions=0, wrong=0)
    submit = plot_jobs.PlotJobRunner.submit

    def slow(self, compute, publish):
        wait_ = float(rng.uniform(0., .1))

        def later(cancelled):
            time.sleep(wait_)
            return compute(cancelled)
        submit(self, later, publish)
    plot_jobs.PlotJobRunner.submit = slow
    while count['actions'] < number and count['wrong'] < 5:
        name, view, needs = kinds[int(rng.integers(len(kinds)))]
        if name == 'polarization':
            page('polarization')
            view = analysis.pol_view.itemText(int(rng.integers(analysis.pol_view.count())))
        axis = str(rng.choice([each for each in AXES if each not in needs and not slider_axis_error('engineering_' + name if view else name, each)]))
        thresholds(False)
        two_files(names, elevations=((0., 5., 10., 15.),) * 3, azimuths=(np.arange(5., 360., 30.),) * 3, ghz=(np.linspace(8., 12., 9),) * 3)
        slide_over(axis)
        steps = 4 if axis == 'elevation' else 6
        chosen = ['one', 'two']
        only_a = view is not None
        known = {}

        def pick(datasets):
            if only_a:
                choose(analysis.dataset_combo, datasets[0])
                if view == 'Phase residual A − B':
                    choose(analysis.reference_combo, datasets[1])
                    if (analysis.dataset_combo.currentText(), analysis.reference_combo.currentText()) != tuple(datasets):
                        errors.append(f'A and B are {analysis.dataset_combo.currentText()}, {analysis.reference_combo.currentText()}, chosen {datasets}')
            else:
                select(*datasets)
        select(*names)
        lists(needs, axis, 0)
        draw(name, view, needs)
        # One dataset at a time: GRIM draws after each choice.
        choices = [['one', 'two'], ['three', 'two']] if only_a else [['one'], ['two'], ['one', 'three'], ['one', 'two', 'three']]
        for datasets in choices:
            pick(datasets)
            for row in range(steps):
                lists(needs, axis, row)
                draw(name, view, needs)
                known[tuple(datasets), row] = curves()
        now_ = choices[0]
        pick(now_)
        row = int(rng.integers(steps))
        lists(needs, axis, row)
        draw(name, view, needs)
        hold(True)
        held, own, holding, trail = dict(known[tuple(now_), row]), {}, True, [f'at {row}']
        colors = curves()
        count['plots'] += 1
        for _ in range(int(rng.integers(6, 16))):
            kind = str(rng.choice(['slide', 'slide', 'slide', 'slide', 'fast', 'hand', 'hand', 'rush', 'threshold', 'datasets', 'hold', 'play']))
            count['actions'] += 1
            if kind == 'threshold':
                back = bool(rng.integers(2))
                thresholds(back)
                trail.append('in the background' if back else 'directly')
                continue
            if kind == 'hold':
                holding = not holding
                hold(holding)                                   # Without another plot in between, the curve of the slider stays its own.
                idle()
                if holding:
                    colors = {key: value_ for key, value_ in curves().items() if key in held}
                trail.append('Hold on' if holding else 'Hold off')
                continue
            if kind == 'datasets':
                now_ = choices[int(rng.integers(len(choices)))]
                trail.append(f'datasets {now_}')
                if only_a:                                      # Another A or B is drawn at once, by hand.
                    pick(now_)
                    idle()
                    draw(name, view, needs)
                else:
                    pick(now_)
                    draw(name, view, needs)
                kind = 'hand'
            elif kind == 'hand':
                row = int(rng.integers(steps))
                trail.append(f'by hand {row}')
                lists(needs, axis, row)
                draw(name, view, needs)
            elif kind == 'rush':                                # By hand while a step of the slider waits or is calculated.
                step = int(rng.choice([each for each in range(steps) if each != bar.slider.value()]))
                bar.slider.setValue(step)
                # Not before the 40 ms have passed that a step waits: nobody selects another cut and plots it in that time.
                end = time.monotonic() + float(rng.uniform(.06, .2))
                while time.monotonic() < end or bar._debounce.isActive():
                    app.processEvents()
                    time.sleep(.002)
                row = int(rng.integers(steps))
                trail.append(f'slider {step}, at once by hand {row}')
                lists(needs, axis, row)
                draw(name, view, needs)
                if holding:                                     # The step came too late, was in time, or its place was not reached.
                    shown, cut = curves(), known[tuple(now_), row]
                    own = next((each for each in (own, {}, known[tuple(now_), step]) if set(shown) == {*held, *cut, *each}), own)
                kind = 'hand'
            elif kind == 'play':
                bar.btn_play.click()
                end = time.monotonic() + float(rng.uniform(.1, .6))
                while time.monotonic() < end:
                    app.processEvents()
                    time.sleep(.002)
                bar.stop_play()
                idle()
                trail.append(f'Play to {bar.slider.value()}')
                row = 0 if bar.slider.value() else 1            # Play may have stopped before its first step.
                slide(row)
                trail.append(f'slider {row}')
                kind = 'slide'
            else:
                for _again in range(3 if kind == 'fast' else 1):
                    row = int(rng.choice([each for each in range(steps) if each != bar.slider.value()]))
                    bar.slider.setValue(row)
                    if kind == 'fast':
                        end = time.monotonic() + float(rng.uniform(0., .08))
                        while time.monotonic() < end:
                            app.processEvents()
                            time.sleep(.002)
                idle()
                trail.append(f'slider {row}{" after others" if kind == "fast" else ""}')
                kind = 'slide'
            cut = known[tuple(now_), row]
            if not holding:
                expected, held, own = dict(cut), dict(cut), {}
            elif kind == 'slide':
                own = {key: value_ for key, value_ in cut.items() if key not in held}
                expected = {**held, **own}
            else:
                held.update(cut)
                own = {key: value_ for key, value_ in own.items() if key not in held}
                expected = {**held, **own}
            shown = curves()
            faults = []
            if holding and kind == 'slide' and own and not os.environ.get('OLD_COLORS') and view != 'I/Q trajectory':
                mine_, same_ = colors_of({key: shown[key] for key in own if key in shown}, {key: shown[key] for key in held if key in shown})
                most = max([sum(len(shown[key]) for key in shown if key[0] == n) for n in range(len(figure.axes))], default=0)
                alone = all(len(shown[key]) == 1 for key in shown)
                if same_ and most <= 10 and alone:
                    faults.append(f'the slider draws in the color of a held curve: {same_}')
            if set(shown) != set(expected):
                found, others_ = names_of(shown, known)
                want, _n = names_of(expected, known)
                faults.append(f'it shows {found} and {others_} others, expected {want}')
            if kind == 'hand':                                  # Drawn again by hand, a held cut takes the next color, as it always did.
                colors = {key: value_ for key, value_ in colors.items() if key not in cut}
            if holding:
                # Curves of two cuts that lie on each other can't be told apart here.
                turned = [(colors[key], shown[key]) for key in shown if key in colors and key in held and len(colors[key]) == len(shown[key]) == 1 and colors[key] != shown[key]]
                if turned:
                    faults.append(f'{len(turned)} held curves have another color {turned[:3]}')
            faults += errors
            errors.clear()
            colors = {key: colors[key] if key in colors and holding else value_ for key, value_ in shown.items() if key in held}
            if faults:
                count['wrong'] += 1
                print('WRONG', view or name, 'slider over', axis, '|', ', '.join(trail), '|', '; '.join(str(each)[:400] for each in faults), flush=True)
                break
        hold(False)
        thresholds(False)
    plot_jobs.PlotJobRunner.submit = submit
    say(not count['wrong'] and count['actions'], f'random use, seed {seed}: {count}')


for part_149 in mine_149:
    word_149, _, value_149 = part_149.partition('=')
    kind_149, _, only_149 = value_149.partition(':')
    KINDS[:] = [each for each in only_149.split(',') if each]
    began_149 = time.monotonic()
    try:
        {'each': lambda: each_kind(kind_149), 'bands': bands_, 'random': lambda: random_(int(value_149 or 80))}[word_149]()
    except Exception:
        say(False, f'{part_149}: {traceback.format_exc()[-1500:]}')
    print(f'## {part_149}: {time.monotonic() - began_149:.0f} s', flush=True)
print(bad, 'WRONG', flush=True)
window._confirm_python_script_close = lambda *_: True
from probe_kit import leave
leave(0)
