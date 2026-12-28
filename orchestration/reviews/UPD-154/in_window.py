"""UPD-154 in the real window: the examples, the way back from Checks and options, mesh normals, shadowing.

    PYTHONPATH=orchestration/checks python in_window.py CHECKOUT OUT FILES [PART ...]        SEED=…  PICTURES=folder

FILES is a folder that UPD-123/rocket_files.py has written.

example    Assembly's example as its README says: the six files dropped at once, Correct slanted looks checked, built with the button;
           the script gives the same field, and the tab opens what it saved
back       Checks and options from every kind of part and back, with the mouse; also after New vehicle, a saved vehicle, a removed part
random=N   N random clicks among these, against a model of my own
normals    Show mesh normals and Flip mesh normals with closed, open, reversed and touching bodies: the texts, the colors, the key, eyes, themes
shadow     on for a new vehicle; a saved vehicle keeps what it says; a body without a mesh
opened     what the 3-D view shows once a saved vehicle is opened
modes      the normals in each way that the body can be drawn, for a look
vehicle=N  N random vehicles put together in a script and in the window: the same settings, the same refusals, the same field
refused    what the script says about wrong files, units and names; it must not write over a file that it reads
"""
import io
import tarfile
import os
import sys
from pathlib import Path

mine_154 = sys.argv[4:] or ['example', 'back', 'random=150', 'normals', 'shadow']
sys.argv[4:] = ['none']
HERE_154 = Path(__file__).resolve().parent
__file__ = str(HERE_154.parent / 'UPD-148' / 'drop_again.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nimport contextlib\nimport io\nfor part_148 in mine_148:')[0], __file__, 'exec'), globals())
sys.path.insert(1, str(HERE_154.parent / 'UPD-093'))
import json as json_154
import random
import time
import shutil as shutil_154
from PySide6.QtCore import QPoint
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QCheckBox, QLabel, QPushButton, QToolButton
from GRIM_Backend.assembly import headless
from probe_kit import leave
from GRIM_Backend.ui.palette import APPLICATION_PALETTES
from rocket import rocket, turned_body

SHOTS = Path(os.environ['PICTURES']) if os.environ.get('PICTURES') else None
if SHOTS:
    SHOTS.mkdir(parents=True, exist_ok=True)
window.resize(1500, 950)
canvas_154, tree = space.scene_canvas, Path(sys.argv[1]).resolve()
REVIEW_KEY = ('review', '')


def picture(name):
    if SHOTS:
        p.pump()
        window.grab().save(str(SHOTS / f'{name}.png'))


def click(widget, place=None):
    """A click with the mouse where the widget is, as far as it can be seen. The panel is locked for a moment while the 3-D view is worked out."""
    until = time.monotonic() + 20.
    while not widget.isEnabled() and panel.job_is_running() and time.monotonic() < until:
        p.pump(); time.sleep(.01)
    seen = widget.visibleRegion().boundingRect()
    if not widget.isEnabled() or seen.isEmpty():
        raise RuntimeError(f'{widget} cannot be clicked: enabled {widget.isEnabled()}, seen {seen}')
    if place is None and isinstance(widget, QCheckBox):
        place = QPoint(seen.left() + 10, seen.center().y())             # beside its text a box takes no click
    QTest.mouseClick(widget, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, place or seen.center())
    p.pump()


def stl(name, triangles):
    triangles = np.asarray(triangles, '<f4')
    rows = np.zeros(len(triangles), np.dtype([('normal', '<f4', 3), ('corners', '<f4', (3, 3)), ('more', '<u2')]))
    rows['corners'] = triangles
    (D / name).write_bytes(b' ' * 80 + np.uint32(len(rows)).tobytes() + rows.tobytes())


def click_row(key):
    rows = [part.key for part in panel.vehicle_parts()]
    item = panel.parts_table.item(rows.index(key), 1)
    panel.parts_table.scrollToItem(item)
    p.pump()
    spot = panel.parts_table.visualItemRect(item)
    QTest.mouseClick(panel.parts_table.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(spot.left() + 60, spot.center().y()))
    p.pump()


def showing():
    """What the lower half shows: the key of a part, or the checks; and whether the buttons and the list say the same."""
    key, page = panel._selected_part, panel.part_pages.currentWidget()
    review = page is panel._part_scrolls['review']
    title = panel.part_title.text()
    row = panel.parts_table.currentRow()
    keys_ = [part.key for part in panel.vehicle_parts()]
    fits = (review == (key == REVIEW_KEY) == panel.review_button.isChecked() == panel.back_button.isVisible()
            and (title == 'Checks and options') == review
            and (review or (key in keys_ and row == keys_.index(key) and title == panel.vehicle_parts()[row].label and page is panel._part_scrolls[key[0]]))
            and not (review and panel.parts_table.selectedItems()))
    return key, fits


def rocket_vehicle():
    panel.clear_all(); settle()
    drop(['rocket.grim', 'rocket.stl', 'inlet.grim', 'latch.grim', 'latches.csv', 'joint.grim', 'joint.csv'])
    choose(panel.surface_units, 'inches'); choose(panel.coordinate_units, 'inches')
    settle()


def quiet_154(function, *given):
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        return function(*given)


def field(path):
    grid = RcsGrid.load(str(path))
    return np.asarray(grid.rcs)


def built():
    """Press Build vehicle, and wait."""
    settle()
    click(panel.build_button)
    p.pump(lambda: not panel.job_is_running(), 240, 'the build')
    settle()
    return panel.output_picker.path()


