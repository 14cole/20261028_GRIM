"""UPD-126: the legend of the I/Q views in less usual cases: long names, many runs, held cuts, linked plots, small and large windows, exports, dragging.

    WORK=EMPTY_FOLDER PYTHONPATH=CHECKOUT:CHECKOUT/tools/GHOST python legend_cases.py PICTURES [PART ...]

The runs come from files that are dropped on the window, so a run is called what its file is called.
"""
import statistics
import sys
import time
import traceback
from pathlib import Path

HERE, pictures = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028'), str(HERE.parents[1] / 'checks')]
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from window import app, button, choose_rows, open_window, pick, settle, work
from probe_kit import leave
from matplotlib.backend_bases import MouseEvent
from PySide6.QtWidgets import QFileDialog, QPushButton

pictures.mkdir(parents=True, exist_ok=True)
UNITS = {'azimuth': 'deg', 'elevation': 'deg', 'frequency': 'ghz', 'rcs_linear_quantity': 'sigma_3d', 'rcs_log_unit': 'dBsm', 'phase': 'rad'}
f = np.linspace(8., 12., 101)
k = 2 * np.pi * f / .299792458
target = 1. * np.exp(2j * k * .02) + .5 * np.exp(-2j * k * .11) + .25 * np.exp(2j * k * .21)
VIEWS = 'I/Q overlay A / B', 'I/Q difference A − B', 'I/Q phase / delay compensation', 'I/Q repeated runs'
window, windows = None, 0


def files(names, azimuths=(0.,), frequencies=f, polarizations=('HH',)):
    """Files of these names, in a folder of their own."""
    chance = np.random.default_rng(3)
    folder = work / f'files_{len(list(work.glob("files_*")))}'
    folder.mkdir()
    k = 2 * np.pi * frequencies / .299792458
    for name in names:
        field = np.empty((len(azimuths), 1, len(frequencies), len(polarizations)), complex)
        for i, azimuth in enumerate(azimuths):
            for n in range(len(polarizations)):
                field[i, 0, :, n] = (1. + .02 * chance.normal()) * np.exp(1j * chance.normal(0, .03)) * (
                    np.exp(2j * k * .02) + .5 * np.exp(-2j * k * (.11 + .0004 * azimuth)) + .25 * np.exp(2j * k * .21)) + .01 * (chance.normal(size=len(k)) + 1j * chance.normal(size=len(k)))
        RcsGrid(list(azimuths), [0.], frequencies, list(polarizations), rcs=field, units=UNITS).save(str(folder / f'{name}.grim'))
    return [str(folder / f'{name}.grim') for name in names]


def fresh(paths, size=(1500, 900), view=VIEWS[0]):
    """A new window with these files, all of them chosen, and Phase Analysis with this view."""
    global window, windows
    if window is not None:
        window.close()
    windows += 1
    window = open_window(*size)
    window._confirm_python_script_close = lambda *_: True       # it would ask about the recorded actions
    window.main_tabs.setCurrentIndex(0)
    window._handle_files_dropped(paths)
    end = time.monotonic() + 60
    while time.monotonic() < end and (window.table.rowCount() < len(paths) or window._background_job_active()):
        app.processEvents()
        time.sleep(.005)
    choose_rows(window, *range(len(paths)))
    pick(window.list_pol, [0]), pick(window.list_elev, [0]), pick(window.list_az, [0]), window.list_freq.selectAll()
    settle(window, .2)
    button(window, 'phase_analysis').click()
    settle(window, .3)
    show(view)


def update():
    next(b for b in window.inline_analysis.findChildren(QPushButton) if b.text() == 'Update').click()
    settle(window, .3)


def show(view):
    views = window.inline_analysis.phase_view
    assert views.findText(view) >= 0, [views.itemText(n) for n in range(views.count())]
    views.setCurrentIndex(views.findText(view))
    settle(window, .1)
    update()
    window.plot_canvas.draw()


def entries(ax=None):
    legend = (ax or window.plot_figure.axes[0]).get_legend()
    return [] if legend is None or not legend.get_visible() else [text.get_text() for text in legend.get_texts()]


