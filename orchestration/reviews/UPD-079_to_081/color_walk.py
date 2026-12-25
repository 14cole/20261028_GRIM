"""UPD-081 (and UPD-077): the images of the ISAR tab one after another by lot: does each have the color scale that a person expects?

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-079_to_081/color_walk.py [SECONDS [SEED]]

The rules, written down here once more on their own:
* limits that the user typed or set with the peak button hold for every image, until both boxes are equal or the scale changes between dB and linear
  (or until an ISAR image of something new lies wholly outside);
* otherwise an ISAR image has limits of its own, from its peak down to 60 dB below it (linear: its lowest value), fitted when the dataset, the kind of
  plot or the scale changes, and kept while only a part of the same dataset is shown (made equal by hand meanwhile: from the lowest to the highest value);
* otherwise Azimuth vs. Downrange has its own ones every time: its peak down to 60 dB below it, or its lowest value if that is higher, in one scale for
  all of its images or one for each;
* the boxes show the limits of the ISAR image, and are equal where the scale is automatic.
"""
import os
import random
import sys
import time
from pathlib import Path

sys.path[1:1] = [str(Path(__file__).resolve().parent.parent / 'UPD-024_to_028')]
import numpy as np
from window import RcsGrid, UNITS, add, app, choose_rows, open_window, settle

seconds, seed = (float(sys.argv[1]) if len(sys.argv) > 1 else 60.), (int(sys.argv[2]) if len(sys.argv) > 2 else 1)
rng, lot, wrong = np.random.default_rng(1), random.Random(seed), 0
window = open_window(1550, 900)
window.chk_auto_plot.setChecked(False) if hasattr(window, 'chk_auto_plot') else None
az, fr = np.arange(-20., 21., 2.), np.linspace(8, 12, 21)
noise = rng.normal(size=(len(az), 1, len(fr), 1)) + 1j * rng.normal(size=(len(az), 1, len(fr), 1))
for name, factor in (('weak', 1.), ('30 dB stronger', 31.6), ('70 dB weaker', 3e-4)):
    add(window, RcsGrid(az, [0.], fr, ['HH'], units=UNITS, rcs=factor * noise), name)
window._show_plot_workspace('isar')
settle(window)


def say(text):
    global wrong
    wrong += 1
    if wrong < 15:
        print('WRONG', text, flush=True)


def draw(kind):
    window.status.showMessage('')
    window._plot_controls_by_tab['isar'][kind].click()
    end = time.monotonic() + 20
    while ' updated' not in window.status.currentMessage() and time.monotonic() < end:
        app.processEvents(); time.sleep(.004)
    settle(window, .05)
    if window.last_plot_mode != kind:
        say(f'{kind} is not drawn: {window.status.currentMessage()}')


def images():
    """(lowest, highest) and color limits of each image."""
    found = []
    for mesh in window._current_isar_image_meshes():
        values = np.asarray(getattr(mesh, 'native_values', mesh.get_array()), float); values = values[np.isfinite(values)]
        found.append(((values.min(), values.max()), mesh.get_clim()))
    return found


def rows_of(rows, part):
    choose_rows(window, *rows)
    for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
        listing.selectAll()
    if part:
        window.list_freq.clearSelection()
        for row in range(10):
            window.list_freq.item(row).setSelected(True)
    settle(window, .05)