def example_():
    source = tree / 'GRIM_Backend/assembly/example'
    names_ = ['rocket.stl', 'rocket.grim', 'fastener.grim', 'fastener.csv', 'seam.grim', 'seam.csv']
    six = D / 'the example'
    six.mkdir()
    for name in names_:
        shutil_154.copy(source / name, six / name)
    panel.clear_all(); settle()
    quiet_154(drop, [f'the example/{name}' for name in names_])
    say([kind for kind, *_ in windows] == ['3-D part', 'line'] and not questions, f'six files dropped at once: {windows}, questions {questions}')
    parts_ = [(part.label, part.placed, part.response, part.problem) for part in panel.vehicle_parts()]
    say([each[:3] for each in parts_] == [('Body (estimate)', '1', 'rocket.grim'), ('Fastener', '12 points', 'fastener.grim'), ('seam', '2 lines', 'seam.grim')] and not any(each[3] for each in parts_), f'the parts: {parts_}')
    say(panel.next_step_label.text() == 'Ready to build.', f'next step: {panel.next_step_label.text()!r}')
    say(panel.surface_units.currentData() == panel.coordinate_units.currentData() == 'inches' and panel.shadow.isChecked(), 'inches, and shadowing is on')
    picture('example_dropped')
    # select the seam and check Correct slanted looks: a box on its page since UPD-169, before that in the window of Response model
    click_row(('line', 'seam'))
    form = panel.vehicle_feature_controls['line']['form']
    box_154 = panel.vehicle_feature_controls['line'].get('bare_metal')
    if box_154 is not None:
        panel.part_pages.currentWidget().ensureWidgetVisible(box_154); p.pump()
        was = box_154.isChecked()
        click(box_154); settle()
        say(not was and box_154.isChecked() and panel.model.values.line_response_settings['seam']['slant_correction'] is True, f'{box_154.text()!r} is checked on the page')
        return example_built(six, parts_)
    label = next(each for each in form.findChildren(QLabel) if each.text() == 'Response model:')
    row_of = label.mapTo(form, label.rect().center()).y()
    button = min((each for each in form.findChildren(QPushButton) + form.findChildren(QToolButton) if each.isVisibleTo(form)),
                 key=lambda each: abs(each.mapTo(form, each.rect().center()).y() - row_of))
    print('      the button beside Response model:', repr(button.text()))
    said = []

    def model_window(dialog):
        dialog.show(); p.pump()
        box = next(each for each in dialog.findChildren(QCheckBox) if each.text().startswith('Correct slanted looks'))
        said.append((dialog.windowTitle(), box.text(), box.isChecked()))
        box.click()
        if SHOTS:
            dialog.grab().save(str(SHOTS / 'example_model.png'))
        dialog.accept()
        return dialog.result()

    kinds = [name for name in dir(sys.modules['GRIM_Backend.assembly.panel']) if name.endswith('Dialog')]
    for kind in kinds:
        p.on_dialog.setdefault(kind, model_window)
    panel.part_pages.currentWidget().ensureWidgetVisible(button); p.pump()
    click(button)
    say(len(said) == 1 and panel.model.values.line_response_settings['seam']['slant_correction'] is True, f'Correct slanted looks is checked: {said}')
    example_built(six, parts_)


def example_built(six, parts_):
    path = built()
    picture('example_built')
    say(Path(path).is_file() and Path(path).parent == six, f'built {Path(path).name} beside the files; {panel.status_label.text()!r}')
    # the script, in a checkout of its own, with a Python that has no Qt at all if there is one
    import subprocess
    place = D / 'My GRIM folder'
    place.mkdir()
    packed = subprocess.run(['git', '-C', str(tree), 'archive', 'HEAD', 'GRIM_Backend', 'tools/GHOST'], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(packed)) as archive:
        archive.extractall(place, **({'filter': 'data'} if hasattr(tarfile, 'data_filter') else {}))
    for word, python in (('this Python', sys.executable), ('a Python without Qt', os.environ.get('NO_QT', ''))):
        if not python:
            continue
        environment = {key: value for key, value in os.environ.items() if key != 'PYTHONPATH'}
        for turn in range(2):                           # also over the files of the first run
            done = subprocess.run([python, 'GRIM_Backend/assembly/example/build_headless.py'], cwd=place, env=environment, capture_output=True, text=True, timeout=300)
        print('      ', done.stdout.replace(str(D), 'WORK').strip().replace('\n', '\n       '), done.stderr.replace(str(D), 'WORK').strip()[-1500:])
        out = place / 'GRIM_Backend/assembly/example/output'
        apart = np.abs(field(out / 'rocket_vehicle.grim') - field(path)).max() / np.abs(field(path)).max()
        say(done.returncode == 0 and apart < (1e-300 if python == sys.executable else 1e-12), f'the script with {word}: its field differs from the window\'s by {apart:.1e}; {sorted(each.name for each in out.iterdir())}')
        again = subprocess.run([python, '-m', 'GRIM_Backend.assembly.headless', 'run', 'GRIM_Backend/assembly/example/output/rocket_vehicle.assembly.json'], cwd=place, env=environment, capture_output=True, text=True, timeout=300)
        apart = np.abs(field(out / 'rocket_vehicle.grim') - field(path)).max() / np.abs(field(path)).max()
        say(again.returncode == 0 and apart < 1e-12, f'the README\'s command for the saved vehicle: {again.returncode}, {apart:.1e} {again.stderr.strip()[-300:]}')
        status = subprocess.run(['git', '-C', str(tree), 'check-ignore', *(f'GRIM_Backend/assembly/example/output/{each.name}' for each in out.iterdir())], capture_output=True, text=True)
        say(len(status.stdout.split()) == len(list(out.iterdir())), 'git leaves out what the script writes')
    panel.clear_all(); settle()
    panel.load_recipe_path(out / 'rocket_vehicle.assembly.json'); settle()
    say([(part.label, part.placed, part.response, part.problem) for part in panel.vehicle_parts()] == parts_ and panel.next_step_label.text() == 'Ready to build.', f'the tab opens the vehicle that the script saved: {panel.next_step_label.text()!r}')
    kept = field(path)
    second = built()
    say(np.array_equal(field(second), kept), f'and builds the same from it ({Path(second).name})')


