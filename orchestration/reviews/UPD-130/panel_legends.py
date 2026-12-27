"""UPD-130: the legends beside the panels of Phase Analysis and Polarization, in the real window.

    WORK=EMPTY_FOLDER PYTHONPATH=CHECKOUT:CHECKOUT/tools/GHOST python panel_legends.py PICTURES [PART ...]

curves   every curve, its color, line and values, and the view, written to curves.json, to compare two versions
truth    every entry names the curve of its color: the dataset, the channel and the look, compared with the values in the file
names    long, short and unlike names, one to three datasets with Hold: nothing covered, nothing cut off, entries that differ
sizes    windows from 1100 x 700 to 2560 x 1400, made smaller and larger again
exports  files and the picture for a slide: the legends beside the panels there too, and the window as it was
use      drag, zoom, another theme, a color picked for a dataset, a curve chosen in the legend, a removed dataset, Hold off again
seconds  how long a drawing takes, and whether a drawing at rest changes anything
"""
import hashlib
import json
import statistics
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
helpers = HERE.parent / 'UPD-126' / 'legend_cases.py'
wanted, sys.argv[2:] = sys.argv[2:] or ['curves', 'truth', 'names', 'sizes', 'exports', 'use', 'seconds'], []
exec(compile(helpers.read_text(encoding='utf-8').split("\nfor part in sys.argv")[0].replace('Path(__file__)', f'Path({str(helpers)!r})'), str(helpers), 'exec'))

VIEWS = (('phase_analysis', 'Magnitude + phase'), ('phase_analysis', 'Frequency phase-slope fit'), ('polarization', 'Channel strengths / ratios'),
         ('polarization', 'HV / VH reciprocity'), ('polarization', 'Channel phase difference'))
CHANNELS = 'HH', 'HV', 'VH', 'VV'
AZIMUTHS = np.arange(0., 6.)
bad = 0


def say(right, text):
    global bad
    bad += not right
    print('right' if right else 'WRONG', text, flush=True)


def field(number):
    """A field that differs by dataset, azimuth and channel: (azimuth, elevation, frequency, channel)."""
    k = 2 * np.pi * f / .299792458
    out = np.empty((len(AZIMUTHS), 1, len(f), 4), complex)
    for a in range(len(AZIMUTHS)):
        for c in range(4):
            out[a, 0, :, c] = (.3 + .2 * number + .03 * a) * (1 + .25 * c) * np.exp(2j * k * (.01 + .004 * number + .002 * a + .003 * c)) * (
                1 + (.2 + .05 * c) * np.exp(2j * k * (.08 + .01 * number)))
    return out


def write(names):
    folder = work / f'panels_{len(list(work.glob("panels_*")))}'
    folder.mkdir()
    for number, name in enumerate(names):
        RcsGrid(AZIMUTHS, [0.], f, list(CHANNELS), rcs=field(number), units=UNITS).save(str(folder / f'{name}.grim'))
    return [str(folder / f'{name}.grim') for name in names]


def calm(longest=10.):
    end = time.monotonic() + longest
    while time.monotonic() < end and (window.inline_analysis._analysis_runner.busy or window._background_job_active() or getattr(window, '_ordinary_plot_pending', False)):
        app.processEvents()
        time.sleep(.003)
    settle(window, .1)


def begin(names, size=(1500, 900)):
    fresh(write(names), size)
    calm()


def renew():
    next(b for b in window.inline_analysis.findChildren(QPushButton) if b.text() == 'Update').click()
    calm()
    window.plot_canvas.draw()


def differ(one, two):
    """Dots that look different. Up to 8 of 255 levels at the edge of a letter can't be seen."""
    return -1 if one.shape != two.shape else int((np.abs(one.astype(int) - two).max(axis=-1) > 8).sum())


