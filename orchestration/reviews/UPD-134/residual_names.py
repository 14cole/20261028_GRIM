"""UPD-134 and 135: names, colors and legends of held curves in Phase residual A − B, in the real window.

    WORK=EMPTY_FOLDER PYTHONPATH=CHECKOUT:CHECKOUT/tools/GHOST python residual_names.py PICTURES [PART ...]

curves   one to twelve held curves with the same B: each entry names the curve of its color, compared with the values in the files
others   curves that subtract different datasets; another B for the same A; A and B chosen in Options
again    drawn again, a color of the user's, a dataset removed, four themes, the button, Update, a drag, a zoom
names    long, short and unlike names of A and B
crowded  two to ten looks with long names in three windows, with one B and with several
markers  three markers on each of up to nine curves
exports  files and a slide: the legend is there too, and the window stays as it was
views    other views before and after it, also the I/Q views that need a dataset B: nothing of B in their legends
"""
import re
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
pattern = HERE.parent / 'UPD-130' / 'panel_legends.py'
parts, sys.argv[2:] = sys.argv[2:] or ['curves', 'others', 'again', 'names', 'crowded', 'markers', 'exports', 'views'], ['curves']
exec(compile(pattern.read_text(encoding='utf-8').split("\nfor part in wanted:")[0].replace('HERE = Path(__file__).resolve().parent', f'HERE = Path({str(pattern.parent)!r})'), str(pattern), 'exec'))
from PySide6.QtCore import Qt
from matplotlib.colors import to_hex
from GRIM_Backend.ui import panel_legends
RESIDUAL = 'Phase residual A − B'
called = []             # the names of the files, in the order of the table
looks = []              # (A, B, azimuth) of the curves that are drawn, in their order


def field(number):
    """As the field of the other scripts, but the phase between two datasets depends on the azimuth, too."""
    k = 2 * np.pi * f / .299792458
    out = np.empty((len(AZIMUTHS), 1, len(f), 4), complex)
    for a in range(len(AZIMUTHS)):
        for c in range(4):
            out[a, 0, :, c] = (.3 + .2 * number + .03 * a) * (1 + .25 * c) * np.exp(2j * k * (.01 + .004 * number + .002 * a + .003 * c + .0011 * number * a)) * (
                1 + (.2 + .05 * c) * np.exp(2j * k * (.08 + .01 * number)))
    return out


def start(names, size=(1500, 900)):
    """New files of these names, and the view."""
    called[:], looks[:] = names, []
    begin(names, size)
    hold(False)
    button(window, 'phase_analysis').click()
    calm()
    views = window.inline_analysis.phase_view
    views.setCurrentIndex(views.findText(RESIDUAL))
    settle(window, .05)


def draw(a, b, azimuth=0, more=False):
    """As a user does it: two rows of the table, a look, Update. A is the first of the two rows."""
    assert a < b, 'A comes first in the table'
    hold(more)
    choose_rows(window, a, b)
    pick(window.list_az, [azimuth]), pick(window.list_elev, [0]), pick(window.list_pol, [0]), window.list_freq.selectAll()
    settle(window, .05)
    renew()
    analysis = window.inline_analysis
    assert (analysis.dataset_combo.currentText(), analysis.reference_combo.currentText()) == (called[a], called[b]), 'other datasets are chosen'
    note(a, b, azimuth, more)


def note(a, b, azimuth, more=True):
    # Until UPD-135, another dataset B took the place of the curve with the same A and look.
    place = (lambda look: look) if hasattr(window.inline_analysis, '_keep_choice') else (lambda look: (look[0], look[2]))
    looks[:] = [look for look in looks if place(look) != place((a, b, azimuth))] + [(a, b, azimuth)] if more else [(a, b, azimuth)]


def truth_of(a, b, azimuth):
    channel = CHANNELS.index(window.inline_analysis.fixed['polarization'].currentText())
    return np.degrees(np.angle(field(a)[azimuth, 0, :, channel] * field(b)[azimuth, 0, :, channel].conj()))


def lines():
    return [line for line in window.plot_figure.axes[0].lines if not str(line.get_label()).startswith('_')]


