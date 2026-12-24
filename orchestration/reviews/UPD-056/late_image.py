"""Is the picture in the ISAR tab always that of the button pressed last, however long the earlier ones take?

    late_image.py [SEED [ROUNDS]]      with run.sh, or with the checkout on PYTHONPATH

Every button is pressed once on its own first, and its picture is kept. Then come rounds of two to five quick presses at random. The computation
takes a random time and at times ignores that it was canceled. At the end of a round the canvas has to show, pixel by pixel, the kept picture of
the last button. Exits 1 on any fault. About a minute for 25 rounds.
"""
import random
import sys
import threading
import time
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028'), str(HERE.parents[1] / 'checks')]
import probe_kit
from GRIM_Backend.plotting.modes import isar_mode
from window import RcsGrid, UNITS, add, app, choose_rows, open_window, pick, settle

given = [int(value) for value in sys.argv[1:] if value.isdigit()]
seed, rounds = given + [1, 40][len(given):]
rng, window, count, examples = random.Random(seed), open_window(1200, 800), Counter(), []
buttons = window._plot_controls_by_tab['isar']
if buttons['auto_plot'].isChecked():
    buttons['auto_plot'].click()
azimuth, frequency = np.arange(-10., 10.05, .25), np.linspace(8, 12, 61)
k = 4 * np.pi * frequency * 1e9 / 299792458.
field = 1 + .5 * np.exp(-1j * k * (.3 * np.sin(np.radians(azimuth))[:, None] + .2 * np.cos(np.radians(azimuth))[:, None]))
add(window, RcsGrid(azimuth, [0.], frequency, ['VV'], rcs=field[:, None, :, None], units=UNITS), 'body')
real, slow = isar_mode.compute_selection, [0.]


def compute(params):
    """The real computation, later than usual, and at times deaf to the cancel."""
    end, deaf = time.monotonic() + slow[0] * rng.random(), slow[0] and rng.random() < .5
    while time.monotonic() < end and (deaf or not params['_cancel_event'].is_set()):
        time.sleep(.002)
    return real(dict(params, _cancel_event=threading.Event()) if deaf else params)


isar_mode.compute_selection = compute


def rest():
    for _ in range(3):
        settle(window, .05)
        while getattr(window, '_isar_busy', False) or getattr(window, '_isar_pending', None):
            settle(window, .02)


def picture():
    window.plot_canvas.draw()
    return np.asarray(window.plot_canvas.buffer_rgba()).copy()


names = [name for name in ('isar_image', 'isar_composite', 'az_vs_range') if name in buttons]
choose_rows(window, 0)
for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
    pick(listing, range(listing.count()))
kept = {}
for _ in range(2):                               # the second time, so that limits and boxes have settled
    for name in names:
        buttons[name].click()
        rest()
        kept[name] = picture()
        assert window.last_plot_mode == name, (name, window.last_plot_mode, window.status.currentMessage())
assert not any(np.array_equal(kept[a], kept[b]) for a in names for b in names if a < b)
for turn in range(rounds):
    slow[0], pressed = rng.choice([.05, .3, .6]), []
    for _ in range(rng.randint(2, 5)):
        pressed.append(rng.choice(names))
        buttons[pressed[-1]].click()
        settle(window, rng.choice([0, .01, .1, .3]))
    rest()
    slow[0] = 0.
    count['rounds'] += 1
    shown = picture()
    if not np.array_equal(shown, kept[pressed[-1]]):
        looks = [name for name in names if np.array_equal(shown, kept[name])]
        off = np.mean(np.any(shown != kept[pressed[-1]], axis=2)) if shown.shape == kept[pressed[-1]].shape else 1
        count['FAULTS'] += 1
        examples.append(f"{' > '.join(pressed)}: shows {looks[0] if looks else f'another picture, {off:.1%} of its pixels differ'}; mode {window.last_plot_mode}, status {window.status.currentMessage()!r}")
        buttons[pressed[-1]].click()
        rest()
print(dict(count))
print('\n'.join(examples[:20]))
print('ALL RIGHT' if not count['FAULTS'] else f"WRONG: {count['FAULTS']}")
probe_kit.leave(1 if count['FAULTS'] else 0)
