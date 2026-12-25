"""Several ISAR images or Waterfalls side by side, with names that the submission didn't use: do titles, labels and numbers stay apart, and is all else as before?

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-066/several_panels.py [apart,after,report,memory [FOLDER FOR PICTURES [PLOT,PLOT]]]

apart:  2 to 8 panels (isar_image, az_vs_range, waterfall) in five window sizes, plotted at one size and then resized, Waterfalls also with both cuts, with one color bar and with one for each. Looked at: titles,
        labels and numbers that meet each other, an image or the edge, the smallest letters, the lowest image, drawings for one update of the window, and whether anything
        moves when the plot is drawn again.
after:  one ISAR image and three other plots after five images, against the same plots in a new window, pixel by pixel. The color scale is set anew before each plot, because
        that of the first ISAR image stays for the next ones (color_scale.py).
report: the caption for a report, and its picture from two window sizes.
memory: does anything hold the images of a plot that has been replaced?
A minute and a half.
"""
import gc
import io
import sys
import time
import weakref
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.image import imread
from PySide6.QtWidgets import QMessageBox
from GRIM_Backend.reports.figure_capture import PlotFigureSource
from window import RcsGrid, UNITS, add, choose_rows, open_window, settle

if len(sys.argv) > 1 and Path(sys.argv[1]).is_dir():                # the Windows jobs name the checkout
    del sys.argv[1]
parts = sys.argv[1].split(',') if len(sys.argv) > 1 else ['apart', 'after', 'report', 'memory']
pictures = Path(sys.argv[2]) if len(sys.argv) > 2 else None
PLOTS = sys.argv[3].split(',') if len(sys.argv) > 3 else ['isar_image', 'az_vs_range', 'waterfall']
NAMES = ['box', 'Fuselage section aft of frame 23, coated, run 7', 'calibrated_range_data_2026-11-30T14-05_target_A17_rev3', 'WWWW WWWWWW WWWWW WWWWWWWW WWWWWW',
         'Flügel links, Öffnung – Messung № 3 (kalt)', 'price $5, second try', ' '.join(f'word{n}' for n in range(24)), 'iiii']
SIZES = [(1280, 673), (1163, 673), (1280, 600), (1550, 900), (1920, 1010)]
wrong, drawings, real = 0, [0], FigureCanvasQTAgg.draw


def counted(self):
    drawings[0] += 1
    return real(self)


FigureCanvasQTAgg.draw = counted
QMessageBox.warning = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Discard)        # closing a window with unsaved datasets asks


def say(right, text):
    global wrong
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


def filled():
    window = open_window(*SIZES[0])
    az, fr = np.arange(-20., 21., 2.), np.linspace(8, 12, 21)
    for seed, name in enumerate(NAMES):
        shape, rng = (len(az), 1, len(fr), 1), np.random.default_rng(seed)
        add(window, RcsGrid(az, [0.], fr, ['HH'], units=UNITS, rcs=rng.normal(size=shape) + 1j * rng.normal(size=shape)), name)
    return window


def plot(window, tab, name, rows):
    window._show_plot_workspace(tab)
    for limit in (window.spin_plot_zmin, window.spin_plot_zmax):
        limit.blockSignals(True); limit.setValue(0.); limit.blockSignals(False)
    window._isar_last_autofit_state = None
    window.plot_figure.set_dpi(100 * window.plot_canvas.device_pixel_ratio)
    choose_rows(window, *rows)
    for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
        listing.selectAll()
    if name in ('azimuth_rect', 'compare'):
        window.list_freq.select_rows([0], clear=True)
    getattr(window, f'_plot_{name}')()
    count = len(rows) if name in ('isar_image', 'az_vs_range', 'waterfall') else 1
    for _ in range(40):                                 # an ISAR image comes a moment later
        settle(window, .25)
        if window.last_plot_mode == name and (name == 'azimuth_rect' or len(window.plot_axes or [0]) == count):
            break
    settle(window, .6)
    if window.last_plot_mode != name:
        say(False, f'{name} was not plotted')