def show_view(page, title, dataset=0, azimuth=0):
    hold(False)
    button(window, page).click()
    calm()
    analysis = window.inline_analysis
    views = analysis.phase_view if page == 'phase_analysis' else analysis.pol_view
    assert views.findText(title) >= 0, [views.itemText(n) for n in range(views.count())]
    views.setCurrentIndex(views.findText(title))
    settle(window, .05)
    choose(dataset, azimuth)
    renew()


def choose(dataset, azimuth):
    """One row of the table, one azimuth and all frequencies; Update then takes these."""
    choose_rows(window, dataset)
    pick(window.list_az, [azimuth]), pick(window.list_elev, [0]), pick(window.list_pol, [0]), window.list_freq.selectAll()
    settle(window, .05)


def hold(on):
    window.btn_hold.setChecked(on)


def held(dataset, azimuth=0):
    """One more dataset or look in the same view."""
    hold(True)
    choose(dataset, azimuth)
    renew()


def shown():
    """The panels that have a legend, with it."""
    return [(ax, ax.get_legend()) for ax in window.plot_figure.axes if ax.get_legend() is not None and ax.get_legend().get_visible()]


def faults(entries_differ=True, all_curves=True):
    """What a legend covers, what is cut off, entries that are the same, y labels that run into each other."""
    window.plot_canvas.draw()
    figure, renderer, wrong = window.plot_figure, window.plot_canvas.get_renderer(), []
    parts = {}
    for n, ax in enumerate(figure.axes):
        parts[f'panel {n}'] = ax.get_window_extent(renderer)
        for what, text in ('title', ax.title), ('x label', ax.xaxis.label), ('y label', ax.yaxis.label):
            if text.get_text().strip():
                parts[f'{what} {n}'] = text.get_window_extent(renderer)
        for axis, low, high in (ax.xaxis, *sorted(ax.get_xlim())), (ax.yaxis, *sorted(ax.get_ylim())):
            for tick in axis.get_major_ticks():
                if tick.label1.get_text() and tick.label1.get_visible() and low <= tick.get_loc() <= high:
                    parts[f'number {tick.label1.get_text()} of panel {n}'] = tick.label1.get_window_extent(renderer)
    boxes = [legend.get_window_extent(renderer) for _ax, legend in shown()]
    for n, box in enumerate(boxes):
        covered = [part for part, there in parts.items() if box.overlaps(there)]
        wrong += [f'legend {n} covers {", ".join(covered[:3])}'] if covered else []
        wrong += [f'legends {m} and {n} overlap' for m in range(n) if box.overlaps(boxes[m])]
        if min(box.x0, box.y0) < -1 or box.x1 > figure.bbox.x1 + 1 or box.y1 > figure.bbox.y1 + 1:
            wrong.append(f'legend {n} is cut off')
    for n, (ax, legend) in enumerate(shown()):
        said = [text.get_text() for text in legend.get_texts()]
        curves = [line for line in ax.lines if not str(line.get_label()).startswith('_')]
        if all_curves and len(said) != len(curves):
            wrong.append(f'legend {n} has {len(said)} entries for {len(curves)} curves')
        if entries_differ and len(set(said)) != len(said):
            wrong.append(f'entries can\'t be told apart: {[text for text in said if said.count(text) > 1][:2]}')
    labels = [part for name, part in parts.items() if name.startswith('y label')]
    wrong += ['the y labels run into each other'] if any(a.overlaps(b) for a, b in zip(labels, labels[1:])) else []
    if min(parts[f'panel {n}'].width for n in range(len(figure.axes))) < 100:
        wrong.append('the plot is tiny')
    return wrong


def share():
    return window.plot_figure.axes[0].bbox.width / window.plot_figure.bbox.width


def save(name):
    window.plot_figure.savefig(pictures / (name.replace('/', '-') + '.png'), facecolor=window.plot_figure.get_facecolor())


