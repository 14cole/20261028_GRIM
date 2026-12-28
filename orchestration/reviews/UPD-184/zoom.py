"""UPD-184 in the real window: the plot of the PO Solver tab is zoomed and moved with real events of the mouse.

    python zoom.py CHECKOUT OUT [part ...]                  SEED=1  MANY=150  START=theme  PICTURES=folder

random    four runs of the example rocket with other looks and materials; MANY random steps: the wheel, drags, other runs, frequencies,
          elevations, polarizations, axes, themes and sizes. After each step: is the pointer still over the same place of the plot, did it
          grow by the promised factor, does it stay within all samples and levels and above two samples and 0.5 dB, is a zoom kept exactly
          where a curve still runs through it, and is all of it shown elsewhere? What is shown at first comes from a new plot of these runs.
clicks    a click takes the look next to the pointer, a drag, a double click and the other buttons take none
numbers   the numbers at both axes are different ones and right, and so is the text above the plot, however far it is zoomed
plotting  Show in Plotting hands over the same, zoomed or not
odd       the wheel and the mouse without a run, beside the axes, and while the plot changes or its runs are removed in the middle of a drag
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
source = HERE.parent / 'UPD-183/drops.py'
wanted_184 = sys.argv[3:] or ['random', 'clicks', 'numbers', 'plotting', 'odd']
sys.argv[3:] = ['none']
exec(compile(source.read_text(encoding='utf-8').split('\n# ---- what a person sees')[0].replace("Probe('drops'", "Probe('zoom'"), str(source), 'exec'))
from PySide6.QtCore import QEvent
from PySide6.QtGui import QMouseEvent, QWheelEvent
from PySide6.QtWidgets import QApplication
from GRIM_Backend.po.plot import ResultPlot
from GRIM_Backend.ui.palette import APPLICATION_PALETTES

MANY = int(os.environ.get('MANY') or 150)
LEFT, RIGHT, NO = Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton, Qt.MouseButton.NoButton
FREE = Qt.KeyboardModifier.NoModifier
plot, screen = page.plot, page.plot.canvas


def solve(skins, ghz, az, el):
    listed.use({key: skins.get(key, '') for key in listed.lines()})
    for key, text in dict(frequencies_ghz=ghz, azimuths_deg=az, elevations_deg=el).items():
        entry = page.axes[key]
        if ':' in text:
            entry.set_range(*map(float, text.split(':')))
        else:
            entry.list.setText(text)
        entry.mode.setCurrentIndex(int(':' in text))
    p.pump(lambda: not page._look.isActive(), what='the entries')
    count = len(page.runs.runs)
    page.solve_button.click()
    p.pump(lambda: len(page.runs.runs) > count or page.error.isVisible(), what='the run')
    if page.error.isVisible():
        say(False, f'refused: {page.error.text()}')
    return page.runs.runs[-1]


def limits(of=None):
    axes = (of or plot).figure.axes[0]
    return np.array([axes.get_xlim(), axes.get_ylim()])


def drawn():
    p.pump()
    screen.draw()


def box():
    """The axes in pixels of the screen, as seen from the upper left corner: left, top, width, height."""
    bounds, ratio = plot.figure.axes[0].bbox, screen.device_pixel_ratio
    return bounds.x0 / ratio, screen.height() - bounds.y1 / ratio, bounds.width / ratio, bounds.height / ratio


def send(kind, at, button, held):
    p.app().sendEvent(screen, QMouseEvent(kind, QPointF(at), QPointF(screen.mapToGlobal(QPoint(int(at.x()), int(at.y())))), button, held, FREE))


def wheel(at, steps):
    p.app().sendEvent(screen, QWheelEvent(QPointF(at), QPointF(screen.mapToGlobal(QPoint(int(at.x()), int(at.y())))), QPoint(), QPoint(0, round(120 * steps)), NO, FREE,
                                          Qt.ScrollPhase.NoScrollPhase, False))


def click(at, button=LEFT):
    send(QEvent.Type.MouseButtonPress, at, button, button)
    send(QEvent.Type.MouseButtonRelease, at, button, NO)


def double_click(at):
    click(at)
    p.pump()                                    # the window goes on between two clicks of a person
    send(QEvent.Type.MouseButtonDblClick, at, LEFT, LEFT)
    send(QEvent.Type.MouseButtonRelease, at, LEFT, NO)


def place(across, down):
    left, top, width, height = box()
    return QPointF(left + across * width, top + down * height)


def share(at):
    """Where this pixel is in the axes: from the left, and from the bottom."""
    left, top, width, height = box()
    return np.array([(at.x() - left) / width, 1 - (at.y() - top) / height])


def at_first():
    """The limits that a new plot of the same runs and choices has."""
    new = ResultPlot()
    new.resize(plot.size())
    new.apply_application_palette(plot._palette)
    new.show_runs(plot._runs)
    new.along.setCurrentIndex(plot.along.currentIndex())
    for key, (_label, choice) in new.at.items():
        choice.setCurrentIndex(plot.at[key][1].currentIndex())
    new.polarization.setCurrentIndex(plot.polarization.currentIndex())
    new._draw()
    found = limits(new) if new.figure.axes else None
    new.deleteLater()
    return found


def bounds_of(first):
    """How far out one may see, and how near: all samples and all levels, two samples and 0.5 dB."""
    curves, key = plot.curves()[0], plot.along.currentData()
    levels = np.concatenate([each for *_rest, each in curves])
    levels = levels[np.isfinite(levels)]
    samples = plot._samples[key]
    return levels.min(), max(2 * np.diff(samples).min(), 1e-4 * np.ptp(first[0])) if len(samples) > 1 else np.ptp(first[0])


def runs_through(part, wider):
    """Whether a curve runs through this part, made wider or smaller by this share: every piece of every curve is cut with it."""
    middle, half = part.mean(axis=1), .5 * np.ptp(part, axis=1) * (1 + wider)
    (left, low), (right_, high) = middle - half, middle + half
    for *_run, own, each in plot.curves()[0]:
        if len(own) == 1 and left <= own[0] <= right_ and low <= each[0] <= high:       # a single look is a marker
            return True
        for (x0, y0), (x1, y1) in zip(zip(own, each), zip(own[1:], each[1:])):
            if not np.isfinite([y0, y1]).all() or x1 < left or x0 > right_:
                continue
            a, b = max(x0, left), min(x1, right_)
            ya, yb = (np.interp([a, b], [x0, x1], [y0, y1]))
            if max(ya, yb) >= low and min(ya, yb) <= high:
                return True
    return False


enter(rocket)
page._choose_units('inches')
nose, body, fins = listed.lines()
begun = time.time()
runs = [solve({}, '3, 4, 5', '0:355:5', '0, 10'), solve({nose: RAM}, '3, 4, 5', '0:355:5', '0, 10'),
        solve({body: RAM, fins: FOAM}, '4', '90:200:2.5', '0'), solve({nose: FOAM}, '4', '0:359.5:0.5', '0')]
p.pump(lambda: not page.job_is_running(), timeout=300, what='the runs')
print(f'{p.tree.name}: 4 runs in {time.time() - begun:.0f} s: {[(run.name, run.state) for run in runs]}, {screen.device_pixel_ratio:g} times the size', flush=True)
page.runs.set_plotted(runs[0], alone=True)
drawn()

if 'random' in wanted_184:
    counts, bad, kept, whole_again, stops = {}, 0, 0, 0, 0
    first = at_first()
    reach = None

    def note(text):
        global bad
        bad += 1
        if bad < 25:
            say(False, f'step {number}, {what}: {text}')

    if not np.allclose(limits(), first):
        say(False, f'at first {limits().tolist()}, a new plot {first.tolist()}')
    out = first.copy()                          # how far out one may see now
    for number in range(MANY):
        what = chance.choices(['wheel', 'drag', 'run', 'cut', 'polarization', 'along', 'theme', 'size', 'double', 'other button'], [40, 25, 10, 8, 4, 2, 2, 2, 4, 3])[0]
        counts[what] = counts.get(what, 0) + 1
        before, lowest, nearest = limits(), *bounds_of(first)
        span = np.ptp(before, axis=1)
        out[1, 0] = min(out[1, 0], lowest - .0601 * np.ptp(first[1]))
        at = place(chance.uniform(.02, .98), chance.uniform(.02, .98))
        where = share(at)
        if what == 'wheel':
            steps = chance.choice([1, 1, 2, 3, 4, .125, .5, -1, -1, -2, -4, -.25])
            wheel(at, steps)
            now = limits()
            grown = np.ptp(now, axis=1) / span
            for axis, small in enumerate((nearest, .5)):
                factor = .85 ** (round(120 * steps) / 120)
                full, least = np.ptp(out[axis]), min(small, np.ptp(first[axis]))
                wish = min(max(factor * span[axis], min(least, span[axis])), full) / span[axis]
                if abs(grown[axis] / wish - 1) > 2e-3:
                    note(f'axis {axis}: {steps} steps make it {grown[axis]:.4f} times as wide, not {wish:.4f} (span {span[axis]:.4g}, least {least:.4g}, all {full:.4g})')
                held = (before[axis, 0] + where[axis] * span[axis] - now[axis, 0]) / np.ptp(now[axis])
                end = np.isclose(now[axis, 0], out[axis, 0], atol=2e-3 * full) or np.isclose(now[axis, 1], out[axis, 1], atol=2e-3 * full)
                stops += bool(end)
                if abs(held - where[axis]) > 2e-3 and not end:
                    note(f'axis {axis}: what was under the pointer at {where[axis]:.3f} is at {held:.3f} now; {before.tolist()} {now.tolist()} at first {first.tolist()} out {out.tolist()} reach {plot._reach.tolist()}')
        elif what == 'drag':
            goal = place(chance.uniform(-.1, 1.1), chance.uniform(-.1, 1.1))
            size, middle = np.array(box()[2:]), .5 * (at + goal)
            send(QEvent.Type.MouseButtonPress, at, LEFT, LEFT)
            for each in (middle, goal):
                send(QEvent.Type.MouseMove, each, NO, LEFT)
            now = limits()
            send(QEvent.Type.MouseButtonRelease, goal, LEFT, NO)
            moved = np.array([goal.x() - at.x(), at.y() - goal.y()]) / size * span
            far = np.hypot(goal.x() - at.x(), goal.y() - at.y()) > 6
            for axis in (0, 1):
                wish = before[axis] - moved[axis] * far
                wish += max(out[axis, 0] - wish[0], 0) - max(wish[1] - out[axis, 1], 0)
                # The axes get a little narrower or wider while they are dragged, as their numbers change.
                if np.abs(now[axis] - wish).max() > 4e-3 * span[axis] + .08 * abs(moved[axis]) + 1e-9:
                    note(f'axis {axis}: dragged by {moved[axis]:.4g} from {before[axis].tolist()} to {now[axis].tolist()}, not {wish.tolist()}')
            if not np.array_equal(limits(), now):
                note('letting go moved it')
        elif what == 'other button':
            other = chance.choice([RIGHT, Qt.MouseButton.MiddleButton])
            send(QEvent.Type.MouseButtonPress, at, other, other)
            send(QEvent.Type.MouseMove, place(.5, .5), NO, other)
            send(QEvent.Type.MouseButtonRelease, place(.5, .5), other, NO)
            if not np.array_equal(limits(), before):
                note(f'{other} moved the plot')
        elif what == 'double':
            double_click(at)
            if not np.allclose(limits(), first):
                note(f'shows {limits().tolist()}, not all of it {first.tolist()}')
            # One can still zoom out as far as a part that was kept from another run, until something is drawn anew.
        else:
            zoomed = not np.allclose(before, first) and plot._part is not None
            axis_before, redrawn = plot.along.currentData(), []
            told = plot.redrawn.connect(lambda: redrawn.append(1))
            if what == 'run':
                page.runs.set_plotted(chance.choice(runs), alone=chance.random() < .5)
            elif what == 'cut':
                choice = chance.choice([choice for _label, choice in plot.at.values()])
                if choice.count():
                    choice.setCurrentIndex(chance.randrange(choice.count()))
            elif what == 'polarization':
                plot.polarization.setCurrentIndex(chance.randrange(plot.polarization.count()))
            elif what == 'along':
                plot.along.setCurrentIndex(chance.randrange(plot.along.count()))
            elif what == 'theme':
                window._apply_application_palette(chance.choice(['Dark', 'Colorful', 'Neutral Dark', 'Windows Classic']), persist=False)
            else:
                window.resize(chance.randrange(1100, 1700), chance.randrange(720, 1000))
            drawn()
            plot.redrawn.disconnect(told)
            if not redrawn:
                if not np.array_equal(limits(), before):
                    note('nothing was drawn anew, but the limits are others')
                continue
            if not plot.figure.axes:
                page.runs.set_plotted(runs[0], alone=True)
                plot.along.setCurrentIndex(0)
                drawn()
                double_click(place(.5, .5))
                first = at_first()
                out = first.copy()
                continue
            first, now = at_first(), limits()
            if zoomed and plot.along.currentData() == axis_before and runs_through(before, -.04):
                kept += 1
                if np.abs(now - before).max() > 1e-12 * np.abs(before).max():
                    note(f'the zoom {before.tolist()} became {now.tolist()}, all of it is {first.tolist()}')
                out = np.stack([np.minimum(first[:, 0], before[:, 0]), np.maximum(first[:, 1], before[:, 1])], axis=1)
            elif not zoomed or plot.along.currentData() != axis_before or not runs_through(before, .04):
                whole_again += 1
                if not np.allclose(now, first):
                    note(f'shows {now.tolist()}, not all of it {first.tolist()}; before {before.tolist()}, zoomed {zoomed}')
                out = first.copy()
            else:
                out = np.stack([np.minimum(first[:, 0], now[:, 0]), np.maximum(first[:, 1], now[:, 1])], axis=1)
        drawn()
        now = limits()
        if (now[:, 0] < out[:, 0] - 1e-6 * np.ptp(out, axis=1)).any() and now[1, 0] < out[1, 0] - 1e-6 * np.ptp(out[1]) - .07 * np.ptp(first[1]):
            note(f'further out than all of it: {now.tolist()}, {out.tolist()}')
        if np.ptp(now[0]) < min(bounds_of(first)[1], np.ptp(first[0])) * .999 and what in ('wheel', 'drag') or np.ptp(now[1]) < .499:
            note(f'nearer than two samples or 0.5 dB: {now.tolist()}')
        if number in (20, 60):
            picture(f'zoom_{number}')
    say(not bad, f'{MANY} random steps {counts}: the zoom kept {kept} times, all shown again {whole_again} times, at an end {stops} times; {bad} wrong')

if 'clicks' in wanted_184:
    picked = []
    plot.picked.connect(picked.append)
    page.runs.set_plotted(runs[0], alone=True)
    plot.along.setCurrentIndex(0)
    drawn()
    double_click(place(.5, .5))
    pause(.7)
    picked.clear()
    samples = np.asarray(runs[0].samples['azimuths'], float)
    bad = 0
    for number in range(14):
        zoomed = number % 2 == 1
        double_click(place(.5, .5))
        pause(.05)
        if zoomed:
            wheel(place(chance.uniform(.1, .9), chance.uniform(.1, .9)), chance.choice([2, 4]))
        drawn()
        pause(QApplication.doubleClickInterval() / 1000 + .1)
        picked.clear()
        at = place(chance.uniform(.03, .97), chance.uniform(.05, .95))
        (left, end), across = limits()[0], share(at)[0]
        look = samples[np.argmin(np.abs(samples - (left + across * (end - left))))]
        kind = ('click', 'click', 'click', 'right', 'drag', 'double', 'shaky')[number // 2]
        if kind == 'click':
            click(at)
        elif kind == 'right':
            click(at, RIGHT)
        elif kind == 'double':
            double_click(at)
        elif kind == 'drag':
            send(QEvent.Type.MouseButtonPress, at, LEFT, LEFT)
            send(QEvent.Type.MouseMove, at + QPointF(30, 0), NO, LEFT)
            send(QEvent.Type.MouseMove, at, NO, LEFT)
            send(QEvent.Type.MouseButtonRelease, at, LEFT, NO)
        else:                                   # a hand that shakes by two pixels still clicks
            send(QEvent.Type.MouseButtonPress, at, LEFT, LEFT)
            send(QEvent.Type.MouseMove, at + QPointF(2, 1), NO, LEFT)
            send(QEvent.Type.MouseButtonRelease, at, LEFT, NO)
        p.pump()
        soon = list(picked)
        pause(QApplication.doubleClickInterval() / 1000 + .15)
        elevation = float(plot._chosen()['elevations'])
        wish = {'click': [(look, elevation)], 'shaky': [(look, elevation)], 'right': [], 'drag': []}.get(kind)
        if kind == 'double':
            wish = [] if zoomed else [(look, elevation)]        # the first click of an unzoomed plot counts at once, as before
        fine = [tuple(map(float, each)) for each in picked] == wish and (zoomed or kind in ('right', 'drag') or soon == picked)
        bad += not fine
        if not fine:
            say(False, f'{kind}, zoomed {zoomed}: took {picked} (at once {soon}), not {wish}')
    say(not bad, f'14 clicks, drags and double clicks, half of them in a zoomed plot: the right look, or none ({QApplication.doubleClickInterval()} ms for a double click)')

if 'numbers' in wanted_184:
    bad, seen_steps = 0, set()
    for number in range(40):
        page.runs.set_plotted(runs[chance.choice([0, 1, 3])], alone=chance.random() < .6)
        plot.along.setCurrentIndex(0 if chance.random() < .8 else plot.along.count() - 1)
        drawn()
        double_click(place(.5, .5))
        spot = place(chance.uniform(.05, .95), chance.uniform(.05, .95))
        for _again in range(chance.randrange(0, 12)):
            wheel(spot, chance.choice([1, 2, 4]))
        drawn()
        axes, now = plot.figure.axes[0], limits()
        for axis, part in ((axes.xaxis, now[0]), (axes.yaxis, now[1])):
            ticks = [(value, label.get_text().replace('\u2212', '-')) for value, label in zip(axis.get_majorticklocs(), axis.get_majorticklabels()) if part[0] - 1e-9 <= value <= part[1] + 1e-9]
            texts = [text_ for _value, text_ in ticks]
            values = np.array([value for value, _text in ticks])
            digits = max((len(text_.partition('.')[2]) for text_ in texts), default=0)
            if len(set(texts)) != len(texts) or len(texts) < 2 or any(abs(float(text_) - value) > .51 * 10. ** -digits for value, text_ in ticks) or axis.get_offset_text().get_text():
                bad += 1
                say(False, f'numbers at {part.tolist()}: {texts}, offset {axis.get_offset_text().get_text()!r}')
            if axis is axes.xaxis and plot.along.currentData() == 'azimuths' and len(values) > 1:
                seen_steps.add((bool(np.ptp(part) > 12), round(float(np.diff(values)[0]), 6)))
        at = place(chance.uniform(.02, .98), chance.uniform(.05, .95))
        send(QEvent.Type.MouseMove, at, NO, NO)
        curves = plot.curves()[0]
        samples = np.unique(np.concatenate([each[2] for each in curves]))
        look = samples[np.argmin(np.abs(samples - (now[0, 0] + share(at)[0] * np.ptp(now[0]))))]
        told = plot.readout.toolTip()
        for run, _name, own, levels in curves:
            here = np.flatnonzero(np.abs(own - look) < 1e-6)
            if len(here) and f'{levels[here[0]]:.1f}' not in told or not told.startswith(f'{look:.6g}'):
                bad += 1
                say(False, f'at {look:g} the text says {told!r}, {run.name} has {levels[here[0]] if len(here) else None}')
    print(f'     steps of the azimuth above 12 degrees {sorted(step for wide, step in seen_steps if wide)}, below {sorted(step for wide, step in seen_steps if not wide)}', flush=True)
    say(not bad, '40 random zooms: the numbers at both axes and the levels next to the pointer')

if 'plotting' in wanted_184:
    page.runs.set_plotted(runs[1], alone=True)
    page.runs.set_plotted(runs[0])
    plot.along.setCurrentIndex(0)
    drawn()
    whole_ = [repr(each) for each in plot.for_plotting()[1:]]
    wheel(place(.4, .5), 4)
    drawn()
    say([repr(each) for each in plot.for_plotting()[1:]] == whole_ and not np.allclose(limits(), at_first()), 'Show in Plotting gets the same cut from a zoomed plot')

if 'odd' in wanted_184:
    def sound(what):
        """No error, and the plot shows a part of its curves with numbers that make sense."""
        drawn()
        errors = [each['error'][:300] for each in p.problems]
        del p.problems[:]
        now = limits() if plot.figure.axes else None
        good = not errors and (now is None or np.isfinite(now).all() and (np.ptp(now, axis=1) > 0).all())
        if good and now is not None and plot.curves()[0]:
            double_click(place(.5, .5))
            good = bool(np.allclose(limits(), at_first())) and not p.problems
        say(good, f'{what}: {errors} {None if now is None else now.round(3).tolist()}')

    page.runs.set_plotted(runs[0], alone=True)
    plot.along.setCurrentIndex(0)
    drawn()
    left, top, width, height = box()
    for what, at in (('below the axes', QPointF(left + width / 2, top + height + 20)), ('left of the axes', QPointF(left - 20, top + 30)), ('above the axes', QPointF(left + 40, 3))):
        before = limits()
        wheel(at, 2)
        click(at)
        double_click(at)
        send(QEvent.Type.MouseButtonPress, at, LEFT, LEFT)
        send(QEvent.Type.MouseMove, place(.5, .5), NO, LEFT)
        send(QEvent.Type.MouseButtonRelease, place(.5, .5), LEFT, NO)
        say(np.array_equal(before, limits()), f'wheel, click and drag {what} change nothing')
    wheel(place(.4, .5), 3)
    send(QEvent.Type.MouseButtonPress, place(.5, .5), LEFT, LEFT)
    send(QEvent.Type.MouseMove, place(.6, .5), NO, LEFT)
    wheel(place(.6, .5), 2)
    send(QEvent.Type.MouseMove, place(.7, .4), NO, LEFT)
    send(QEvent.Type.MouseButtonRelease, place(.7, .4), LEFT, NO)
    send(QEvent.Type.MouseMove, place(.2, .2), NO, NO)
    sound('the wheel in the middle of a drag')
    wheel(place(.4, .5), 3)
    send(QEvent.Type.MouseButtonPress, place(.5, .5), LEFT, LEFT)
    send(QEvent.Type.MouseMove, place(.6, .5), NO, LEFT)
    page.runs.set_plotted(runs[3], alone=True)
    p.pump()
    send(QEvent.Type.MouseMove, place(.7, .4), NO, LEFT)
    plot.along.setCurrentIndex(plot.along.count() - 1)
    p.pump()
    send(QEvent.Type.MouseMove, place(.3, .4) if plot.figure.axes else QPointF(50, 50), NO, LEFT)
    send(QEvent.Type.MouseButtonRelease, QPointF(60, 60), LEFT, NO)
    sound('another run and another axis in the middle of a drag')
    plot.along.setCurrentIndex(0)
    page.runs.set_plotted(runs[0], alone=True)
    drawn()
    wheel(place(.4, .5), 3)
    send(QEvent.Type.MouseButtonPress, place(.5, .5), LEFT, LEFT)
    send(QEvent.Type.MouseMove, place(3, -2), NO, LEFT)
    held = limits()
    p.app().sendEvent(screen, QEvent(QEvent.Type.Leave))
    send(QEvent.Type.MouseMove, place(.2, .2), NO, NO)              # the button was let go outside the window, which nobody told GRIM
    send(QEvent.Type.MouseMove, place(.8, .6), NO, NO)
    say(np.array_equal(held, limits()), 'after the button was let go outside, the plot does not follow the pointer any more')
    sound('letting go outside the window')
    wheel(place(.4, .5), 3)
    send(QEvent.Type.MouseButtonPress, place(.5, .5), LEFT, LEFT)
    send(QEvent.Type.MouseMove, place(.6, .5), NO, LEFT)
    for run in list(runs):
        page.runs.set_plotted(run, False) if 'wanted' in page.runs.set_plotted.__code__.co_varnames else page.runs.remove(run) if hasattr(page.runs, 'remove') else None
    p.pump()
    send(QEvent.Type.MouseMove, QPointF(200, 100), NO, LEFT)
    send(QEvent.Type.MouseButtonRelease, QPointF(210, 110), LEFT, NO)
    wheel(QPointF(200, 100), 1)
    double_click(QPointF(200, 100))
    print(f'     curves left: {len(plot.curves()[0]) if plot._runs else 0}, axes {len(plot.figure.axes)}', flush=True)
    sound('the runs are gone in the middle of a drag')

for each in p.problems:
    say(False, f"{each['where']}: {each['error'][:300]}")
print(f'=== {right} right, {wrong} wrong, {time.time() - started:.0f} s, {p.tree.name}, {" ".join(wanted_184)}, seed {SEED}', flush=True)
leave(bool(wrong))