def look(window):
    """What is wrong with the picture in the window, its smallest letters in points, and its lowest image in pixels."""
    canvas, figure = window.plot_canvas, window.plot_figure
    renderer, faults, points = canvas.get_renderer(), {}, []
    place = lambda text: text.get_window_extent(renderer)
    def meet(what, one, other, text):
        deep = min(min(one.x1, other.x1) - max(one.x0, other.x0), min(one.y1, other.y1) - max(one.y0, other.y0))
        if deep > 1.5:
            faults[what] = max(faults.get(what, (0, ''))[0], deep), text
    panels = window.plot_axes or [window.plot_ax]
    titles = [(axes, axes.title, place(axes.title)) for axes in figure.axes if axes.get_title()]
    unders = [(axes, axes.xaxis.label, place(axes.xaxis.label)) for axes in figure.axes if axes.get_xlabel()]
    sides = [(axes, axes.yaxis.label, place(axes.yaxis.label)) for axes in figure.axes if axes.get_ylabel()]
    # Only what is drawn: an axis also has labels for numbers beyond its limits.
    numbers = [(axes, label, place(label)) for axes in figure.axes for axis in (axes.xaxis, axes.yaxis) if axis.get_visible()
               for tick in axis._update_ticks() for label in (tick.label1, tick.label2) if label.get_visible() and label.get_text()]
    for kind, some in (('title', titles), ('label below', unders), ('label at the side', sides)):
        for number, (axes, text, box) in enumerate(some):
            points.append(text.get_fontsize())
            out = -min(box.x0, box.y0, figure.bbox.x1 - box.x1, figure.bbox.y1 - box.y1)
            if out > 1.5:
                faults[f'{kind} out of the picture'] = max(faults.get(f'{kind} out of the picture', (0, ''))[0], out), text.get_text()[:20]
            for other_axes in figure.axes:
                if other_axes is not axes or kind == 'title':
                    meet(f'{kind} over an image', box, other_axes.bbox, text.get_text()[:20])
            for other, third in [(t, b) for _a, t, b in titles + unders + sides if t is not text] + [(t, b) for _a, t, b in numbers]:
                meet(f'{kind} over another text', box, third, f'{text.get_text()[:20]!r} and {other.get_text()[:20]!r}')
    return faults, min(points), min(axes.bbox.height for axes in panels) / canvas.device_pixel_ratio


if 'apart' in parts:
    window, started, looks, worst = filled(), time.time(), 0, {}
    cases = [('isar', name, n, None) for name in ('isar_image', 'az_vs_range') for n in (2, 3, 4, 5, 8)] + [
        ('plotting', 'waterfall', n, cuts) for n in (2, 3, 5, 8) for cuts in (False, True)]
    cases = [case for case in cases if case[1] in PLOTS]
    for tab, name, count, cuts in cases:
        for shared in ((True, False) if count in (3, 5) else (True,)):
            window.resize(*SIZES[0])
            if cuts is not None:
                if window.image_analysis_controls is None:              # they are made with the first plot
                    plot(window, tab, name, (0,))
                controls = window.image_analysis_controls
                controls.check_horizontal.setChecked(cuts); controls.check_vertical.setChecked(cuts)
            window.chk_colorbar_shared.setChecked(shared)
            plot(window, tab, name, range(count) if count > 2 else (1, 2))
            line = []
            for number, size in enumerate(SIZES):
                window.resize(*size); settle(window, .12)
                window.plot_canvas.draw()
                faults, points, height = look(window)
                state = lambda: np.concatenate([axes.bbox.extents for axes in window.plot_figure.axes] + [[axes.title.get_fontsize() for axes in window.plot_figure.axes]])
                drawings[0], before, began = 0, state(), time.perf_counter()
                for _ in range(3):
                    window.plot_canvas.draw()
                took, moved = (time.perf_counter() - began) / 3, np.abs(state() - before).max()
                if moved > 1:
                    faults['moves when it is drawn again'] = moved, ''
                looks += 1
                line.append(f'{size[0]}x{size[1]} {points:.1f} pt, image {height:.0f} high, {drawings[0] / 3:.0f} drawing{"s" * (drawings[0] > 3)} {1e3 * took:.0f} ms')
                for what, (deep, text) in faults.items():
                    worst.setdefault(what, []).append((deep, f'{name} {count}{", cuts" if cuts else ""}{"" if shared else ", own scales"} at {size[0]}x{size[1]}: {text}'))
                if pictures and (size in (SIZES[0], SIZES[3]) or faults):
                    pictures.mkdir(exist_ok=True)
                    window.grab().save(str(pictures / f'{name}_{count}{"_cuts" if cuts else ""}{"" if shared else "_own"}_{size[0]}.png'))
            print(f'      {name} of {count}{", both cuts" if cuts else ""}{"" if shared else ", own scales"}: ' + '; '.join(line), flush=True)
    for what, places in worst.items():
        deepest = max(places)
        say(False, f'{what}, {len(places)} times of {looks}, deepest {deepest[0]:.0f} pixels: {deepest[1]}')
    if not worst:
        say(True, f'{looks} looks: titles, labels and numbers stay apart, and nothing moves when it is drawn again ({time.time() - started:.0f} s)')
    window.close()