def curves():
    begin(['rocket', 'plate', 'sphere'])
    found = {}
    for page, title in VIEWS:
        for more in ((), ((1, 0),), ((0, 3),), ((1, 0), (0, 4), (1, 4))):
            show_view(page, title)
            for dataset, azimuth in more:
                held(dataset, azimuth)
            found[f'{title}, {1 + len(more)} looks {more}'] = [[ax.get_title(), ax.get_xlabel(), ax.get_ylabel(), *np.round([*ax.get_xlim(), *ax.get_ylim()], 6).tolist(), *(
                [str(line.get_label()), str(line.get_color()), line.get_linestyle(), line.get_linewidth(), hashlib.sha1(np.nan_to_num(np.round(line.get_xydata(), 6)).tobytes()).hexdigest()[:12]]
                for line in ax.lines)] for ax in window.plot_figure.axes]
    (pictures / 'curves.json').write_text(json.dumps(found, indent=1, ensure_ascii=False), encoding='utf-8')
    print(f'    {len(found)} plots, {sum(len(ax) - 7 for plot in found.values() for ax in plot)} curves')


def truth():
    """Compare the curve of each entry's color with what the file has for the dataset, channel and look that it names."""
    names = 'rocket', 'plate', 'sphere'
    begin(names)
    fields = {name: field(n) for n, name in enumerate(names)}

    def value(what, name, azimuth, channel):
        cut = {each: fields[name][azimuth, 0, :, c] for c, each in enumerate(CHANNELS)}
        if ' / ' in what:
            left, right = what.split(' / ')
            return 20 * np.log10(np.abs(cut[left] / cut[right])), 1e-3
        if ' − ' in what:
            left, right = what.split(' − ')
            return np.degrees(np.angle(cut[left] / cut[right])), 1e-2
        if what in CHANNELS:
            return 20 * np.log10(np.abs(cut[what])), 1e-3
        if what == 'level':
            return 20 * np.log10(np.abs(cut[channel])), 1e-3
        unwrapped = np.degrees(np.unwrap(np.angle(cut[channel])))
        if what == 'Wrapped':
            return np.degrees(np.angle(cut[channel])), 1e-2
        if what == 'residual':
            return unwrapped - np.polyval(np.polyfit(f - f.mean(), unwrapped, 1), f - f.mean()), 1e-2
        if what == 'Fit':
            return np.polyval(np.polyfit(f, unwrapped, 1), f), None
        return unwrapped, None               # It may begin at another turn.

    for page, title in VIEWS:
        for more in ((), ((1, 0),), ((1, 0), (2, 0)), ((0, 3),), ((1, 0), (0, 4), (1, 4))):
            show_view(page, title)
            for dataset, azimuth in more:
                held(dataset, azimuth)
            looks, wrong, checked = [(0, 0), *more], [], 0
            channel = window.inline_analysis.fixed['polarization'].currentText()
            for ax, legend in shown():
                for proxy, text in zip(legend.legend_handles, legend.get_texts()):
                    said = text.get_text().replace('\n', ' ')
                    curves = [line for line in ax.lines if (line.get_color(), line.get_linestyle()) == (proxy.get_color(), proxy.get_linestyle())]
                    # Since UPD-131 and 132, a panel with one curve for each look names only the look.
                    what = {('Magnitude + phase', 0): 'level', ('Frequency phase-slope fit', 1): 'residual'}.get(
                        (title, window.plot_figure.axes.index(ax)), said.split(' · ')[-1]) if len(shown()) == 2 else said.split(' · ')[-1]
                    named = [look for look in looks if len(looks) == 1 or (
                        (len({d for d, _ in looks}) == 1 or names[look[0]] in said) and (len({a for _, a in looks}) == 1 or f'azimuth={look[1]} deg' in said))]
                    if len(named) != 1:
                        wrong.append(f'{said!r} names {len(named)} looks')
                        continue
                    want, limit = value(what, names[named[0][0]], named[0][1], channel)
                    off = [line.get_ydata() - want for line in curves if len(line.get_ydata()) == len(want)]
                    if limit is None:
                        off = [each - 360. * np.round(np.nanmean(each) / 360.) for each in off]
                    elif ' − ' in what or what == 'Wrapped':
                        off = [(each + 180.) % 360. - 180. for each in off]
                    checked += 1
                    if not any(np.nanmax(np.abs(each)) < (limit or 1.) for each in off):
                        wrong.append(f'{said!r}: no curve of its color has these values ({len(curves)} of this color)')
            found = faults()
            say(not wrong and not found and checked, f'{title}, {1 + len(more)} looks: {checked} entries, plot {share():.0%} wide' + ''.join(f'; {each}' for each in (*wrong[:4], *found[:4])))
            if len(more) in (0, 3):
                save(f'truth {title} {1 + len(more)}')


