"""ISAR, Composite and Mask Cut in the real window, on a body of exact point targets shaped like a rocket (UPD-179, UPD-180).

    python in_window.py CHECKOUT OUT FILES [part ...]

Parts: images (every method, levels, notes, pictures), cut (with the mouse, whole area), scene (a cut from an image whose
entered scene leaves the nose out), noise, cancel. PICTURES=folder keeps pictures, START=theme. The part "scene" says WRONG
if a dataset comes out with an error above -15 dB; a refusal is right for the version before UPD-180.
"""
import os
import sys
import time
from pathlib import Path

probe = Path(__file__).resolve().parents[2] / 'checks/probes/probe_isar.py'
text = probe.read_text(encoding='utf-8')
wanted_180 = sys.argv[4:] or ['images', 'cut', 'scene', 'noise', 'cancel']
sys.argv[3:] = []
head = text.split("\nwith p.step('reconstructions'):")[0].replace("p = Probe('isar')", "p = Probe('isar', limit=400)")
tools = text.split('# --- the main window')[1].split('\n', 1)[1].split("\nwith p.step('window: ISAR'):")[0]
masks = 'def outline(' + text.split('\ndef outline(')[1].split("\nwith p.step('window: Mask Cut'):")[0]
for source in (head, tools, masks):
    exec(compile(source, str(probe), 'exec'))
from matplotlib.backend_bases import MouseEvent
from matplotlib.path import Path as Outline
from probe_kit import leave

pictures = Path(os.environ['PICTURES']) if os.environ.get('PICTURES') else None
right = wrong = 0
started = time.time()


def say(good, text):
    global right, wrong
    right, wrong = right + bool(good), wrong + (not good)
    print(f'{"ok   " if good else "WRONG"} {text}', flush=True)


def picture(name):
    if pictures:
        pictures.mkdir(parents=True, exist_ok=True)
        window.grab().save(str(pictures / f'{name}.png'))


# a rocket seen from the front at azimuth 0: nose toward the radar (negative range), fins at the back
body = [(0., -1.1)] + [(side * .09, y) for y in np.linspace(-.8, .9, 9) for side in (-1, 1)] + [(side * x, .55 + x) for side in (-1, 1) for x in (.18, .27, .36)] + [(side * .36, 1.05) for side in (-1, 1)]
rng = np.random.default_rng(7)
POINTS_180 = [(x, y, complex((1. if y == -1.1 else .35) * np.exp(2j * np.pi * rng.random()))) for x, y in body]
AZ_180, F_180 = np.linspace(-15, 15, 121), np.linspace(8, 12, 121)
exact = field(AZ_180, F_180, POINTS_180)
window = p.window()
window._confirm_python_script_close = lambda *_: True
if os.environ.get('START'):
    window._apply_application_palette(os.environ['START'], persist=False)
window.resize(1500, 900)
window.show()
new = Path(sys.argv[1], 'GRIM_Backend/isar/support.py').exists()
print(f'{Path(sys.argv[1]).name}: {"with" if new else "before"} UPD-179; method at the start: {window.combo_isar_recon.currentText()}', flush=True)
rocket = load('rocket', grid(AZ_180, F_180, exact[..., None]))
window._show_isar_workspace()
choose(window.combo_isar_units, 'm')
more = window.isar_advanced
nose = [(0., -1.1)]


def levels_of(targets):
    """The level at each target in dB relative to its size."""
    (x, y, level), = canvas_images()
    found = []
    for tx, ty, size in targets:
        near = level[np.ix_(abs(x - tx) < max(.035, 1.1 * (x[1] - x[0])), abs(y - ty) < max(.035, 1.1 * (y[1] - y[0])))]
        found.append(near.max() - 20 * np.log10(abs(size)) if near.size else np.nan)         # the image of an older version may end before
    return np.array(found)


def cut_error(samples, corners):
    """How far Include is from the exact field of the targets inside, in dB below them, in the middle of the sweep."""
    inside = Outline([*corners, corners[0]]).contains_points([(x, y) for x, y, _s in POINTS_180])
    alone = field(AZ_180, F_180, [each for each, is_in in zip(POINTS_180, inside) if is_in])
    middle = np.s_[24:-24, 0, 24:-24]
    off = samples[..., 0][middle] - alone[middle]
    return 10 * np.log10(np.mean(abs(off) ** 2) / np.mean(abs(alone[middle]) ** 2)), inside.sum()


if 'images' in wanted_180:
    pick(rocket)
    for name, button in (('at the start', window.btn_isar_image), ('Recommended', window.btn_isar_image), ('Fast', window.btn_isar_image), ('Accurate', window.btn_isar_image),
                         ('Coherent back', window.btn_isar_image), ('Recommended', window.btn_isar_composite), ('Fast', window.btn_isar_composite)):
        if name != 'at the start':
            choose(window.combo_isar_recon, name)
        begun = time.time()
        press(button)
        took = time.time() - begun
        kind = 'composite' if button is window.btn_isar_composite else 'image'
        # the nose stands alone, so its level can be read
        level = levels_of(POINTS_180[:1])[0]
        title = window._isar_meshes[0].axes.get_title()
        blank = np.isnan(np.asarray(window._isar_meshes[0].native_values)).mean()
        note = window.status.currentMessage()
        print(f'      {kind}, {name}: nose {level:.2f} dB, {100 * blank:.0f}% blank, {took:.1f} s, title "{title}", status "{note[:260]}"', flush=True)
        if new and name != 'Fast' and name != 'Accurate':
            say(abs(level) < .3, f'{kind}, {name}: the nose at 1.1 m reads {level:.2f} dB')
        picture(f'{kind}_{name.replace(" ", "_")}')