def look(name, picture=False, short=False, runs=None):
    """Does the legend cover anything, is all of it to be seen, and do its entries differ from each other?"""
    window.plot_canvas.draw()
    figure, renderer = window.plot_figure, window.plot_canvas.get_renderer()
    ax, wrong = figure.axes[0], []
    box, canvas = ax.get_window_extent(renderer), figure.bbox
    legend = ax.get_legend()
    if legend is None or not legend.get_visible():
        wrong.append('there is no legend')
    else:
        cover = legend.get_window_extent(renderer)
        parts = {'plot': box, 'title': ax.title.get_window_extent(renderer), 'x label': ax.xaxis.label.get_window_extent(renderer), 'y label': ax.yaxis.label.get_window_extent(renderer)}
        parts.update({f'panel {n}': other.get_tightbbox(renderer) for n, other in enumerate(figure.axes) if other is not ax})
        wrong += [f'covers the {part}' for part, there in parts.items() if cover.overlaps(there)]
        if min(cover.x0, cover.y0) < -1 or cover.x1 > canvas.x1 + 1 or cover.y1 > canvas.y1 + 1:
            wrong.append(f'reaches out of the canvas ({cover.x0:.0f} to {cover.x1:.0f} of {canvas.width:.0f}, {cover.y0:.0f} to {cover.y1:.0f} of {canvas.height:.0f})')
        said = entries(ax)
        if runs is not None and len(said) != runs:
            wrong.append(f'{len(said)} entries, not {runs}')
        twice = sorted({text for text in said if said.count(text) > 1})
        if twice:
            wrong.append(f'{len([text for text in said if text in twice])} entries can\'t be told apart: {twice[0]!r}')
    if min(box.width, box.height) < 60:
        wrong.append('the plot is tiny')
    print('WRONG' if wrong else 'right', f'{name}: plot {box.width:.0f} x {box.height:.0f} of {canvas.width:.0f} x {canvas.height:.0f}', '; '.join(wrong),
          '' if short or legend is None else f'| {legend.get_title().get_text()!r}: {entries(ax)}'[:420], flush=True)
    if picture:
        window.grab().save(str(pictures / f'{name.replace("/", "").replace(" ", "_").replace(",", "")}.png'))


def names():
    """Runs as people call them. The entries must tell them apart."""
    sets = {
        'one body, long names': [f'sounding rocket with four large fins, run {n}, smoothed and calibrated' for n in range(1, 6)],
        'two bodies, long names': [f'{body}, run {n}, smoothed and calibrated with the 12 in sphere' for body in ('sounding rocket with four fins', 'plate of 10 by 10 in') for n in (1, 2, 3)],
        'the difference in the middle': [f'2026-12-27 rocket {n} of the first batch, range 3, calibrated, final version' for n in ('A17', 'A18', 'B17', 'B18', 'C17')],
        'two dates and two states': [f'rocket_{date}_range3_elevation0_{state}_HHVV_calibrated' for date in ('20261201', '20261202') for state in ('open_door', 'shut_door', 'no_door')],
        'short names': ['rocket', 'plate', 'sphere', 'cone', 'door'],
        'only a number': [f'run{n}' for n in range(1, 8)],
        'made by GRIM': ['latch', 'latch [PC (0.3, -0.2, 0.1) in]', 'latch [PC (0.3, -0.2, 0.2) in]', 'latch [PC (0.3, -0.2, 0.3) in]', 'latch [PC (0.3, -0.2, 0.4) in]'],
        'one long word': ['rocketwithfourlargefinsandaninletontop' + end for end in ('A', 'B', 'C', 'D', 'E')],
        'eight runs, one letter': [f'sounding rocket with four fins, door {letter}, smoothed and calibrated with the 12 in sphere' for letter in 'ABCDEFGH'],
        'one letter, two bodies': [f'{body} with latch {letter}, smoothed and calibrated with the 12 in sphere' for body in ('sounding rocket', 'plate') for letter in 'ABC'],
        'different at the start': [f'{door} of the sounding rocket with four fins, smoothed and calibrated' for door in ('open door', 'shut door', 'no door', 'open latch', 'shut latch')],
        'different at the start and the end': [f'{door} of the sounding rocket with four fins, calibrated {day}' for door in ('open door', 'shut door') for day in ('Monday', 'Tuesday', 'Friday')],
        'one digit in a long number': [f'rocket_1234567890123456789{n}234567890123456789_VV' for n in range(5)],
        'dollar signs': [f'gap of $0.{n}$ in, budget of 5$, run {n}' for n in range(1, 6)],
        'an underscore first': [f'_rocket_{n}' for n in range(1, 6)],
        'one name begins the other': ['rocket with four large fins and an inlet', 'rocket with four large fins and an inlet, door open', 'rocket with four large fins and an inlet, door open, latches off'],
    }
    for title, each in sets.items():
        fresh(files(each), view=VIEWS[3])
        look(f'{title}, repeated runs', picture=True, runs=len(each) + 1)       # and the mean
        show(VIEWS[0])
        look(f'{title}, overlay', runs=2)