def names():
    sets = {
        'short': ['rocket', 'plate', 'cone'],
        'long, alike at the start': [f'sounding rocket with four large fins, run {n}' for n in (1, 2, 3)],
        'long, alike at the start and the end': [f'sounding rocket with four large fins, run {n}, smoothed and calibrated' for n in (1, 2, 3)],
        'long, unlike': ['sounding rocket with four large fins and an inlet on top', 'plate of ten by ten inches, calibrated with the 12 in sphere', 'latch behind the door of the first bay, door open'],
        'one long word': ['rocketwithfourlargefinsandaninletontop' + end for end in 'ABC'],
        'underscore first': ['_rocket', '_plate', '_cone'],
        'made by GRIM': ['latch', 'latch [PC (0.3, -0.2, 0.1) in]', 'latch [PC (0.3, -0.2, 0.2) in]'],
        'dollar signs': ['gap of $0.1$ in, budget of 5$', 'gap of $0.2$ in, budget of 5$', 'gap of $0.3$ in, budget of 5$'],
        'one name begins the other': ['rocket with four large fins', 'rocket with four large fins, door open', 'rocket with four large fins, door open, latches off'],
        'bars in the name': ['rocket _ HH _ a', 'rocket _ HH _ b', 'rocket _ VV _ a'],
    }
    for title, each in sets.items():
        begin(each)
        for page, view in VIEWS:
            for count in 1, 2, 3:
                show_view(page, view) if count == 1 else held(count - 1)
                wrong = faults()
                said = [[text.get_text().replace('\n', '/') for text in legend.get_texts()] for _ax, legend in shown()]
                head = [legend.get_title().get_text().replace('\n', '/') for _ax, legend in shown()]
                say(not wrong, f'{title}, {view}, {count}: plot {share():.0%} wide' + ''.join(f'; {fault}' for fault in wrong[:4]) + (f' | {[h for h in head if h]} {said[-1][:3]}' if count > 1 else ''))
                if count == 3 or wrong:
                    save(f'names {title} {view} {count}')


def sizes():
    begin(['rocket', 'plate', 'cone'])
    for size in (1100, 700), (1280, 720), (1500, 900), (1900, 1000), (2560, 1400), (1280, 720), (1500, 900):
        window.resize(*size)
        settle(window, .3)
        for page, view in VIEWS:
            for count in 1, 2:
                show_view(page, view) if count == 1 else held(1)
                wrong = faults()
                say(not wrong, f'{size[0]} x {size[1]}, {view}, {count}: canvas {window.plot_figure.bbox.width:.0f} x {window.plot_figure.bbox.height:.0f}, plot {share():.0%} wide' + ''.join(f'; {fault}' for fault in wrong[:4]))
                if wrong:
                    save(f'sizes {size[0]}x{size[1]} {view} {count}')
    # The same picture, whether the window had its size from the start or got it later.
    for page, view in VIEWS:
        window.resize(1500, 900)
        settle(window, .3)
        show_view(page, view)
        held(1)
        window.plot_canvas.draw()
        before = np.asarray(window.plot_canvas.buffer_rgba()).copy()
        for size in (1200, 760), (1900, 1000), (1500, 900):
            window.resize(*size)
            settle(window, .3)
            window.plot_canvas.draw()
        after = np.asarray(window.plot_canvas.buffer_rgba())
        say(not differ(before, after), f'{view}: after two other sizes {differ(before, after)} dots differ')