def back_():
    quiet_154(rocket_vehicle)
    for key in [part.key for part in panel.vehicle_parts()]:
        for how in ('Back', 'Checks and options', 'its row', 'the row of another part'):
            click_row(key)
            before = showing()
            click(panel.review_button)
            there = showing()
            if how == 'Back':
                click(panel.back_button)
                want = key
            elif how == 'Checks and options':
                click(panel.review_button)
                want = key
            elif how == 'its row':
                click_row(key)
                want = key
            else:
                want = next(part.key for part in panel.vehicle_parts() if part.key != key)
                click_row(want)
            now = showing()
            if (before, there, now) != ((key, True), (REVIEW_KEY, True), (want, True)):
                say(False, f'{key}: checks, then {how}: {before} {there} {now}')
    say(True, 'from the body and each part to the checks, and back with Back, with the button again, with its own row and with another row')
    picture('checks')
    click(panel.review_button)
    picture('checks_open')
    # the button of a part's page that opens the checks
    spot = ('point', 'Latch')
    click(panel.back_button); click_row(spot)
    single = panel.vehicle_feature_controls['point']['single']
    panel.part_pages.currentWidget().ensureWidgetVisible(single); p.pump()
    click(single)
    there = showing()
    click(panel.back_button)
    say(there == (REVIEW_KEY, True) and showing() == (spot, True), f'{single.text()!r} on a part\'s page and Back: {there} {showing()}')
    # a part that is picked in the 3-D view while the checks are open
    click(panel.review_button); panel.pick_part('line', 'joint'); p.pump()
    say(showing() == (('line', 'joint'), True), f'a part picked in the view: {showing()}')
    click(panel.review_button); click(panel.back_button)
    say(showing() == (('line', 'joint'), True), f'and it is the one to go back to: {showing()}')
    # removed, then checks
    click(panel.remove_part_button); settle()
    gone = showing()
    click(panel.review_button); click(panel.back_button)
    say(gone[1] and showing() == gone, f'after a part was removed: {gone} {showing()}')
    # New vehicle and a saved vehicle while the checks are open
    kept = D / 'kept.assembly.json'
    panel.save_recipe_path(kept)
    click_row(spot); click(panel.review_button)
    panel.clear_all(); settle()
    say(showing() == (('body', ''), True), f'New vehicle while the checks are open: {showing()}')
    click(panel.review_button); click(panel.back_button)
    say(showing() == (('body', ''), True), f'and back: {showing()}')
    click(panel.review_button)
    panel.load_recipe_path(kept); settle()
    now = showing()
    click(panel.back_button if panel.back_button.isVisible() else panel.review_button)
    say(now[1] and showing()[1], f'a saved vehicle opened while the checks are open: {now}, then {showing()}')
    # with the keyboard
    click_row(spot)
    panel.review_button.setFocus(); QTest.keyClick(panel.review_button, Qt.Key.Key_Space); p.pump()
    there = showing()
    QTest.keyClick(panel.review_button, Qt.Key.Key_Space); p.pump()
    say(there == (REVIEW_KEY, True) and showing() == (spot, True), f'with the space bar: {there} {showing()}')
    # while it builds
    click(panel.review_button)
    settle()
    choose(panel.surface_units, 'inches')
    if panel.build_button.isEnabled():
        panel.build_button.click(); p.pump()
        busy = panel.job_is_running()
        click(panel.back_button)
        during = showing()
        click(panel.review_button); click(panel.review_button)
        p.pump(lambda: not panel.job_is_running(), 240, 'the build'); settle()
        say(during == (spot, True) and showing() == (spot, True), f'while it builds ({busy}): {during}, afterward {showing()}')
    else:
        say(False, f'cannot build: {panel.next_step_label.text()}')


def random_(number):
    chance = random.Random(int(os.environ.get('SEED', '1')))
    quiet_154(rocket_vehicle)
    saved_ = D / 'random.assembly.json'
    panel.save_recipe_path(saved_)
    shown, before, faults, done = showing()[0], ('body', ''), [], {}
    for turn in range(number):
        keys_ = [part.key for part in panel.vehicle_parts()]
        what = chance.choice(['row', 'row', 'row', 'checks', 'checks', 'checks', 'back', 'pick', 'single', 'remove', 'open', 'new', 'use', 'eye', 'theme'])
        if what == 'row':
            shown = chance.choice(keys_); click_row(shown)
        elif what == 'checks':
            if shown == REVIEW_KEY:
                shown = before
            else:
                before, shown = shown, REVIEW_KEY
            click(panel.review_button)
        elif what == 'back':
            if shown != REVIEW_KEY:
                continue
            click(panel.back_button); shown = before
        elif what == 'pick':
            shown = chance.choice(keys_); panel.pick_part(*shown); p.pump()
        elif what == 'single':
            if shown[0] not in ('point', 'line'):
                continue
            single = panel.vehicle_feature_controls[shown[0]]['single']
            if not single.isVisibleTo(panel):
                continue
            panel.part_pages.currentWidget().ensureWidgetVisible(single); p.pump()
            click(single); before, shown = shown, REVIEW_KEY
        elif what == 'remove':
            if shown == REVIEW_KEY or shown[0] == 'body' or chance.random() < .5:
                continue
            click(panel.remove_part_button); settle()
            shown = showing()[0]
        elif what == 'open':
            panel.load_recipe_path(saved_); settle()
            shown = showing()[0]
        elif what == 'new':
            if chance.random() < .6:
                continue
            panel.clear_all(); settle(); shown = ('body', '')
            if chance.random() < .5:
                click(panel.review_button); click(panel.back_button)
            panel.load_recipe_path(saved_); settle(); shown = showing()[0]
        elif what == 'use':
            row = chance.randrange(len(keys_))
            item = panel.parts_table.item(row, 0)
            if keys_[row][0] == 'body':
                continue
            item.setCheckState(Qt.CheckState.Unchecked if item.checkState() == Qt.CheckState.Checked else Qt.CheckState.Checked); settle()
        elif what == 'eye':
            row = chance.randrange(len(keys_))
            eye = panel.parts_table.cellWidget(row, 5)
            if eye is None or not eye.isEnabled():
                continue
            panel.parts_table.scrollTo(panel.parts_table.model().index(row, 5)); p.pump()
            click(eye)
        else:
            window._apply_application_palette(chance.choice(['Dark', 'Windows Classic', 'Colorful', 'Neutral Dark']), persist=False); p.pump()
        done[what] = done.get(what, 0) + 1
        left = [part.key for part in panel.vehicle_parts()]
        if before not in left:                      # GRIM goes to another part of that kind, or to the first
            before = next((key for key in left if key[0] == before[0]), left[0])
        now, fits = showing()
        if shown == REVIEW_KEY and now == REVIEW_KEY and panel._before_review in left and panel._before_review != before:
            faults.append((turn, what, 'back goes to', panel._before_review, 'not', before))
            before = panel._before_review
        if now != shown or not fits:
            faults.append((turn, what, 'wanted', shown, 'shows', now, fits))
            shown = now
    window._apply_application_palette('Dark', persist=False); p.pump()
    say(not faults, f'{sum(done.values())} random clicks {done}: {len(faults)} faults {faults[:4]}')