corners_fins = [(-.45, .62), (.45, .62), (.45, 1.2), (-.45, 1.2)]
if 'cut' in wanted_180:
    pick(rocket)
    choose(window.combo_isar_recon, 'Recommended')
    press(window.btn_isar_image)
    around_nose = [(-.3, -1.35), (.3, -1.35), (.3, -.95), (-.3, -.95)]
    panel = outline('Polygon', *around_nose)
    picture('mask_drawn')
    rows, begun = window.table.rowCount(), time.time()
    (name, kept), = add_cuts(panel, panel.finish)
    if window.table.rowCount() == rows:
        say(not new, f'Include of the nose, whole area: no dataset, "{panel.message.text()}"')
        panel.close_button.click()
    else:
        error, count = cut_error(kept.rcs, around_nose)
        say(error < -20, f'Include of the nose, whole area: {error:.1f} dB, {count} target(s), {time.time() - begun:.1f} s, "{name}"')
    picture('include_of_the_nose')

if 'scene' in wanted_180:
    for half_y in (1.05, .95, .8):
        pick(rocket)
        choose(window.combo_isar_recon, 'Recommended')
        enter(more.scene, (more.x_half, .6), (more.y_half, half_y))
        press(window.btn_isar_image)
        # around the middle of the body: 4 targets
        waist = [(-.25, -.3), (.25, -.3), (.25, .15), (-.25, .15)]
        panel = outline('Rectangle', *waist)
        if half_y == .8:
            picture('scene_mask_drawn')
        rows = window.table.rowCount()
        try:
            got = add_cuts(panel, panel.finish)
        except Exception as error:
            got = []
        if window.table.rowCount() == rows:
            say(not new, f'a scene of 0.6 by {half_y} m leaves the nose out: no dataset, "{panel.message.text()}"')
        else:
            error, count = cut_error(got[0][1].rcs, waist)
            say(error < -15, f'a scene of 0.6 by {half_y} m leaves the nose out: Include of the waist is {error:.1f} dB off, {count} targets, message "{panel.message.text()}"')
        if half_y == .8:
            picture('scene_include')
        if panel.isVisible():
            panel.close_button.click()
        more.scene.setChecked(False)

if 'noise' in wanted_180:
    noise = .1 * (rng.normal(size=exact.shape) + 1j * rng.normal(size=exact.shape)) / np.sqrt(2)
    noisy = load('noisy', grid(AZ_180, F_180, (exact + noise)[..., None]))
    pick(noisy)
    choose(window.combo_isar_recon, 'Recommended')
    press(window.btn_isar_image)
    around_nose = [(-.3, -1.35), (.3, -1.35), (.3, -.95), (-.3, -.95)]
    panel = outline('Polygon', *around_nose)
    rows = window.table.rowCount()
    (name, kept), = add_cuts(panel, panel.finish)
    if window.table.rowCount() == rows:
        say(not new, f'Include of the nose, with noise: no dataset, "{panel.message.text()}"')
        panel.close_button.click()
    else:
        error, count = cut_error(kept.rcs, around_nose)
        say(error < -18, f'Include of the nose, with noise: {error:.1f} dB off')

if 'cancel' in wanted_180:
    az, f = np.linspace(-20, 20, 401), np.linspace(8, 12, 401)
    large = load('large', grid(az, f, field(az, f, POINTS_180)[..., None]))
    pick(large)
    press(window.btn_isar_image)
    panel = outline('Rectangle', *corners_fins)
    rows = window.table.rowCount()
    panel.finish.click()
    end = time.time() + 1.
    while time.time() < end:
        p.pump()
        time.sleep(.02)
    was_busy = panel.runner.busy
    begun = time.time()
    panel.close_button.click()
    p.pump(lambda: not panel.runner.busy, what='the canceled cut')
    say(was_busy and window.table.rowCount() == rows, f'401 by 401: closed during the cut (busy: {was_busy}), stopped after {time.time() - begun:.1f} s, no dataset added')
    panel = outline('Rectangle', *corners_fins)
    begun = time.time()
    rows = window.table.rowCount()
    got = add_cuts(panel, panel.finish)
    took = time.time() - begun
    if window.table.rowCount() == rows:
        say(not new, f'401 by 401: no dataset, "{panel.message.text()}"')
        leave(1 if wrong else 0)
    inside = Outline([*corners_fins, corners_fins[0]]).contains_points([(x, y) for x, y, _s in POINTS_180])
    alone = field(az, f, [each for each, is_in in zip(POINTS_180, inside) if is_in])
    middle = np.s_[80:-80, 0, 80:-80]
    off = 10 * np.log10(np.mean(abs(got[0][1].rcs[..., 0][middle] - alone[middle]) ** 2) / np.mean(abs(alone[middle]) ** 2))
    say(off < -18, f'401 by 401: the cut again, {off:.1f} dB off, {took:.1f} s')

for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'], flush=True)
print(f'=== {right} right, {wrong} wrong, {time.time() - started:.0f} s, {Path(sys.argv[1]).name}, {" ".join(wanted_180)}', flush=True)
leave(1 if wrong else 0)