def entries():
    window.plot_canvas.draw()
    legend = window.plot_figure.axes[0].get_legend()
    return None if legend is None or not legend.get_visible() else [text.get_text().replace('\n', ' ') for text in legend.get_texts()]


def names_look(said, look):
    """Whether an entry says what a look has of its own, also if its names are shortened."""
    a, b, azimuth = look
    dataset, place = called[a] * (len({a for a, _, _ in looks}) > 1), f'azimuth={azimuth} deg' * (len({z for _, _, z in looks}) > 1)
    minus = f' minus {called[b]}' * (len({b for _, b, _ in looks}) > 1)
    if minus and hasattr(panel_legends, '_datasets_and_places'):         # Since UPD-136, what is subtracted stands before the place.
        dataset, minus = dataset + minus, ''
    want = ' | '.join(filter(None, (dataset.strip(), place))) + minus
    plain = lambda text: re.sub(r'\s', '', text)         # A line can break inside a long word.
    return re.fullmatch('.*'.join(re.escape(plain(piece)) for piece in said.split('…')), plain(want)) is not None


def rules(picked=False):
    """Every entry names one look, and the curve of its color holds the difference of the two files at that look."""
    wrong, drawn, said = [], lines(), entries()
    if len(window.plot_figure.axes) != 1 or len(drawn) != len(looks):
        return [f'{len(window.plot_figure.axes)} panels, {len(drawn)} curves for {len(looks)} looks']
    close = lambda line, look: np.abs((line.get_ydata() - truth_of(*look) + 180.) % 360. - 180.).max() < 1e-2
    for look in looks:
        if sum(close(line, look) for line in drawn) != 1:
            wrong.append(f'{look}: {sum(close(line, look) for line in drawn)} curves hold its values')
    title = window.plot_figure.axes[0].get_title()
    if not re.fullmatch(rf'{re.escape(called[looks[-1][0]])} \| .*azimuth={looks[-1][2]} deg.*\nminus {re.escape(called[looks[-1][1]])} \| .*', title):
        wrong.append(f'the title is {title!r}')
    if len(looks) == 1:
        return wrong + ([f'a single curve has a legend: {said}'] if said is not None else []) + faults()
    if said is None:
        return [*wrong, 'there is no legend']
    legend = window.plot_figure.axes[0].get_legend()
    for proxy, text in zip(legend.legend_handles, said):
        named = [look for look in looks if names_look(text, look)]
        if len(named) != 1:
            wrong.append(f'{text!r} names {len(named)} looks')
            continue
        same = [line for line in drawn if (line.get_color(), line.get_linestyle()) == (proxy.get_color(), proxy.get_linestyle()) and close(line, named[0])]
        if len(same) != 1:
            wrong.append(f'{text!r}: {len(same)} curves of its color hold its values')
    colors = [to_hex(line.get_color()) for line in drawn]
    if len(looks) <= 10 and not picked and len(set(colors)) != len(colors):
        wrong.append(f'the same color twice: {colors}')
    if not any('minus' in name for name in called) and any('minus' in text for text in said) != (len({b for _, b, _ in looks}) > 1):
        wrong.append(f'dataset B is {"" if any("minus" in text for text in said) else "not "}named: {said[:2]}')
    return wrong + faults()


def check(what, picked=False, picture=None):
    wrong, said = rules(picked), entries()
    say(not wrong, f'{what}: plot {share():.0%} wide' + ''.join(f'; {each}' for each in wrong[:4]) + (f' | {said[:3]}' if said else ''))
    if picture or wrong:
        save(picture or f'WRONG {what}'[:90])