def exports():
    from GRIM_Backend.reports.figure_capture import PlotFigureSource
    begin(['rocket', 'plate', 'cone'])

    def seen():
        settle(window, .2)
        window.plot_canvas.draw()
        return np.asarray(window.plot_canvas.buffer_rgba())[..., :3].astype(int)
    for page, view in VIEWS:
        for count in 1, 2:
            show_view(page, view) if count == 1 else held(1)
            before, name = seen(), f'{view} {count}'.replace('/', '-')
            for ending in 'png', 'pdf', 'svg':
                QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (str(pictures / f'export {name}.{ending}'), 'PNG Files (*.png)'))
                try:
                    window._export_plot()
                except Exception as error:
                    say(False, f'{view}: export as {ending}: {error!r}'[:300])
                after = seen()
                if differ(before, after):
                    say(False, f'{view}, {count}: after an export as {ending} {differ(before, after)} dots of the window differ')
            _label, spec = PlotFigureSource(window).capture('plotting')
            (pictures / f'slide {name}.png').write_bytes(spec.image_png)
            after = seen()
            say(not differ(before, after), f'{view}, {count}: after three exports and a slide {differ(before, after)} dots of the window differ')


def move(legend, across, up):
    canvas, box = window.plot_canvas, legend.get_window_extent()
    x, y = (box.x0 + box.x1) / 2, box.y1 - 4
    for what, part in (('button_press_event', 0.), ('motion_notify_event', .5), ('motion_notify_event', 1.), ('button_release_event', 1.)):
        canvas.callbacks.process(what, MouseEvent(what, canvas, x + part * across, y + part * up, button=1))
        app.processEvents()
    settle(window, .2)
    canvas.draw()
    return box