# What the boxes hold: limits of the user, those that GRIM fitted to the last ISAR image, or nothing (both equal), with the fitted ones set aside or not.
holds, user, fitted, aside, key = 'nothing', None, None, False, None
kind, rows, part, steps, seen, drawn_linear = None, (0,), False, 0, {}, False
rows_of(rows, part)
end = time.monotonic() + seconds
while time.monotonic() < end:
    what = lot.choices(['draw', 'rows', 'part', 'scale', 'typed', 'automatic', 'peak', 'shared'], [40, 16, 8, 6, 6, 8, 6, 8])[0]
    boxes, linear = (window.spin_plot_zmin, window.spin_plot_zmax), window._plot_scale_is_linear()
    if what in ('typed', 'peak') and (not kind or linear != drawn_linear):
        continue                                                        # the picture still has the other scale
    steps += 1; seen[what] = seen.get(what, 0) + 1
    if what == 'rows':
        rows = lot.choice([(0,), (1,), (2,), (0, 1)]); rows_of(rows, part)
    elif what == 'part':
        part = not part; rows_of(rows, part)
    elif what == 'scale':                                               # limits in dB say nothing on a linear scale: both boxes are made 0
        window.combo_plot_scale.setCurrentIndex(1 - window.combo_plot_scale.currentIndex()); settle(window, .05)
        holds = 'nothing'
    elif what == 'typed':
        peak = max(high for (_low, high), _limits in images())
        user = (0., peak * 2) if linear else (round(peak - 37., 3), round(peak + 5., 3))
        for spin, value in zip(boxes, user):
            spin.setValue(value)
        user, holds = tuple(spin.value() for spin in boxes), 'user'
        settle(window, .05)
    elif what == 'automatic':
        for spin in boxes:
            spin.setValue(0.)
        holds = 'nothing'; settle(window, .05)
    elif what == 'peak':
        window.spin_isar_peak_drop.setValue(25.); window.btn_isar_peak_scale.click(); settle(window, .05)
        user, holds = tuple(spin.value() for spin in boxes), 'user'
        peak = max(high for (_low, high), _limits in images())
        if abs(user[1] - peak) > 1e-6 * max(1, abs(peak)):
            say(f'step {steps}: the peak button sets {user}, the peak is {peak}')
    elif what == 'shared':
        window.chk_colorbar_shared.toggle(); settle(window, .05)
    if what != 'draw':
        continue
    shared = window.chk_colorbar_shared.isChecked()
    kind, drawn_linear = lot.choice(['isar_image', 'isar_composite', 'az_vs_range', 'az_vs_range']), linear
    draw(kind)
    drawn = images()
    about = f'step {steps}: {kind} of {rows}{" in part" if part else ""}, {"linear" if linear else "dB"}, the boxes held {user if holds == "user" else holds}'
    seen[kind] = seen.get(kind, 0) + 1
    if len(drawn) != len(rows):
        say(f'{about}: {len(drawn)} images'); continue
    lowest, highest = min(low for (low, _high), _limits in drawn), max(high for (_low, high), _limits in drawn)
    each = lambda own: [own(lowest, highest)] * len(rows) if shared else [own(*levels) for levels, _limits in drawn]
    if kind != 'az_vs_range':
        if aside and holds == 'nothing':
            holds = 'fitted'
        aside = False
        if key != (rows, kind, linear) and (holds != 'user' or user[1] < lowest or user[0] > highest):
            holds, fitted = 'fitted', (lowest if linear else highest - 60., highest)
        key = (rows, kind, linear)
        # Both boxes made equal by hand under an image that stays: from its lowest value to its highest.
        expected = [user if holds == 'user' else fitted] * len(rows) if holds != 'nothing' else each(lambda low, high: (low, high))
    elif holds == 'user':
        expected = [user] * len(rows)
    else:
        aside = aside or holds == 'fitted'
        holds = 'nothing'
        expected = each(lambda low, high: (low if linear else max(low, high - 60.), high))
    for (levels, limits), wanted in zip(drawn, expected):
        if not np.allclose(limits, wanted, rtol=1e-5, atol=1e-5 if not linear else 1e-12 + 1e-5 * abs(wanted[1])):
            say(f'{about}: levels {levels[0]:.4g} to {levels[1]:.4g}, colors {limits[0]:.4g} to {limits[1]:.4g}, not {wanted[0]:.4g} to {wanted[1]:.4g}')
    shown = tuple(spin.value() for spin in boxes)
    if holds == 'nothing':
        if shown[0] < shown[1]:
            say(f'{about}: the boxes say {shown}, the scale is automatic')
    elif not np.allclose(shown, expected[0], rtol=1e-5, atol=1e-5 if not linear else 1e-9):
        say(f'{about}: the boxes say {shown}, the image has {expected[0]}')
print(f'{steps} steps: ' + ', '.join(f'{k} {v}' for k, v in sorted(seen.items())))
print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
sys.stdout.flush(); os._exit(bool(wrong))
