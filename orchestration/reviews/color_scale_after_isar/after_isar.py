"""Does each plot with a color scale keep its own one after an ISAR image was drawn?

    ../UPD-024_to_028/run.sh CHECKOUT ../color_scale_after_isar/after_isar.py [PLOT [called]]

Each plot is drawn, then an ISAR image, then the plot again, then the image again. Nobody touches the color limits: the scales of the first and the second
time must be the same. Then the same with limits that the user typed after the first plot: these hold for the page where they were typed, because the
pages "Plots" and "ISAR" have color boxes of their own. With `called` the script calls GRIM's functions and stays on one page, in place of the button of
the right page. No button does that, so its faults are none that a user can meet.
"""
import os
import sys
import time
from pathlib import Path

sys.path[1:1] = [str(Path(__file__).resolve().parent.parent / 'UPD-024_to_028')]
import numpy as np
from window import RcsGrid, UNITS, add, app, choose_rows, open_window, settle

wrong = 0
CHOSEN, CALLED = sys.argv[1:2], 'called' in sys.argv
rng = np.random.default_rng(1)
az, fr = np.arange(-20., 21., 2.), np.linspace(8, 12, 21)
noise = rng.normal(size=(len(az), 1, len(fr), 1)) + 1j * rng.normal(size=(len(az), 1, len(fr), 1))
PLOTS = dict(waterfall='Waterfall', delta_map='Delta Map', range_freq='Range vs. Frequency', az_vs_range='Azimuth vs. Downrange')


def draw(window, kind):
    window.status.showMessage('')
    if CALLED:
        getattr(window, dict(waterfall='_plot_waterfall', delta_map='_plot_delta_map', range_freq='_plot_range_freq', az_vs_range='_plot_az_vs_range', isar_image='_plot_isar_image')[kind])()
    else:
        tab = next(name for name, controls in window._plot_controls_by_tab.items() if kind in controls)
        window._show_plot_workspace(tab); settle(window, .05)
        window._plot_controls_by_tab[tab][kind].click()
    end = time.monotonic() + 20
    while ' updated' not in window.status.currentMessage() and time.monotonic() < end:
        app.processEvents(); time.sleep(.004)
    settle(window, .1)
    if window.last_plot_mode != kind:
        print(f'   {kind} is not drawn: {window.status.currentMessage()!r}')
    meshes = [artist for ax in window.plot_axes or [window.plot_ax] for artist in [*ax.images, *ax.collections]
              if hasattr(artist, 'get_array') and artist.get_array() is not None]
    return tuple(round(float(v), 2) for v in meshes[0].get_clim())


for typed in (None, (-25., 5.)):
    for kind, name in PLOTS.items():
        if CHOSEN and kind not in CHOSEN:
            continue
        if not CALLED and kind == 'range_freq':
            continue                                                    # no page has a button for it
        window = open_window(1550, 900)
        for label, factor in (('one', 1.), ('two', 1.3)):
            add(window, RcsGrid(az, [0.], fr, ['HH'], units=UNITS, rcs=factor * noise), label)
        choose_rows(window, *((0, 1) if kind == 'delta_map' else (0,)))
        for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
            listing.selectAll()
        settle(window, .1)
        first = draw(window, kind)
        if typed:
            for spin, value in zip((window.spin_plot_zmin, window.spin_plot_zmax), typed):
                spin.setValue(value)
            settle(window, .1)
            first = typed if kind != 'delta_map' else first          # this map has a scale of its own
        if kind == 'delta_map':
            choose_rows(window, 0); [listing.selectAll() for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev)]
        image = draw(window, 'isar_image')
        if kind == 'delta_map':
            choose_rows(window, 0, 1); [listing.selectAll() for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev)]
        second = draw(window, kind)
        boxes = window.spin_plot_zmin.value(), window.spin_plot_zmax.value()
        if kind == 'delta_map':
            choose_rows(window, 0); [listing.selectAll() for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev)]
        again = draw(window, 'isar_image')
        right = np.allclose(first, second, atol=.011) and np.allclose(image, again, atol=.011) and (not typed or np.allclose(image, typed) == (CALLED or kind == 'az_vs_range'))
        wrong += not right
        print(f'{"right" if right else "WRONG"} {name}{", limits typed" if typed else ""}: first {first}, after an ISAR image {second}; image {image}, again {again}; boxes {boxes}', flush=True)
        window.hide()
print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
sys.stdout.flush(); os._exit(bool(wrong))
