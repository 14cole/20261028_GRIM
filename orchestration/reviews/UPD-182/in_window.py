"""Mask Cut on Composite in the real window, on exact point targets (UPD-182).

    python in_window.py CHECKOUT OUT [part ...]

Parts: axes (plain and declared body axes, flips, units, both shapes, Include and Exclude, coherent sum with the source), panels (two
panels, each cut on its own), slider (a cut from a frame of a sweep), circle (a full circle of ordinary size: time, memory, cancel),
other (without phase, cut twice, theme, changing the plot during a cut), beyond (masks inside and beyond the area that all looks support:
does the message line say so, for a drawn and for a loaded mask? MANY=8 cases, SEED=1). PICTURES=folder keeps pictures, START=theme.
"""
import os
import sys
import time
from pathlib import Path

probe = Path(__file__).resolve().parents[2] / 'checks/probes/probe_isar.py'
text = probe.read_text(encoding='utf-8')
wanted_182 = sys.argv[3:] or ['axes', 'panels', 'slider', 'circle', 'other']
sys.argv[3:] = []
head = text.split("\nwith p.step('reconstructions'):")[0].replace("p = Probe('isar')", "p = Probe('isar', limit=500)")
tools = text.split('# --- the main window')[1].split('\n', 1)[1].split("\nwith p.step('window: ISAR'):")[0]
masks = 'def outline(' + text.split('\ndef outline(')[1].split("\nwith p.step('window: Mask Cut'):")[0]
for source in (head, tools, masks):
    exec(compile(source, str(probe), 'exec'))
import psutil
from PySide6.QtCore import Qt
from matplotlib.backend_bases import MouseEvent
from matplotlib.path import Path as Outline
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.isar.source_frame import VEHICLE_FRAME
from probe_kit import leave

pictures = Path(os.environ['PICTURES']) if os.environ.get('PICTURES') else None
right = wrong = 0
started = time.time()
LIGHT = 299_792_458.
SCALE = {'m': 1., 'in': 1 / .0254, 'ft': 1 / .3048}


def say(good, text):
    global right, wrong
    right, wrong = right + bool(good), wrong + (not good)
    print(f'{"ok   " if good else "WRONG"} {text}', flush=True)


def picture(name):
    if pictures:
        pictures.mkdir(parents=True, exist_ok=True)
        window.grab().save(str(pictures / f'{name}.png'))


def samples(azimuths, ghz, targets, declared=False, el=0.):
    """The exact field of point targets (x, y, value) in the axes of the data."""
    a, k = np.radians(azimuths)[:, None], 4 * np.pi * np.asarray(ghz) * 1e9 / LIGHT * np.cos(np.radians(el))
    return sum(v * np.exp(1j * k * (x * np.cos(a) + y * np.sin(a)) if declared else -1j * k * (x * np.sin(a) + y * np.cos(a))) for x, y, v in targets)


def dataset(azimuths, ghz, field_, declared=False):
    return RcsGrid(azimuths, [0.], ghz, ['VV'], rcs=field_[:, None, :, None], units=dict(azimuth='deg', elevation='deg', frequency='GHz'),
                   extra=dict(imaging_coordinate_convention=VEHICLE_FRAME) if declared else {})