if 'after' in parts:
    shots = {}
    for order in ('new', 'after five images'):
        for tab, name, rows in (('isar', 'isar_image', (1,)), ('plotting', 'waterfall', (1,)), ('plotting', 'azimuth_rect', (0, 1)), ('isar', 'isar_composite', (1,))):
            window = filled()
            if order != 'new':
                plot(window, tab, 'isar_image' if tab == 'isar' else 'waterfall', range(5))
            plot(window, tab, name, rows)
            for _ in range(3):
                window.plot_canvas.draw()
            shots[order, tab, name] = np.asarray(window.plot_canvas.buffer_rgba()).copy()
            window.close()
    for tab, name in dict.fromkeys(key[1:] for key in shots):
        one, two = shots['new', tab, name], shots['after five images', tab, name]
        off = 100. if one.shape != two.shape else 100 * np.mean(np.abs(one.astype(int) - two).max(axis=2) > 8)
        if pictures and off >= .02:
            from matplotlib.image import imsave
            pictures.mkdir(exist_ok=True)
            for order in ('new', 'after five images'):
                imsave(pictures / f'{name}_{order.replace(" ", "_")}.png', shots[order, tab, name])
        say(off < .02, f'{name} after five panels: {off:.2f} % of the pixels differ from the same plot in a new window')

if 'report' in parts:
    window = filled()
    for tab, name in (('isar', 'isar_image'), ('isar', 'az_vs_range'), ('plotting', 'waterfall')):
        if name not in PLOTS:
            continue
        plot(window, tab, name, (6, 1, 2))
        shots = []
        for size in ((1550, 900), (1163, 673)):
            window.resize(*size); settle(window, .2); window.plot_canvas.draw()
            caption, spec = PlotFigureSource(window).capture(tab)
            shots.append(imread(io.BytesIO(spec.image_png)))
        off = 100. if shots[0].shape != shots[1].shape else 100 * np.mean(np.abs(shots[0] - shots[1])[..., :3].max(axis=2) > .03)
        say(off < .05, f'report picture of three {name}: {off:.2f} % of the pixels differ between two windows; caption {spec.title!r}')
        if pictures:
            from matplotlib.image import imsave
            pictures.mkdir(exist_ok=True); imsave(pictures / f'report_{name}.png', shots[0])
    window.close()

if 'memory' in parts:
    window = filled()
    for tab, name, other in (('isar', 'isar_image', 'isar_image'), ('isar', 'az_vs_range', 'az_vs_range'), ('plotting', 'waterfall', 'azimuth_rect')):
        plot(window, tab, name, range(5))
        # One of them, the last, is still known through its color bar with UPD-066: a few megabytes, until the next plot with several panels.
        held = [weakref.ref(artist) for axes in window.plot_axes for artist in [*axes.images, *axes.collections]]
        plot(window, tab, other, (0,))
        gc.collect()
        left = sum(ref() is not None and getattr(ref(), 'get_array', lambda: None)() is not None for ref in held)
        say(left <= 1, f'after five {name} and then one {other}: {left} of {len(held)} images are still held')
    window.close()
print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