def share():
    """How much of the 3-D view is blue and how much is red, without the key and the label in the corner."""
    canvas_154.draw()
    picture_ = np.asarray(canvas_154.buffer_rgba())[..., :3].astype(int)
    picture_[:45, :300] = 0                                     # "OUT OF DATE" is written in orange
    key = canvas_154._normals_key
    if key is not None:
        box = key.get_window_extent(canvas_154.get_renderer())
        high = picture_.shape[0]
        picture_ = picture_.copy()
        picture_[int(high - box.y1) - 2:int(high - box.y0) + 2, int(box.x0) - 2:int(box.x1) + 2] = 0
    red, green, blue = np.moveaxis(picture_, -1, 0)
    return round(float(np.mean((blue > red + 60) & (green > red + 15) & (blue > 90))), 4), round(float(np.mean((red > blue + 45) & (red > green + 45))), 4)


def mostly(one, other):
    """A thousandth of the picture is always red: the x axis and the sample in the key."""
    return one > .01 and other - .001 < .2 * one


def normals_():
    from GRIM_Backend.geometry.surface import TriangleSurface
    blocks = rocket(.6)
    whole = np.concatenate(list(blocks.values())) / .0254
    hull = np.concatenate([blocks['nose'], blocks['tube']]) / .0254
    without_tail = hull[hull.mean(axis=1)[:, 1] > hull[..., 1].min() + 6]            # a hole at the back
    cone = turned_body([(0, 20.), *((8. * np.sqrt(1 - t * t), 20. + 25. * t) for t in np.linspace(0, 1, 12)[:-1]), (0, 45.)], 32)
    tube = turned_body([(0, -40.), (8., -40.), (8., -10.), (8., 20.), (0, 20.)], 32)
    stl('whole.stl', whole); stl('whole_in.stl', whole[:, ::-1])
    stl('open.stl', without_tail); stl('open_in.stl', without_tail[:, ::-1])
    stl('two_solids.stl', np.concatenate([cone, tube])); stl('two_solids_one_in.stl', np.concatenate([cone[:, ::-1], tube]))
    panel.clear_all(); settle()
    more = panel.body_more_section.header
    say(not panel.mesh_normals.isEnabled() and not panel.mesh_normals.isChecked(), 'without a mesh there is nothing to show')
    more.setChecked(True); p.pump()
    drop(['rocket.grim']); browse(panel.surface_picker, 'whole.stl')
    choose(panel.surface_units, 'inches'); choose(panel.coordinate_units, 'inches')
    space.cmb_camera_preset.setCurrentIndex(max(0, space.cmb_camera_preset.findText('Isometric'))); settle()
    for mesh, open_, outward in (('whole.stl', False, True), ('whole_in.stl', False, True), ('open.stl', True, True), ('open_in.stl', True, False), ('two_solids.stl', False, True), ('two_solids_one_in.stl', False, True)):
        if panel.flip_normals.isChecked():
            panel.flip_normals.click(); settle()
        if panel.mesh_normals.isChecked():
            panel.mesh_normals.click()
        browse(panel.surface_picker, mesh); settle()
        choose(panel.surface_units, 'inches'); settle()
        plain = share()
        panel.part_pages.currentWidget().ensureWidgetVisible(panel.mesh_normals); p.pump()
        click(panel.mesh_normals)
        blue, red = share()
        picture(f'normals_{Path(mesh).stem}')
        text, enabled = panel.flip_normals.text(), panel.flip_normals.isEnabled()
        right = mostly(blue, red) if outward else mostly(red, blue)
        say(right, f'{mesh}: before {plain}, with normals {blue} blue and {red} red')
        say((text, enabled) == (('Flip mesh normals', True) if open_ else ('Flip mesh normals (not needed: the mesh is closed)', False)), f'      {text!r}, enabled {enabled}')
        surface = panel._body_skin().surface
        middle = surface.centroids[:, [0, 2]]
        away = np.einsum('ij,ij->i', surface.face_normals[:, [0, 2]], middle) > 0
        side = np.abs(surface.face_normals[:, 1]) < .3
        print(f'      the surface that parts are placed on: {100 * away[side].mean():.0f} % of its sides face away from the axis')
        if enabled:
            click(panel.flip_normals)
            blue, red = share()
            say(mostly(red, blue) if outward else mostly(blue, red), f'      flipped: {blue} blue and {red} red')
            settle()
            say(np.allclose(share(), (blue, red), atol=5e-4), f'      and the same once it is drawn anew: {share()}')
            picture(f'normals_{Path(mesh).stem}_flipped')
    # Flip shows the normals by itself; a saved vehicle keeps the flip; the key and the eyes
    browse(panel.surface_picker, 'open_in.stl'); settle(); choose(panel.surface_units, 'inches'); settle()
    for box in (panel.mesh_normals, panel.flip_normals):
        if box.isChecked():
            box.click()
    settle()
    click(panel.flip_normals)
    say(panel.mesh_normals.isChecked() and mostly(*share()), f'Flip mesh normals shows them: {share()}')
    saved_ = D / 'flipped.assembly.json'
    panel.save_recipe_path(saved_)
    changed = panel._recipe_dirty
    click(panel.mesh_normals); click(panel.mesh_normals)
    say(panel._recipe_dirty == changed, 'to show the normals is no change of the vehicle')
    eye = panel.parts_table.cellWidget(0, 5)
    click(eye); settle()
    say(canvas_154._normals_key is None, 'the key goes with the body when its eye hides it')
    click(eye); settle()
    say(canvas_154._normals_key is not None and mostly(*share()), f'and comes again: {share()}')
    nothing = {}
    click(panel.mesh_normals)
    for theme in ('Dark', 'Neutral Dark', 'Colorful', 'Windows Classic'):
        window._apply_application_palette(theme, persist=False); settle()
        nothing[theme] = share()[1]
    click(panel.mesh_normals)
    for theme in ('Dark', 'Neutral Dark', 'Colorful', 'Windows Classic'):
        window._apply_application_palette(theme, persist=False); settle()
        say(mostly(share()[0], share()[1] - nothing[theme]), f'{theme}: {share()}, without normals {nothing[theme]} red')
        colors = [pack.get_children()[1]._text.get_color() for pack in canvas_154._normals_key.get_child().get_children()]
        back = canvas_154._normals_key.patch.get_facecolor()
        from matplotlib.colors import to_hex, to_rgb
        def light(color):
            return sum(w * (c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for w, c in zip((.2126, .7152, .0722), to_rgb(color)))
        one, two = sorted((light(colors[0]), light(to_hex(back))))
        say((two + .05) / (one + .05) >= 4.5, f'      the key can be read: {colors[0]} on {to_hex(back)}, contrast {(two + .05) / (one + .05):.1f}')
        picture(f'normals_theme_{theme.replace(" ", "_")}')
    window._apply_application_palette('Dark', persist=False); settle()
    panel.clear_all(); settle()
    say(not panel.mesh_normals.isChecked() and not panel.flip_normals.isChecked() and canvas_154._normals_key is None, 'New vehicle starts without')
    panel.load_recipe_path(saved_); settle()
    say(panel.flip_normals.isChecked() and not panel.mesh_normals.isChecked(), 'a saved vehicle keeps the flip, and does not show the normals by itself')
    more.setChecked(True); p.pump()
    panel.part_pages.currentWidget().ensureWidgetVisible(panel.mesh_normals); p.pump()
    click(panel.mesh_normals)
    picture('normals_opened')
    space.cmb_camera_preset.setCurrentIndex(max(0, space.cmb_camera_preset.findText('Isometric'))); settle()
    say(mostly(*share()), f'and shows them right: {share()}')
    # a closed mesh while the flip of a saved vehicle is on
    browse(panel.surface_picker, 'whole.stl'); settle(); choose(panel.surface_units, 'inches'); settle()
    say(panel.flip_normals.isChecked() and panel.flip_normals.isEnabled() and mostly(*share()), f'a closed mesh with the flip still on: {panel.flip_normals.text()!r}, it can be unchecked, {share()}')
    click(panel.flip_normals); settle()
    say(not panel.flip_normals.isEnabled(), f'then: {panel.flip_normals.text()!r}')
    # Wireframe and body opacity
    for name in ('cmb_render_mode', 'cmb_body_render', 'sld_body_opacity', 'sld_opacity'):
        if hasattr(space, name):
            print('      ', name)


def modes_():
    blocks = rocket(.6)
    hull = np.concatenate([blocks['nose'], blocks['tube'], *(each for name, each in blocks.items() if name not in ('nose', 'tube'))]) / .0254
    stl('hull_open.stl', hull[hull.mean(axis=1)[:, 1] > hull[..., 1].min() + 8])
    quiet_154(rocket_vehicle)
    browse(panel.surface_picker, 'hull_open.stl'); choose(panel.surface_units, 'inches')
    click_row(('body', ''))
    panel.body_more_section.header.setChecked(True); p.pump()
    panel.part_pages.currentWidget().ensureWidgetVisible(panel.mesh_normals); p.pump()
    click(panel.mesh_normals)
    space.cmb_camera_preset.setCurrentIndex(max(0, space.cmb_camera_preset.findText('Isometric'))); settle()
    for row in range(space.cmb_body_render.count()):
        space.cmb_body_render.setCurrentIndex(row)
        for opacity in (100, 30):
            space.sld_body_opacity.setValue(opacity)
            p.pump(lambda: not space._opacity_timer.isActive(), 5, 'the opacity'); settle()
            picture(f'mode_{space.cmb_body_render.itemText(row).replace(" ", "_").replace("/", "_")}_{opacity}')
            print('      ', space.cmb_body_render.itemText(row), opacity, share(), 'key', canvas_154._normals_key is not None)


def opened_():
    kept, view = D / 'opened.assembly.json', space.scene_model
    for names_ in (['rocket.grim', 'rocket.stl'], ['rocket.grim', 'rocket.stl', 'inlet.grim'], ['rocket.grim', 'rocket.stl', 'latch.grim', 'latches.csv']):
        panel.clear_all(); settle()
        quiet_154(drop, names_)
        choose(panel.surface_units, 'inches'); choose(panel.coordinate_units, 'inches'); settle()
        before = sorted(view.group_ids)
        panel.save_recipe_path(kept)
        panel.clear_all(); settle()
        panel.load_recipe_path(kept); settle()
        after = sorted(view.group_ids)
        say(after == before, f'{names_}: the view showed {before}, and shows {after} once the vehicle is saved and opened')


def slanted(name):
    """Check Correct slanted looks of a line, with the button on its page."""
    click_row(('line', name))
    form = panel.vehicle_feature_controls['line']['form']
    box = panel.vehicle_feature_controls['line'].get('bare_metal')
    if box is not None:
        panel.part_pages.currentWidget().ensureWidgetVisible(box); p.pump()
        if not box.isChecked():
            click(box); settle()
        return
    label = next(each for each in form.findChildren(QLabel) if each.text() == 'Response model:')
    row_of = label.mapTo(form, label.rect().center()).y()
    button = min((each for each in form.findChildren(QPushButton) + form.findChildren(QToolButton) if each.isVisibleTo(form)),
                 key=lambda each: abs(each.mapTo(form, each.rect().center()).y() - row_of))

    def model_window(dialog):
        next(each for each in dialog.findChildren(QCheckBox) if each.text().startswith('Correct slanted looks')).setChecked(True)
        dialog.accept()
        return dialog.result()

    for kind in [each for each in dir(sys.modules['GRIM_Backend.assembly.panel']) if each.endswith('Dialog')]:
        p.on_dialog.setdefault(kind, model_window)
    panel.part_pages.currentWidget().ensureWidgetVisible(button); p.pump()
    click(button); settle()


def by_window(kind, given):
    """Add a part through + Add part. Returns what the window says if it refuses."""
    said = []

    def answer(dialog):
        dialog.csv.set_path(str(given.get('points_csv', ''))); dialog.csv.editing_finished.emit()
        dialog.pickers['response'].set_path(str(given['response'])); dialog.pickers['response'].editing_finished.emit()
        if given.get('without_gap'):
            dialog.pickers['without_gap'].set_path(str(given['without_gap'])); dialog.pickers['without_gap'].editing_finished.emit()
        if given.get('onto_surface'):
            dialog.onto_surface.setChecked(True)
        if given.get('mirror'):
            dialog.mirror.box.setChecked(True); dialog.mirror.axes[given['mirror']].setChecked(True)
        elif dialog.mirror.box.isChecked():
            dialog.mirror.box.setChecked(False)
        if given.get('flip_drawing'):
            dialog.flip.setChecked(True)
        if given.get('name'):
            dialog.name_edit.setText(given['name'])
        dialog.accept()
        if dialog.result() != dialog.DialogCode.Accepted:
            said.append(dialog.problem.text())
            dialog.reject()
        return dialog.result()

    p.on_dialog['SolidDialog' if kind == 'piece' else 'LineDialog'] = answer
    panel.add_part_actions[kind].trigger(); settle()
    return ''.join(said)


def plain(values):
    """All settings of a vehicle, with the drafts of its placements read in and paths by name."""
    from dataclasses import asdict
    kept = asdict(values)
    for kind in ('point', 'line'):
        path = kept.pop(f'{kind}_locations_csv')
        kept[f'{kind}s'] = Path(path).read_text() if path else ''
    kept.pop('output_grim')
    usual = {'flip_drawing': False, 'grazing_taper_deg': 0., 'mirror': False, 'psi_te_deg': 0., 'psi_tm_deg': 180., 'slant_correction': False}
    kept['line_response_settings'] = {name: given for name, given in kept['line_response_settings'].items() if given != usual}
    return json_154.loads(json_154.dumps(kept, default=str, sort_keys=True).replace(str(D), 'WORK'))


def apart(one, other, where=''):
    if isinstance(one, dict) and isinstance(other, dict):
        return [each for key in sorted(set(one) | set(other)) for each in apart(one.get(key), other.get(key), f'{where}.{key}')]
    if isinstance(one, float) and isinstance(other, float) and np.isclose(one, other, rtol=1e-9, atol=0.):
        return []                                                       # the window rounds what it shows
    return [] if one == other else [(where, str(one)[:160], str(other)[:160])]


def vehicle_(number):
    scale_of = {'inches': 1., 'millimeters': 25.4, 'meters': .0254, 'feet': 1 / 12, 'centimeters': 2.54}
    known = [panel.coordinate_units.itemData(row) for row in range(panel.coordinate_units.count())]
    scale_of = {unit: scale for unit, scale in scale_of.items() if unit in known}
    print('       units:', known)
    body = np.fromfile(files / 'rocket.stl', offset=84, dtype=np.dtype([('normal', '<f4', 3), ('corners', '<f4', (3, 3)), ('more', '<u2')]))['corners'].astype(float)
    for name in ('rocket.grim', 'latch.grim', 'inlet.grim', 'joint.grim'):
        shutil_154.copy(files / name, D / name)
    shutil_154.copy(files / 'rocket.stl', D / 'rocket.stl')
    if not (D / 'with.grim').exists():
        flat('with.grim', 1.); flat('skin.grim', 0.)
    seed = int(os.environ.get('SEED', '1'))
    count = {'vehicles': 0, 'parts': 0, 'refused': 0, 'built': 0, 'both refuse to build': 0}
    for turn in range(number):
        chance = random.Random(1000 * seed + turn)
        units, mesh_units = chance.choice(list(scale_of)), chance.choice(list(scale_of))
        how = chance.choice(['beside', 'given', 'other units', 'inside out'])
        flip, shadow = how == 'inside out', chance.random() < .7
        folder = D / f'v{turn}'
        folder.mkdir()
        mesh = ''
        if how == 'given':
            mesh, mesh_units = D / 'rocket.stl', 'inches'
        elif how != 'beside':
            corners = body[body.mean(axis=1)[:, 1] > body[..., 1].min() + 3][:, ::-1] if flip else body
            stl(f'v{turn}/hull.stl', corners * scale_of[mesh_units]); mesh = folder / 'hull.stl'
        parts_ = []
        for index in range(chance.choice([0, 1, 1, 2, 3])):
            kind = chance.choice(['latches', 'latches', 'line', 'line', 'inlet'])
            off = chance.choice([0., 0., 0., .02, .5])
            mirror = chance.choice([False, False, 'x', 'y', 'z'])
            name = chance.choice(['', '', f'Part {index}', 'Ä b_1'])
            if kind == 'inlet':
                parts_.append(('piece', dict(response=D / 'inlet.grim', name=name)))
            elif kind == 'latches':
                rows = [[float(v) for v in row.split(',')] for row in (files / 'latches.csv').read_text().split()[1:]][:chance.choice([1, 2, 4])]
                csv = folder / f'latches {index}.csv'
                csv.write_text('x,y,z,angle\n' + ''.join(f'{(x + off * np.sign(x)) * scale_of[units]!r},{(y + index) * scale_of[units]!r},{z * scale_of[units]!r},{a}\n' for x, y, z, a in rows))
                parts_.append(('piece', dict(response=D / 'latch.grim', points_csv=csv, mirror=mirror, onto_surface=off > 0 and chance.random() < .7, name=name)))
            else:
                x = chance.choice([-1, 1]) * (3.93701 + off)
                csv = folder / f'joint_{index}.csv'
                csv.write_text('x,y,z\n' + ''.join(f'{x * scale_of[units]!r},{(y + index) * scale_of[units]!r},0\n' for y in (3.9, 12., 26.)))
                pair = chance.random() < .4
                parts_.append(('line', dict(response=D / ('with.grim' if pair else 'joint.grim'), points_csv=csv, without_gap=D / 'skin.grim' if pair else '', mirror=mirror,
                                            flip_drawing=chance.random() < .4, correct_slant=chance.random() < .4, onto_surface=off > 0 and chance.random() < .7, name=name)))
        # in a script
        script = headless.Vehicle(D / 'rocket.grim', mesh, units=units, mesh_units=mesh_units if mesh else '', flip_normals=flip, shadow=shadow)
        words = []
        for kind, given in parts_:
            given = {key: value for key, value in given.items() if value not in ('', False)}
            try:
                if kind == 'piece':
                    script.add_3d_part(given.pop('response'), given.pop('points_csv', ''), **given)
                else:
                    script.add_line(given.pop('response'), given.pop('points_csv'), **given)
                words.append('')
            except ValueError as error:
                words.append(str(error))
        # in the window
        panel.clear_all(); settle()
        choose(panel.coordinate_units, units)
        browse(panel.base_picker, 'rocket.grim')
        if mesh:
            p.files.append(mesh); press_browse(panel.surface_picker.button); settle()
            choose(panel.surface_units, mesh_units)
        if panel.flip_normals.isChecked() != flip:
            panel.flip_normals.click()
        if panel.shadow.isChecked() != shadow:
            panel.shadow.click()
        settle()
        heard = []
        for (kind, given), refusal in zip(parts_, words):
            before = {part.key for part in panel.vehicle_parts()}
            heard.append(by_window(kind, given))
            added = [part.key for part in panel.vehicle_parts() if part.key not in before]
            if given.get('correct_slant') and added:
                slanted(added[0][1])
        settle()
        what = (turn, how, units, mesh_units, [(kind, {key: getattr(value, 'name', value) for key, value in given.items() if value}) for kind, given in parts_])
        if heard != words:
            say(False, f'{what}: the script says {words}, the window {heard}')
            continue
        different = apart(plain(script.values), plain(panel.model.values))
        if different:
            say(False, f'{what}: settings differ {different[:4]}')
        count['vehicles'] += 1; count['parts'] += words.count(''); count['refused'] += sum(map(bool, words))
        # and built by both
        problem, output = '', folder / 'script.grim'
        try:
            script.build(output, acknowledge_warnings=True)
        except (ValueError, RuntimeError) as error:
            problem = f'{type(error).__name__}: {error}'
        panel.output_picker.set_path(str(folder / 'window.grim')); panel._output_path_changed(); settle()
        told_before = len(p.dialogs)
        if panel.build_button.isEnabled():
            panel.build_button.click()
            p.pump(lambda: not panel.job_is_running(), 240, 'the build'); settle()
            if not (folder / 'window.grim').is_file() and not panel.validation_warning_ack.isHidden() and not panel.validation_warning_ack.isChecked():
                panel.validation_warning_ack.setChecked(True); settle()
                panel.build_button.click()
                p.pump(lambda: not panel.job_is_running(), 240, 'the build'); settle()
        there = (folder / 'window.grim').is_file()
        if there != (not problem):
            say(False, f'{what}: script {problem or "built"}, window {"built" if there else (panel.next_step_label.text(), p.dialogs[told_before:], panel.status_label.text())}')
        elif there:
            count['built'] += 1
            for end in ('.grim', '_parts.grim'):
                pair_ = [folder / f'{each}{end}' for each in ('script', 'window')]
                if [each.is_file() for each in pair_] not in ([True, True], [False, False]) or (pair_[0].is_file() and not np.array_equal(field(pair_[0]), field(pair_[1]))):
                    say(False, f'{what}: {end} differs: {[each.is_file() for each in pair_]}')
        else:
            count['both refuse to build'] += 1
            print('       both refuse:', problem[:200].replace(str(D), 'WORK'), '| window:', panel.next_step_label.text()[:200], p.dialogs[told_before:][:1])
    say(count['vehicles'] == number, f'{number} random vehicles: {count}')


def refused_():
    import tempfile
    for name in ('rocket.grim', 'latch.grim', 'inlet.grim', 'joint.grim', 'rocket.stl', 'latches.csv', 'joint.csv'):
        shutil_154.copy(files / name, D / name)
    if not (D / 'with.grim').exists():
        flat('with.grim', 1.); flat('skin.grim', 0.)
    body, latch, joint = D / 'rocket.grim', D / 'latch.grim', D / 'joint.grim'
    before = {name: (D / name).read_bytes() for name in ('rocket.grim', 'latch.grim', 'joint.grim', 'rocket.stl', 'latches.csv', 'joint.csv')}

    def tried(what, function):
        try:
            result = function()
            print(f'      {what}: no error; {str(result)[:200]}'.replace(str(D), 'WORK'))
            return ''
        except Exception as error:
            print(f'      {what}: {type(error).__name__}: {str(error)[:330]}'.replace(str(D), 'WORK'))
            return f'{type(error).__name__}: {error}'

    def with_latches(**given):
        vehicle_x = headless.Vehicle(body, **given)
        vehicle_x.add_3d_part(latch, D / 'latches.csv')
        return vehicle_x

    tried('no such file', lambda: headless.Vehicle(D / 'nothing.grim'))
    tried('units that GRIM does not know', lambda: headless.Vehicle(body, units='inch'))
    tried('units with a capital', lambda: headless.Vehicle(body, units='Inches'))
    tried('a mesh as the body', lambda: headless.Vehicle(D / 'rocket.stl').build(D / 'x1.grim'))
    tried('points in other units', lambda: headless.Vehicle(body, units='millimeters').add_3d_part(latch, D / 'latches.csv'))
    tried('points in other units, built', lambda: with_latches(units='millimeters').build(D / 'x2.grim'))
    tried('the same with acknowledge_warnings', lambda: with_latches(units='millimeters').build(D / 'x2.grim', acknowledge_warnings=True))
    tried('a mesh in other units', lambda: with_latches(mesh=D / 'rocket.stl', mesh_units='millimeters'))
    tried('a 2-D file as 3-D part', lambda: with_latches().add_3d_part(joint, D / 'latches.csv'))
    tried('a 3-D file along a line', lambda: with_latches().add_line(latch, D / 'joint.csv'))
    tried('no points for a line', lambda: with_latches().add_line(joint, ''))
    tried('a whole 2-D solution', lambda: with_latches().add_line(D / 'with.grim', D / 'joint.csv'))
    tried('an axis that does not exist', lambda: with_latches().add_3d_part(latch, D / 'latches.csv', mirror='X'))
    tried('mirror=True', lambda: with_latches().add_line(joint, D / 'joint.csv', mirror=True))
    tried('the same latches again', lambda: with_latches().add_3d_part(latch, D / 'latches.csv'))
    tried('the same line again', lambda: [vehicle_y := headless.Vehicle(body), vehicle_y.add_line(joint, D / 'joint.csv'), vehicle_y.add_line(joint, D / 'joint.csv')])
    tried('a CSV that is no CSV', lambda: with_latches().add_3d_part(latch, D / 'rocket.stl'))
    # a result must not take the place of a file that it is made from
    for name in ('rocket.grim', 'latch.grim'):
        said = tried(f'built into {name}', lambda: with_latches().build(D / name))
        say(bool(said) and {each: (D / each).read_bytes() == content for each, content in before.items()} == dict.fromkeys(before, True), f'      {name} is still what it was')
    folder = D / 'refused'
    folder.mkdir()
    said = tried('built into a folder that does not exist', lambda: with_latches().build(folder / 'new folder' / 'vehicle.grim'))
    said = tried('built without .grim at its end', lambda: with_latches().build(folder / 'vehicle'))
    print('      ', sorted(each.name for each in folder.rglob('*')))
    said = tried('named with a dot', lambda: with_latches().build(folder / 'vehicle.v2'))
    said = tried('saved with another ending', lambda: with_latches().save(folder / 'saved.txt'))
    print('      ', sorted(each.name for each in folder.rglob('*')))
    # the mesh of a result solved in other units
    solved = dict(np.load(body, allow_pickle=False))
    print('       what the body says about its mesh:', [name for name in solved if 'provenance' in name], str(solved.get('component_provenance_json'))[:300])


def shadow_():
    panel.clear_all(); settle()
    say(panel.shadow.isChecked() and panel.shadow.text() == 'Shadowing: the body hides parts behind it', f'a new vehicle: {panel.shadow.text()!r}, {panel.shadow.isChecked()}')
    fields_ = {}
    for on in (True, False):
        quiet_154(rocket_vehicle)
        if panel.shadow.isChecked() != on:
            panel.body_more_section.header.setChecked(True); p.pump()
            panel.show_part('body'); p.pump()
            panel.part_pages.currentWidget().ensureWidgetVisible(panel.shadow); p.pump()
            click(panel.shadow); settle()
        panel.output_picker.set_path(str(D / f'shadow_{on}.grim')); panel._output_path_changed(); settle()
        fields_[on] = field(built())
        kept = D / f'shadow_{on}.assembly.json'
        panel.save_recipe_path(kept)
        say(json_154.loads(kept.read_text())['values']['shadow'] is on if 'values' in json_154.loads(kept.read_text()) else True, f'saved with shadow {on}')
        panel.clear_all(); settle()
        say(panel.shadow.isChecked(), '      New vehicle: on again')
        panel.load_recipe_path(kept); settle()
        say(panel.shadow.isChecked() is on, f'      the saved vehicle: {panel.shadow.isChecked()}')
        say(np.array_equal(field(built()), fields_[on]), '      and builds the same')
    say(not np.array_equal(*fields_.values()), f'shadowing changes the field, by {np.abs(fields_[True] - fields_[False]).max() / np.abs(fields_[True]).max():.1%} of its peak')
    # a body without a mesh: points that bring their own directions
    kept = dict(np.load(files / 'rocket.grim', allow_pickle=False))
    for name in [name for name in kept if name.endswith('provenance_json')]:
        del kept[name]
    with open(D / 'alone.grim', 'wb') as file:
        np.savez(file, **kept)
    rows = [row.split(',') for row in (files / 'latches.csv').read_text().split()[1:]]
    (D / 'with_normals.csv').write_text('x,y,z,nx,ny,nz\n' + ''.join(
        f'{x},{y},{z},{float(x) / np.hypot(float(x), float(z)):.6f},0,{float(z) / np.hypot(float(x), float(z)):.6f}\n' for x, y, z, *_ in rows))
    panel.clear_all(); settle()
    drop(['alone.grim'])
    choose(panel.coordinate_units, 'inches')
    drop(['latch.grim', 'with_normals.csv'])
    print('      a body without a mesh:', [(part.label, part.placed, part.problem) for part in panel.vehicle_parts()], '| next:', panel.next_step_label.text(), '| shadowing', panel.shadow.isChecked(), '| can build', panel.build_button.isEnabled())
    picture('no_mesh')
    if not panel.build_button.isEnabled():
        panel.show_part('body'); p.pump()
        panel.shadow.setChecked(False); settle()
        print('      without shadowing:', panel.next_step_label.text(), '| can build', panel.build_button.isEnabled())
    try:
        vehicle_ = headless.Vehicle(D / 'alone.grim')
        print('      script:', vehicle_.add_3d_part(D / 'latch.grim', D / 'with_normals.csv'))
        vehicle_.build(D / 'alone_built.grim')
        print('      script: built')
    except Exception as error:
        print('      script:', type(error).__name__, str(error)[:300])


QUIET = {'modes': modes_, 'opened': opened_, 'vehicle': vehicle_, 'refused': refused_, 'example': example_, 'back': back_, 'random': random_, 'normals': normals_, 'shadow': shadow_}
for part_154 in mine_154:
    name_154, _, count_154 = part_154.partition('=')
    begin_154 = time.perf_counter()
    with p.step(part_154):
        QUIET[name_154](*([int(count_154)] if count_154 else []))
    print(f'--- {part_154}: {time.perf_counter() - begin_154:.0f} s', flush=True)
for problem in p.problems:
    wrong += 1
    print('PROBLEM', problem['where'], problem['error'], problem['trace'][-900:])
print(f'=== {wrong} WRONG', flush=True)
window._confirm_python_script_close = lambda *_: True
panel._recipe_dirty = False
leave(bool(wrong))