def error_of(result, azimuths, ghz, targets, declared, whole_turn=False):
    """How far a cut is from the exact field of the targets that it should hold, in dB below them, in the middle of sweep and band."""
    alone = samples(result.azimuths, ghz, targets, declared)
    side = 0 if whole_turn else len(result.azimuths) // 5
    middle = np.s_[side:len(result.azimuths) - side, len(ghz) // 5:-(len(ghz) // 5)]
    return 10 * np.log10(np.nanmean(abs(result.rcs[:, 0, :, 0] - alone)[middle] ** 2) / np.mean(abs(alone[middle]) ** 2))


window = p.window()
window._confirm_python_script_close = lambda *_: True
if os.environ.get('START'):
    window._apply_application_palette(os.environ['START'], persist=False)
window.resize(1500, 900)
window.show()
p.pump()
window._show_isar_workspace()
print(f'{Path(sys.argv[1]).name}: method at the start: {window.combo_isar_recon.currentText()}', flush=True)
TARGETS = [(.35, .3, 1.), (-.3, -.35, .5j), (.45, -.4, -.7)]
AROUND = np.array([[.1, .05], [.6, .05], [.6, .55], [.1, .55]])
GHZ = np.linspace(8, 12, 61)


def composite_of(row, unit='m', flips=(1, 1)):
    pick(row)
    choose(window.combo_isar_units, unit)
    window.chk_isar_flip_x.setChecked(flips[0] < 0)
    window.chk_isar_flip_y.setChecked(flips[1] < 0)
    press(window.btn_isar_composite)


if 'axes' in wanted_182:
    for number, (declared, unit, flips, shape) in enumerate(((False, 'm', (1, 1), 'Polygon'), (True, 'in', (1, 1), 'Rectangle'), (True, 'ft', (-1, 1), 'Polygon'),
                                                             (False, 'in', (1, -1), 'Rectangle'), (True, 'm', (-1, -1), 'Polygon'))):
        az = np.linspace(100, 130, 121)
        whole = samples(az, GHZ, TARGETS, declared)
        row = load(f'axes {number}', dataset(az, GHZ, whole, declared))
        composite_of(row, unit, flips)
        corners = [tuple(c) for c in AROUND * flips * SCALE[unit]]
        label = f'{"body axes" if declared else "plain axes"}, {unit}, flips {flips}, {shape}'
        mesh = window._isar_meshes[0]
        begun = time.time()
        window.btn_mask_cut.click()
        panel = window._mask_cut_panel
        p.pump(lambda: not panel.runner.busy, what='the mask source')
        opened = time.time() - begun
        if not panel.load_button.isEnabled():
            say(False, f'{label}: Mask Cut does not take the Composite: "{panel.details.text()}"')
            panel.close_button.click()
            continue
        choose(panel.shape, shape)
        if shape == 'Rectangle':
            mouse(panel.ax, corners[0], corners[2])
        else:
            for corner in (*corners, corners[0]):
                mouse(panel.ax, corner)
        say(np.allclose(np.sort(np.asarray(panel.vertices), axis=0), np.sort(np.asarray(corners), axis=0), atol=.02 * SCALE[unit]), f'{label}: opened in {opened:.1f} s, the boundary is where it was drawn')
        if number == 0:
            picture('composite_mask_drawn')
        file = p.work / f'mask {number}.csv'
        p.files.append(file)
        panel.save_button.click()
        rows = window.table.rowCount()
        cuts = add_cuts(panel, panel.comparison)
        p.pump(ready)
        added = window.table.rowCount() - rows
        if added != 2:
            say(False, f'{label}: {added} datasets, "{panel.message.text()}"')
            continue
        (first_name, inner), (second_name, outer) = cuts[-2:]
        off = error_of(inner, az, GHZ, TARGETS[:1], declared)
        say(off < -22 and window.last_plot_mode == 'isar_composite', f'{label}: Include is {off:.1f} dB off, plotted as {window.last_plot_mode}, {first_name} and {second_name}')
        if number == 0:
            picture('composite_comparison_set')
        # the sum in GRIM itself: Include + Exclude, and then the source less Include
        try:
            total, left = inner.coherent_add(outer), window.table.item(row, 0).data(Qt.UserRole).coherent_subtract(inner)
            say(np.allclose(total.azimuths, az) and abs(total.rcs[:, 0, :, 0] - whole).max() < 1e-5 and abs(left.rcs - outer.rcs).max() < 1e-5, f'{label}: Coherent + and - fit the source')
        except ValueError as problem:
            say(False, f'{label}: Coherent: {problem}')
        if panel.isVisible():
            panel.close_button.click()
        # the saved mask on ISAR, turned to its look, and on a Composite again
        for button, mode in ((window.btn_isar_image, 'ISAR'), (window.btn_isar_composite, 'Composite')):
            pick(row)
            press(button)
            window.btn_mask_cut.click()
            p.pump(lambda: not panel.runner.busy, what='the mask source')
            p.files.append(file)
            panel.load_button.click()
            (name, kept), = add_cuts(panel, panel.finish)
            again = error_of(kept, az, GHZ, TARGETS[:1], declared)
            same = 10 * np.log10(np.mean(abs(kept.rcs - inner.rcs) ** 2) / np.mean(abs(inner.rcs) ** 2) + 1e-30)
            say(again < -22 and same < -40, f'{label}: the saved mask on {mode}: {again:.1f} dB off, {same:.0f} dB from the first cut')
            if panel.isVisible():
                panel.close_button.click()
    window.chk_isar_flip_x.setChecked(False)
    window.chk_isar_flip_y.setChecked(False)

if 'panels' in wanted_182:
    az = np.r_[np.linspace(-15, 15, 121), np.linspace(75, 105, 121)]
    row = load('two sectors', dataset(az, GHZ, samples(az, GHZ, TARGETS)))
    composite_of(row)
    count = len(window._isar_meshes)
    say(count == 2, f'two sectors: {count} panels')
    for number in range(count):
        pick(row)
        press(window.btn_isar_composite)
        axes = window._isar_meshes[number].axes
        window.btn_mask_cut.click()
        panel = window._mask_cut_panel
        p.pump(lambda: not panel.runner.busy, what='the mask source')
        said = panel.details.text()
        mouse(axes, tuple(AROUND[0]))                                            # chooses the panel, and is the first corner
        p.pump(lambda: not panel.runner.busy, what='the mask source')
        for corner in (*AROUND[1:], AROUND[0]):
            mouse(panel.ax, tuple(corner))
        if number == 0:
            picture('composite_panels')
        (name, kept), = add_cuts(panel, panel.finish)
        half = az[:121] if number == 0 else az[121:]
        off = error_of(kept, half, GHZ, TARGETS[:1], False)
        say(off < -22 and np.allclose(kept.azimuths, half), f'panel {number + 1}: "{said}"; its cut is {off:.1f} dB off and has the azimuths {kept.azimuths[0]:g} to {kept.azimuths[-1]:g}')
        if panel.isVisible():
            panel.close_button.click()

if 'slider' in wanted_182:
    az = np.linspace(-60, 60, 361)
    row = load('slider', dataset(az, GHZ, samples(az, GHZ, TARGETS)))
    composite_of(row)
    controls, bar = window._plot_controls_by_tab['isar'], window.plot_slider

    def settled():
        return not bar._debounce.isActive() and window._slider_request is None and ready()
    controls['slider'].click()
    choose(bar.combo_axis, 'Azimuth')
    bar.band_width.setValue(40)
    choose(bar.step_mode, 'Advance one acquired')
    p.pump(settled, what='the slider')
    for place in (30, 200):
        bar.slider.setValue(place)
        p.pump(settled, what='the slider')
        frame = bar.value_label.text()
        panel = outline('Polygon', *[tuple(c) for c in AROUND])
        rows = window.table.rowCount()
        (name, kept), = add_cuts(panel, panel.finish)
        p.pump(settled, what='the slider')
        off = error_of(kept, az, GHZ, TARGETS[:1], False) if window.table.rowCount() > rows else np.nan
        say(off < -22 and abs(np.ptp(kept.azimuths) - 40) < 1.1, f'frame "{frame}": the cut has {kept.azimuths[0]:.1f} to {kept.azimuths[-1]:.1f} deg and is {off:.1f} dB off; slider {"on" if bar.isVisible() else "off"}, plot {window.last_plot_mode}')
        if panel.isVisible():
            panel.close_button.click()
        pick(row)
        press(window.btn_isar_composite)
        if not bar.isVisible():
            controls['slider'].click()
        choose(bar.combo_axis, 'Azimuth')
        bar.band_width.setValue(40)
        p.pump(settled, what='the slider')
    controls['slider'].click()
    p.pump(ready)

if 'circle' in wanted_182:
    for looks, steps, cancel in ((720, 101, False), (1440, 401, True)):
        az, ghz = np.arange(looks) * 360. / looks, np.linspace(8, 12, steps)
        targets = [*TARGETS, (-.9, .8, .8)] if looks > 1000 else TARGETS         # half a degree between the looks holds 0.7 m around the origin
        row = load(f'circle {looks} {steps}', dataset(az, ghz, samples(az, ghz, targets)))
        begun = time.time()
        composite_of(row)
        formed = time.time() - begun
        axes = window._isar_meshes[0].axes                                       # zoom in: the whole view is 16 m high
        axes.set_xlim(-1.5, 1.5)
        axes.set_ylim(-1.5, 1.5)
        window.plot_canvas.draw()
        begun = time.time()
        window.btn_mask_cut.click()
        panel = window._mask_cut_panel
        p.pump(lambda: not panel.runner.busy, what='the mask source')
        opened = time.time() - begun
        if not panel.load_button.isEnabled():
            say(False, f'circle of {looks} by {steps}: "{panel.details.text()}"')
            continue
        for corner in (*AROUND, AROUND[0]):
            mouse(panel.ax, tuple(corner))
        rows = window.table.rowCount()
        if cancel:
            panel.finish.click()
            end = time.time() + 3
            while time.time() < end:
                p.pump()
                time.sleep(.02)
            busy, begun = panel.runner.busy, time.time()
            panel.close_button.click()
            p.pump(lambda: not panel.runner.busy, what='the canceled cut')
            stopped, nothing_added = time.time() - begun, window.table.rowCount() == rows
            window.btn_mask_cut.click()
            p.pump(lambda: not panel.runner.busy, what='the mask source')
            for corner in (*AROUND, AROUND[0]):
                mouse(panel.ax, tuple(corner))
        say(len(panel.vertices) == 4, f'circle of {looks} by {steps}: the boundary has {len(panel.vertices)} corners')
        process, begun, longest, last = psutil.Process(), time.time(), 0., time.time()
        at_rest = peak = process.memory_info().rss
        panel.finish.click()
        while panel.runner.busy:
            p.pump()
            longest, last = max(longest, time.time() - last), time.time()        # how long the window did not answer
            peak = max(peak, process.memory_info().rss)
            time.sleep(.01)
        took = time.time() - begun
        if cancel:                                            # the single steps of a cut can't be interrupted, and they grow with it
            say(busy and nothing_added and stopped < max(5, .15 * took), f'circle of {looks} by {steps}: closed during the cut, stopped after {stopped:.1f} s, no dataset added')
        p.pump(ready)
        if window.table.rowCount() == rows:
            say(False, f'circle of {looks} by {steps}: no dataset, "{panel.message.text()}"')
            continue
        (name, kept), = window._selected_datasets()
        off = error_of(kept, az, ghz, targets[:1], False, whole_turn=True)
        say(off < -22, f'circle of {looks} by {steps}: image {formed:.1f} s, Mask Cut opened in {opened:.1f} s, cut {off:.1f} dB off in {took:.1f} s with {(peak - at_rest) / 1e9:.2f} GB; the window answers within {longest:.2f} s')
        picture(f'circle_{looks}')
        if panel.isVisible():
            panel.close_button.click()

if 'beyond' in wanted_182:
    rng = np.random.default_rng(int(os.environ.get('SEED') or 1))
    ghz = np.linspace(2, 3, 41)
    told = lambda text: 'support' in text or 'too low' in text
    for number in range(int(os.environ.get('MANY') or 8)):
        declared, unit, flips = number // 2 % 2 == 1, ('in', 'm', 'ft')[number % 3], np.array([(1, 1), (-1, 1), (1, -1), (-1, -1)][number % 4])
        step, turn = float(rng.choice([1., 2.])), number % 4 != 2
        az = np.arange(0, 360, step) if turn else np.arange(-30, 31, step) + np.round(rng.uniform(-90, 90))
        a = np.radians(az)[:, None]
        limits = LIGHT / (4 * ghz[-1] * 1e9 * np.radians(step)), LIGHT / (4 * (ghz[1] - ghz[0]) * 1e9)

        def reach(corners):
            """How far out the mask lies, at the look that supports it least: up to 1 every look supports it. Corners in meters, axes of the data."""
            x, y = np.asarray(corners).T
            across, along = (y * np.cos(a) - x * np.sin(a), x * np.cos(a) + y * np.sin(a)) if declared else (x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a))
            return max(abs(across).max() / limits[0], abs(along).max() / limits[1])

        def mask(low, high):
            for _ in range(20000):
                far, way = rng.uniform(0, 1.6) * limits[0], rng.uniform(0, 2 * np.pi)
                corners = np.array([far * np.cos(way), far * np.sin(way)]) + .25 * np.array([[-1, -1], [1, -.8], [.9, 1], [-1, .8]])
                if low < reach(corners) < high and np.hypot(*corners.T).max() < .93 * np.hypot(*limits):
                    return corners
            raise RuntimeError('no such mask')

        masks = {'inside': mask(.4, .94), 'beyond': mask(1.06, 1.6)}
        spots = [(*corners.mean(axis=0), 1.) for corners in masks.values()]
        row = load(f'beyond {number}', dataset(az, ghz, samples(az, ghz, spots, declared), declared))
        composite_of(row, unit, flips.tolist())
        label = f'{"body axes" if declared else "plain axes"}, {"circle" if turn else "sector"} in steps of {step:g} deg, {unit}, flips {flips.tolist()}'
        for which, corners in masks.items():
            if window.last_plot_mode != 'isar_composite':
                pick(row)
                press(window.btn_isar_composite)
            window.btn_mask_cut.click()
            panel = window._mask_cut_panel
            p.pump(lambda: not panel.runner.busy, what='the mask source')
            choose(panel.shape, 'Polygon')
            places = corners * flips * SCALE[unit]
            low, high = places.min(axis=0), places.max(axis=0)
            panel.ax.set_xlim(low[0] - .3 * SCALE[unit], high[0] + .3 * SCALE[unit])
            panel.ax.set_ylim(low[1] - .3 * SCALE[unit], high[1] + .3 * SCALE[unit])
            for corner in (*map(tuple, places), tuple(places[0])):
                mouse(panel.ax, corner)
            text = panel.message.text()
            say(len(panel.vertices or ()) == 4 and told(text) == (which == 'beyond'), f'{label}: mask at {reach(corners):.2f} of the supported distance, drawn: "{text}"')
            if number == 0:
                window.resize(1100, 800)                        # a laptop's window: the sentence needs two lines there
                p.pump()
                picture(f'drawn_{which}')
                window.resize(1500, 900)
                p.pump()
            file = p.work / f'beyond {number} {which}.csv'
            p.files.append(file)
            panel.save_button.click()
            p.pump()
            for mode in 'Composite', 'ISAR':
                if mode == 'ISAR':
                    panel.close_button.click()
                    pick(row)
                    press(window.btn_isar_image)
                    window.btn_mask_cut.click()
                    p.pump(lambda: not panel.runner.busy, what='the mask source')
                p.files.append(file)
                panel.load_button.click()
                p.pump()
                text = panel.message.text().replace('Mask loaded in physical coordinates. The target origin must match; different grids select different pixel centers.', '...')
                good = told(text) == (which == 'beyond') if mode == 'Composite' or which == 'inside' else told(text) or 'outside' in text        # ISAR of a circle is a square within the area
                say(good, f'{label}: the same mask loaded on {mode}: "{text}"')
            if number == 0:
                picture(f'beyond_{which}')
            panel.close_button.click()
            p.pump()
    window.chk_isar_flip_x.setChecked(False)
    window.chk_isar_flip_y.setChecked(False)