def held():
    """Hold: up to 16 cuts of one file, and cuts of two files with two polarizations."""
    fresh(files(['rocket', 'plate'], azimuths=np.arange(0., 20.), polarizations=('HH', 'VV')), view='I/Q trajectory')
    choose_rows(window, 0)
    update()
    button(window, 'hold').setChecked(True) if 'hold' in window._plot_controls_by_tab['plotting'] else window.btn_hold.setChecked(True)
    for n in range(1, 16):
        pick(window.list_az, [n])
        settle(window, .05)
        update()
        if n in (1, 5, 15):
            look(f'held, {n + 1} cuts', picture=n == 15)
    choose_rows(window, 1)
    pick(window.list_pol, [1]), pick(window.list_az, [3]), window.list_freq.selectAll()
    update()
    look('held, a cut of another file and polarization added', picture=True)


def sizes():
    paths = files([f'repeat_{n}' for n in range(1, 6)])
    for size in (1100, 700), (1280, 720), (1500, 900), (1900, 1000), (2560, 1400):
        fresh(paths, size)
        for view in VIEWS:
            show(view)
            look(f'{size[0]} x {size[1]}, {view}', short=True)
    window.resize(1100, 700)
    settle(window, .4)
    look('the last one made small', short=True)
    window.resize(1900, 1000)
    settle(window, .4)
    look('and large again', short=True)


def linked():
    paths = files(['rocket with fins', 'rocket without fins'])
    for size in (1500, 900), (1900, 1000):
        fresh(paths, size)
        window.inline_analysis.iq_controls.linked_checkbox.setChecked(True)
        for view in VIEWS[:3]:
            show(view)
            look(f'linked, {size[0]} x {size[1]}, {view}', picture=size[0] == 1500, short=True)


def exports():
    """Files, and the picture for a slide: the legend beside the plot there too, and the window as it was."""
    paths = files([f'repeat_{n}' for n in range(1, 6)])
    fresh(paths, view=VIEWS[3])
    from GRIM_Backend.reports.figure_capture import PlotFigureSource
    for view in VIEWS[3], VIEWS[0]:
        show(view)
        name = view.replace('/', '').replace(' ', '_')

        def seen():
            settle(window, .2)
            window.plot_canvas.draw()
            return np.asarray(window.plot_canvas.buffer_rgba())[..., :3].astype(int)
        before = seen()
        for ending in 'png', 'pdf':
            QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (str(pictures / f'export_{name}.{ending}'), 'PNG Files (*.png)'))
            window._export_plot()
            after = seen()
            print('right' if after.shape == before.shape and np.abs(after - before).max() <= 2 else 'WRONG', f'{view}: the window after an export as {ending}: {(np.abs(after - before).max(axis=-1) > 2).sum()} dots differ', flush=True)
        _label, spec = PlotFigureSource(window).capture('plotting')
        (pictures / f'slide_{name}.png').write_bytes(spec.image_png)
        after = seen()
        print('right' if after.shape == before.shape and np.abs(after - before).max() <= 2 else 'WRONG', f'{view}: the window after a picture for a slide: {(np.abs(after - before).max(axis=-1) > 2).sum()} dots differ', flush=True)
        look(f'{view} after the exports', short=True)


def drag(across, up):
    canvas, box = window.plot_canvas, window.plot_figure.axes[0].get_legend().get_window_extent()
    x, y = (box.x0 + box.x1) / 2, box.y1 - 4
    for what, share in (('button_press_event', 0.), ('motion_notify_event', .5), ('motion_notify_event', 1.), ('button_release_event', 1.)):
        canvas.callbacks.process(what, MouseEvent(what, canvas, x + share * across, y + share * up, button=1))
        app.processEvents()
    settle(window, .2)
    canvas.draw()
    return box


def dragged():
    """A dragged legend: where is it after a zoom, a step of the slider, another theme, an export?"""
    fresh(files([f'repeat_{n}' for n in range(1, 6)]), view=VIEWS[3])
    ax = window.plot_figure.axes[0]
    before = drag(-150., -60.)

    def off():
        window.plot_canvas.draw()
        box = window.plot_figure.axes[0].get_legend().get_window_extent()
        return box.x0 - before.x0 + 150., box.y0 - before.y0 + 60.
    print('right' if max(map(abs, off())) < 2 else 'WRONG', 'dragged by (-150, -60): off by', np.round(off(), 1).tolist())
    window._apply_application_palette('Windows Classic', persist=False)
    settle(window, .2)
    print('    after another theme: off by', np.round(off(), 1).tolist())
    window._apply_application_palette('Dark', persist=False)
    window.inline_analysis.iq_controls.coordinate_slider.setValue(30)
    settle(window, .2)
    print('    after a step of the slider: off by', np.round(off(), 1).tolist())
    window.chk_plot_legend.setChecked(False)
    settle(window, .1)
    window.chk_plot_legend.setChecked(True)
    settle(window, .1)
    look('after the Legend button off and on')