def curves():
    start(['rocket', 'plate', 'sphere', 'empty'])
    draw(0, 3)
    check('one curve')
    for a, azimuth in (1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (0, 2), (1, 2), (2, 2), (0, 3), (1, 3), (2, 3):
        draw(a, 3, azimuth, more=True)
        if len(looks) <= 10:
            check(f'{len(looks)} curves', picture=f'{len(looks)} curves' if len(looks) in (3, 10) else None)
        else:
            wrong = [each for each in faults() if 'legend' in each or 'cut' in each]
            say(not wrong and len(lines()) == len(looks), f'{len(looks)} curves, {len({line.get_color() for line in lines()})} colors, plot {share():.0%} wide' + ''.join(f'; {each}' for each in wrong[:4]))
    start(['rocket', 'empty'])
    draw(0, 1)
    for azimuth in 1, 2, 3, 4, 5:
        draw(0, 1, azimuth, more=True)
        check(f'one dataset, {azimuth + 1} azimuths', picture='six azimuths' if azimuth == 5 else None)


def others():
    start(['rocket', 'plate', 'sphere', 'empty 1', 'empty 2'])
    draw(0, 3)
    draw(1, 3, more=True)
    check('the same B')
    draw(2, 4, more=True)
    check('a third with another B', picture='two datasets B')
    draw(0, 4, more=True)
    check('another B for the first one')
    draw(1, 4, more=True)
    check('and for the second one')
    draw(0, 3, 2, more=True)
    check('another look and the first B again', picture='looks and datasets B')
    draw(0, 3)
    draw(0, 4, more=True)
    check('the same A with two datasets B', picture='one A and two datasets B')
    draw(0, 4, 1, more=True)
    check('and another look')
    # A and B chosen in Options: a dataset can be A in one curve and B in another.
    start(['rocket', 'plate', 'sphere'])
    choose_rows(window, 0, 1, 2)
    # Another dataset A in Options shows the first channel of its file, which is HH here.
    channel = next(n for n in range(window.list_pol.count()) if window.list_pol.item(n).text() == 'HH')
    pick(window.list_az, [0]), pick(window.list_elev, [0]), pick(window.list_pol, [channel]), window.list_freq.selectAll()
    renew()
    analysis = window.inline_analysis
    looks[:] = [(0, 1, 0)]
    check('Options: rocket minus plate')
    hold(True)
    before = 1
    for a, b in (2, 1), (2, 0), (1, 0), (0, 2):
        if analysis.dataset_combo.currentIndex() != a:
            analysis.dataset_combo.setCurrentIndex(a)       # draws A minus the dataset B that was chosen before ...
            calm()
            note(a, before, 0)
        if before != b:
            analysis.reference_combo.setCurrentIndex(b)     # ... and this adds a curve, or took its place until UPD-135
            calm()
            note(a, b, 0)
        before = b
        check(f'Options: {called[a]} minus {called[b]}', picture='each a dataset B of its own' if (a, b) == (0, 2) else None)


def again():
    start(['rocket', 'plate', 'sphere', 'empty 1', 'empty 2'])
    draw(0, 3), draw(1, 3, more=True), draw(2, 4, more=True)
    was = {line._grim_dataset_key: line.get_color() for line in lines()}
    for a, b in (1, 3), (0, 3), (2, 4), (0, 3):
        draw(a, b, more=True)
        now = {line._grim_dataset_key: line.get_color() for line in lines()}
        say(now == was, f'{called[a]} drawn again: the colors {"stay" if now == was else f"were {was}, now {now}"}')
        check('   and the names')
    keys = [line._grim_dataset_key for line in lines()]
    window._set_dataset_plot_style([keys[0]], color='#ff00ff')
    settle(window, .1)
    say('#ff00ff' in [line.get_color() for line in lines()], 'a color picked for one dataset')
    check('   and the names', picked=True)
    draw(looks[0][0], looks[0][1], more=True)
    say('#ff00ff' in [line.get_color() for line in lines()], 'and drawn again')
    check('   and the names', picked=True)
    window._set_dataset_plot_style([keys[0]])
    settle(window, .1)
    check('and taken back')
    for theme in 'Windows Classic', 'Colorful', 'Neutral Dark', 'Dark':
        window._apply_application_palette(theme, persist=False)
        settle(window, .15)
        check(theme, picture=theme if theme == 'Windows Classic' else None)
    window.chk_plot_legend.setChecked(False), settle(window, .1)
    say(entries() is None and share() > .75 and len(lines()) == 3, f'button off: {entries()}, plot {share():.0%} wide')
    window.btn_grid.setChecked(not window.btn_grid.isChecked()) if hasattr(window, 'btn_grid') else None
    settle(window, .1)
    say(entries() is None, f'and Grid: {entries()}')
    draw(looks[-1][0], looks[-1][1], looks[-1][2], more=True)
    say(entries() is None, f'and Update: {entries()}')
    window.chk_plot_legend.setChecked(True), settle(window, .1)
    check('button on')
    was = move(shown()[0][1], -120., -60.)
    now = shown()[0][1].get_window_extent()
    off = max(abs(now.x0 - was.x0 + 120.), abs(now.y0 - was.y0 + 60.))
    say(off < 2, f'dragged, off by {off:.1f}')
    limits = window.plot_figure.axes[0].get_xlim()
    window.plot_figure.axes[0].set_xlim(9., 10.)
    window.plot_canvas.draw()
    now = shown()[0][1].get_window_extent()
    off = max(abs(now.x0 - was.x0 + 120.), abs(now.y0 - was.y0 + 60.))
    say(off < 30, f'after a zoom {off:.1f} dots from there')
    window.plot_figure.axes[0].set_xlim(limits)
    window.chk_plot_legend.setChecked(False), window.chk_plot_legend.setChecked(True), settle(window, .1)
    check('off and on: beside the plot again')
    key = lines()[0]._grim_dataset_key
    window._remove_plot_dataset(key)
    settle(window, .1)
    looks[:] = [look for look in looks if any(np.abs((line.get_ydata() - truth_of(*look) + 180.) % 360. - 180.).max() < 1e-2 for line in lines())]
    found = [each for each in rules() if 'title' not in each]      # The title names the newest curve, also if it is the one removed.
    say(len(looks) == 2 and not found, f'one dataset removed: {entries()}' + ''.join(f'; {each}' for each in found[:4]))
    window._remove_plot_dataset(lines()[0]._grim_dataset_key)
    settle(window, .1)
    say(len(lines()) == 1 and entries() is None, f'two removed: {len(lines())} curve, legend {entries()}')
    draw(1, 3)
    check('Hold off: a single one')


def names():
    end = ', smoothed and calibrated'
    sets = {
        'short': ['rocket', 'plate', 'cone', 'empty A', 'empty B'],
        'long, alike at the start': [f'sounding rocket with four large fins, run {n}' for n in (1, 2, 3, 4, 5)],
        'long, alike at the start and the end': [f'sounding rocket with four large fins, run {n}{end}' for n in (1, 2, 3, 4, 5)],
        'long, A and B unlike': [*(f'sounding rocket with four large fins, run {n}{end}' for n in (1, 2, 3)), *(f'empty range with the absorber in place, day {n}{end}' for n in (1, 2))],
        'long, all unlike': ['sounding rocket with four large fins and an inlet on top', 'plate of ten by ten inches, calibrated with the 12 in sphere', 'latch behind the door of the first bay, door open',
                             'empty range with the absorber in place, before the rocket', 'support without a target, after the plate, with the lid shut'],
        'one long word': ['rocketwithfourlargefinsandaninletontop' + letter for letter in 'ABCDE'],
        'underscore first': ['_rocket', '_plate', '_cone', '_empty A', '_empty B'],
        'made by GRIM': ['latch', 'latch [PC (0.3, -0.2, 0.1) in]', 'latch [PC (0.3, -0.2, 0.2) in]', 'latch [PC (0.3, -0.2, 0.3) in]', 'latch [PC (0.3, -0.2, 0.4) in]'],
        'dollar signs': [f'gap of $0.{n}$ in, budget of 5$' for n in (1, 2, 3, 4, 5)],
        'one name begins the other': ['rocket', 'rocket with four large fins', 'rocket with four large fins, door open', 'rocket with four large fins, door open, latches off', 'rocket with four large fins, door open, latches off, day 2'],
        'minus in the name': ['rocket minus door', 'plate minus door', 'cone', 'door', 'door minus latch'],
    }
    for title, each in sets.items():
        start(each)
        draw(0, 3), draw(1, 3, more=True)
        check(f'{title}, two')
        draw(2, 3, more=True)
        check(f'{title}, three')
        draw(1, 4, more=True)
        check(f'{title}, three, two datasets B', picture=f'names {title}')
        draw(0, 4, 2, more=True)
        check(f'{title}, and two looks')


def crowded():
    for title, each in ('one B', (4, 4, 4)), ('two datasets B', (3, 4, 3)):
        start([f'sounding rocket with four large fins, run {n}' for n in (1, 2, 3)] + ['empty range with the absorber in place, day 1', 'empty range with the absorber in place, day 2'])
        for size in (1100, 700), (1280, 720), (1500, 900):
            window.resize(*size)
            settle(window, .3)
            for number, (a, azimuth) in enumerate([(a, z) for z in range(4) for a in range(3)][:10], 1):
                draw(a, each[a], azimuth, more=number > 1)
                if number > 1:
                    check(f'{size[0]} x {size[1]}, {title}, {number} looks', picture=f'crowded {title} {size[0]} {number}' if number in (4, 10) else None)


def markers():
    start(['rocket', 'plate', 'sphere', 'empty 1', 'empty 2'])

    def click(line, at):
        x, y = line.get_transform().transform(line.get_xydata()[at])
        for what in 'button_press_event', 'button_release_event':
            window.plot_canvas.callbacks.process(what, MouseEvent(what, window.plot_canvas, x, y, button=1))
        settle(window, .1)
    draw(0, 3)
    window.btn_markers.setChecked(True)
    for number, (a, azimuth) in enumerate([(a, z) for z in range(4) for a in range(3)][:9], 1):
        if number > 1:
            draw(a, 4 if a == 2 else 3, azimuth, more=True)
        placed = len(window._plot_marker_list())
        check(f'{number} curves, {placed} markers, {len({line.get_color() for line in lines()})} colors')
        for at in 5, 45, 85:             # A click on a marker that is there already takes it away.
            click(lines()[-1], at)
    say(placed > number, f'{placed} markers on {number} curves')
    window.btn_markers.setChecked(False)


def exports():
    from GRIM_Backend.reports.figure_capture import PlotFigureSource
    start(['rocket', 'plate', 'sphere', 'empty 1', 'empty 2'])

    def seen():
        settle(window, .2)
        window.plot_canvas.draw()
        return np.asarray(window.plot_canvas.buffer_rgba())[..., :3].astype(int)
    for count in 1, 2, 3:
        draw(count - 1, 4 if count == 3 else 3, more=count > 1)
        before = seen()
        for ending in 'png', 'pdf', 'svg':
            QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (str(pictures / f'export {count}.{ending}'), 'PNG Files (*.png)'))
            window._export_plot()
            say(not differ(before, seen()), f'{count}, as {ending}: {differ(before, seen())} dots of the window differ')
        _label, spec = PlotFigureSource(window).capture('plotting')
        (pictures / f'slide {count}.png').write_bytes(spec.image_png)
        say(not differ(before, seen()), f'{count}, a slide: {differ(before, seen())} dots of the window differ')
    text = (pictures / 'export 3.svg').read_text(encoding='utf-8')
    say('<svg' in text and len(text) > 5000, f'the SVG has {len(text):,} characters')