def use():
    begin(['rocket', 'plate', 'cone'])
    for page, view in VIEWS:
        show_view(page, view)
        held(1)
        # dragged
        legend = shown()[-1][1]
        was = move(legend, -160., 40.)
        now = shown()[-1][1].get_window_extent()
        off = max(abs(now.x0 - was.x0 + 160.), abs(now.y0 - was.y0 - 40.))
        say(off < 2, f'{view}: the lower legend dragged, off by {off:.1f}')
        limits = window.plot_figure.axes[0].get_xlim()
        window.plot_figure.axes[0].set_xlim(9., 10.)
        window.plot_canvas.draw()
        now = shown()[-1][1].get_window_extent()
        off = max(abs(now.x0 - was.x0 + 160.), abs(now.y0 - was.y0 - 40.))
        say(off < 30, f'{view}: after a zoom it is {off:.1f} dots from there')        # it goes with its panel, whose numbers change; 0 to 22 in every version
        window.plot_figure.axes[0].set_xlim(limits)
        # the button puts it back beside the panel
        window.chk_plot_legend.setChecked(False), settle(window, .1)
        say(not shown() and share() > .75, f'{view}: button off: no legend, plot {share():.0%} wide')
        window.chk_plot_legend.setChecked(True), settle(window, .1)
        wrong = faults()
        say(not wrong, f'{view}: and on again' + ''.join(f'; {fault}' for fault in wrong[:4]))
        # another theme: readable, also the entry of a curve that was chosen with a click
        legend = shown()[-1][1]
        box = legend.get_texts()[0].get_window_extent()
        for what in 'button_press_event', 'button_release_event':
            window.plot_canvas.callbacks.process(what, MouseEvent(what, window.plot_canvas, (box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2, button=1))
        settle(window, .1)
        chosen = [text.get_text().replace('\n', ' ') for _ax, legend in shown() for text in legend.get_texts() if text.get_bbox_patch()]
        say(len(chosen) == 1, f'{view}: a click marks one entry: {chosen}')
        for theme in 'Windows Classic', 'Colorful', 'Neutral Dark', 'Dark':
            window._apply_application_palette(theme, persist=False)
            settle(window, .15)
            wrong = faults()
            for _ax, legend in shown():
                for text in legend.get_texts():
                    from matplotlib.colors import to_rgb
                    under = text.get_bbox_patch() or legend.get_frame()        # the entry of a chosen curve has a yellow box of its own
                    face = np.array(under.get_facecolor()[:3])
                    if np.abs(face - to_rgb(text.get_color())).max() < .4:
                        wrong.append(f'{theme}: {text.get_text()!r} can\'t be read')
            if wrong:
                say(False, f'{view}, {theme}: ' + '; '.join(wrong[:4]))
        # a color of the user's for one dataset: its entries follow
        ax, legend = shown()[0]
        key = ax.lines[-1]._grim_dataset_key
        window._set_dataset_plot_style([key], color='#ff00ff')
        settle(window, .1)
        curves = [line for line in ax.lines if not str(line.get_label()).startswith('_')]
        right = all(proxy.get_color() == line.get_color() for proxy, line in zip(shown()[0][1].legend_handles, curves)) and any(line.get_color() == '#ff00ff' for line in curves)
        say(right and not faults(), f'{view}: a color picked for one dataset: its entries have it too {faults()[:3] or ""}')
        window._set_dataset_plot_style([key])
        # a click on an entry chooses its curve
        ax, legend = shown()[0]
        box = legend.get_texts()[-1].get_window_extent()
        event = MouseEvent('button_press_event', window.plot_canvas, (box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2, button=1)
        found = window._dataset_line_at_event(event)
        say(found is [line for line in ax.lines if not str(line.get_label()).startswith('_')][-1], f'{view}: a click on the last entry finds its curve')
        # the first dataset removed from the plot
        gone = ax.lines[0]._grim_dataset_key
        window._remove_plot_dataset(gone)
        settle(window, .1)
        wrong = faults()
        said = [text.get_text().replace('\n', '/') for _ax, legend in shown() for text in legend.get_texts()]
        say(not wrong and shown() and not any(line._grim_dataset_key == gone for each in window.plot_figure.axes for line in each.lines if hasattr(line, '_grim_dataset_key')),
            f'{view}: without the first dataset: {said[:3]}' + ''.join(f'; {fault}' for fault in wrong[:4]))
        # Hold off: a single dataset again
        hold(False)
        choose(2, 0)
        renew()
        wrong = faults()
        said = [text.get_text().replace('\n', '/') for _ax, legend in shown() for text in legend.get_texts()]
        say(not wrong and not any('cone' in text for text in said), f'{view}: Hold off, one dataset: {said[:3]}' + ''.join(f'; {fault}' for fault in wrong[:4]))


def seconds():
    begin(['rocket', 'plate', 'cone'])
    for page, view in VIEWS:
        for count in 1, 2, 3:
            show_view(page, view) if count == 1 else held(count - 1)
            draws, first = [], None
            for n in range(12):
                began = time.perf_counter()
                window.plot_canvas.draw()
                draws.append(time.perf_counter() - began)
                now = np.asarray(window.plot_canvas.buffer_rgba()).copy()
                first = now if first is None else first
            most = int(np.abs(first.astype(int) - now).max()) if first.shape == now.shape else 999
            drawn = []
            watch = window.plot_canvas.mpl_connect('draw_event', lambda _event: drawn.append(1))
            settle(window, 1.)
            window.plot_canvas.mpl_disconnect(watch)
            say(not differ(first, now) and not drawn, f'{view}, {count}: a drawing takes {1000 * statistics.median(draws):.0f} ms, twelve in a row differ by {most} of 255 levels at most, {len(drawn)} drawings in a second at rest')


for part in wanted:
    print(f'== {part}', flush=True)
    try:
        globals()[part]()
    except Exception:
        say(False, f'{part} ended: {traceback.format_exc()[-1200:]}')
print(bad, 'WRONG')
leave(0)