def button_off():
    """With the Legend button off nothing brings the legend back."""
    fresh(files([f'repeat_{n}' for n in range(1, 6)]), view=VIEWS[3])
    window.chk_plot_legend.setChecked(False)
    settle(window, .1)
    for what, act in (('a step of the slider', lambda: window.inline_analysis.iq_controls.coordinate_slider.setValue(20)), ('Update', update), ('another view', lambda: show(VIEWS[0])),
                      ('another theme', lambda: window._apply_application_palette('Colorful', persist=False)), ('another size of the window', lambda: window.resize(1300, 800)),
                      ('the grid button', lambda: window.btn_plot_grid.toggle() if hasattr(window, 'btn_plot_grid') else button(window, 'grid').toggle())):
        try:
            act()
        except Exception as error:
            print('    not tried:', what, repr(error)[:150])
            continue
        settle(window, .2)
        window.plot_canvas.draw()
        print('right' if not entries() else 'WRONG', f'the legend stays off after {what}')


def limits():
    """Every run in sight while the slider moves with Auto Scale on; the view kept with it off; zoom and Fit."""
    fresh(files([f'repeat_{n}' for n in range(1, 6)]), view=VIEWS[3])
    window.btn_auto_scale.setChecked(True)
    settle(window, .2)
    slider = window.inline_analysis.iq_controls.coordinate_slider

    def lost():
        window.plot_canvas.draw()
        ax = window.plot_figure.axes[0]
        box, count = ax.get_window_extent(), 0
        for line in ax.get_lines():
            if line.get_marker() == 'o' and len(line.get_xdata()):
                x, y = ax.transData.transform([(line.get_xdata()[0], line.get_ydata()[0])])[0]
                r = line.get_markersize() / 2 * window.plot_figure.dpi / 72
                count += not (box.x0 + r <= x <= box.x1 - r and box.y0 + r <= y <= box.y1 - r)
        return count
    worst = 0
    for n in range(0, 101, 5):
        slider.setValue(n)
        app.processEvents()
        worst = max(worst, lost())
    print('right' if not worst else 'WRONG', f'Auto Scale on, 21 places of the slider: at most {worst} of 5 runs not whole in the plot')
    window.btn_auto_scale.setChecked(False)
    ax = window.plot_figure.axes[0]
    kept = ax.get_xlim(), ax.get_ylim()
    slider.setValue(3)
    settle(window, .2)
    print('right' if (ax.get_xlim(), ax.get_ylim()) == kept else 'WRONG', 'Auto Scale off: the view stays', [np.round(v, 4).tolist() for v in kept])
    ax.set_xlim(0., .1)
    window._fit_both()
    settle(window, .2)
    print('right' if not lost() else 'WRONG', f'Fit after a zoom: {lost()} of 5 runs not whole; view', np.round([*ax.get_xlim(), *ax.get_ylim()], 4).tolist())


def seconds():
    """How long one step of the slider and one drawing take."""
    fresh(files([f'repeat_{n}' for n in range(1, 6)], frequencies=np.linspace(8., 12., 2001)), view=VIEWS[3])
    slider = window.inline_analysis.iq_controls.coordinate_slider
    for view in VIEWS[3], VIEWS[0]:
        show(view)
        steps, draws = [], []
        for n in range(25):
            began = time.perf_counter()
            slider.setValue(40 * n + 7)
            window.plot_canvas.draw()
            app.processEvents()
            steps.append(time.perf_counter() - began)
            began = time.perf_counter()
            window.plot_canvas.draw()
            draws.append(time.perf_counter() - began)
        print(f'    {view}: a step of the slider {1000 * statistics.median(steps):.0f} ms, a drawing alone {1000 * statistics.median(draws):.0f} ms')


for part in sys.argv[2:] or ('names', 'held', 'sizes', 'linked', 'exports', 'dragged', 'button_off', 'limits', 'seconds'):
    print(f'== {part}', flush=True)
    try:
        globals()[part]()
    except Exception:
        print('WRONG', part, 'ended:', traceback.format_exc()[-900:], flush=True)
leave(0)