if 'other' in wanted_182:
    az = np.linspace(-20, 20, 161)
    whole = samples(az, GHZ, TARGETS)
    row = load('other', dataset(az, GHZ, whole))
    # cut twice: first the right half, then one target of it
    composite_of(row)
    half = [(.05, -.8), (.8, -.8), (.8, .8), (.05, .8)]
    panel = outline('Rectangle', *half)
    (name, one), = add_cuts(panel, panel.finish)
    off = error_of(one, az, GHZ, [TARGETS[0], TARGETS[2]], False)
    if panel.isVisible():
        panel.close_button.click()
    pick(window.table.rowCount() - 1)
    press(window.btn_isar_composite)
    panel = outline('Polygon', *[tuple(c) for c in AROUND])
    (name, two), = add_cuts(panel, panel.finish)
    say(off < -22 and error_of(two, az, GHZ, TARGETS[:1], False) < -20, f'cut twice: {off:.1f} and {error_of(two, az, GHZ, TARGETS[:1], False):.1f} dB off, "{name}"')
    if panel.isVisible():
        panel.close_button.click()
    # another plot during a cut: nothing is lost, and Mask Cut can be used again
    composite_of(row)
    panel = outline('Polygon', *[tuple(c) for c in AROUND])
    rows = window.table.rowCount()
    panel.finish.click()
    press(window.btn_isar_image)
    p.pump(lambda: not panel.runner.busy, what='the cut')
    p.pump(ready)
    print(f'      another plot during a cut: {window.table.rowCount() - rows} dataset(s) added, plot {window.last_plot_mode}, panel {"shown" if panel.isVisible() else "closed"}: "{panel.details.text()}" "{panel.message.text()}"', flush=True)
    if panel.isVisible():
        panel.close_button.click()
    composite_of(row)
    for theme in ('Windows Classic', 'Colorful', 'Dark'):
        panel = outline('Polygon', *[tuple(c) for c in AROUND])
        window._apply_application_palette(theme, persist=False)
        p.pump(ready)
        if panel.vertices is None or not panel.finish.isEnabled():
            print(f'      {theme}: the boundary is gone: "{panel.details.text()}" "{panel.message.text()}"', flush=True)
        else:
            (name, kept), = add_cuts(panel, panel.finish)
            say(error_of(kept, az, GHZ, TARGETS[:1], False) < -22, f'{theme}: the theme changed after drawing, {error_of(kept, az, GHZ, TARGETS[:1], False):.1f} dB off')
        if panel.isVisible():
            panel.close_button.click()
        composite_of(row)
    # samples without phase
    power = dataset(az, GHZ, abs(whole).astype(complex))
    nothing = load('empty', dataset(az, GHZ, np.full_like(whole, np.nan)))
    pick(nothing)
    press(window.btn_isar_composite)
    print(f'      no samples: "{window.status.currentMessage()[:140]}"', flush=True)
    window.btn_mask_cut.click()
    p.pump()
    print(f'      Mask Cut without an image: "{window._mask_cut_panel.details.text()}"', flush=True)
    window._mask_cut_panel.close_button.click()

for problem in p.problems:
    wrong += 1
    print('PROBLEM', problem['where'], problem['error'], flush=True)
for dialog in p.dialogs:
    print('      dialog:', str(dialog)[:200], flush=True)
print(f'=== {right} right, {wrong} wrong, {time.time() - started:.0f} s, {Path(sys.argv[1]).name}, {" ".join(wanted_182)}', flush=True)
leave(1 if wrong else 0)