def views():
    start(['rocket', 'plate', 'sphere', 'empty 1', 'empty 2'])
    analysis = window.inline_analysis
    draw(0, 3), draw(1, 4, more=True)
    check('two curves')
    for title in [analysis.phase_view.itemText(n) for n in range(analysis.phase_view.count())]:
        if title == RESIDUAL:
            continue
        analysis.phase_view.setCurrentIndex(analysis.phase_view.findText(title))       # Hold stays on
        calm()
        renew()
        said = [text.get_text() for _ax, legend in shown() for text in legend.get_texts()]
        window.plot_canvas.draw()
        fine = not any('minus' in text for text in said)
        choose_rows(window, 0, 3)
        renew()
        said = [text.get_text() for _ax, legend in shown() for text in legend.get_texts()]
        fine = fine and not any('minus' in text for text in said)
        say(fine, f'{title}, with Hold: {[text.replace(chr(10), " ") for text in said][:4]}')
        analysis.phase_view.setCurrentIndex(analysis.phase_view.findText(RESIDUAL))
        calm()
        hold(False)
        looks[:] = []
        draw(0, 3)
        check(f'   after it, one curve')
        draw(1, 4, more=True)
        check(f'   and a second one')


for part in parts:
    print(f'== {part}', flush=True)
    try:
        globals()[part]()
    except Exception:
        say(False, f'{part} ended: {traceback.format_exc()[-1500:]}')
print(bad, 'WRONG', flush=True)
leave(0)
