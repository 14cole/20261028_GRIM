"""UPD-142: the eyes of Assembly's parts list, on a rocket with every kind of part, in the real window.

    PYTHONPATH=orchestration/checks python eyes.py CHECKOUT OUT FILES PICTURES [PART ...]        START="Windows Classic" starts GRIM in that theme

FILES is a folder that UPD-123/rocket_files.py has written.

each      each part hidden by its eye: the 3-D view is the same, dot for dot, as with the part left out of the vehicle,
          with and without arrows, whichever part is chosen. The camera, the chosen part and the vehicle stay as they are
random=N  N random actions, against a model of my own: the eyes, the header, Combine datasets, Use, mirrored parts, parts removed and added,
          the vehicle saved and opened, themes, everything under Display, dragging and zooming the view, single placements of the checks
rings     a gap around a round body, and what its eye does when the gap gets another name
colors    the eyes can be seen in every theme, on a chosen row and on the others
build     hidden parts count in the vehicle, a click during a build does no harm, and a saved vehicle does not hold it
zoom      where the view goes when parts are hidden and the vehicle is drawn again (partly printed)
unfinished  parts whose files are missing: an eye for all that is drawn, and none for the rest
"""
import os
import sys
import time
from pathlib import Path

HERE_ = Path(__file__).resolve().parent
mine_ = sys.argv[5:] or ['each', 'random=80', 'colors', 'build', 'zoom', 'rings']
__file__ = str(HERE_.parent / 'UPD-139' / 'theme_colors.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nfrom PySide6.QtWidgets import QTableWidget\nwindow.resize')[0], __file__, 'exec'), globals())
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QMouseEvent, QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from GRIM_Backend.assembly import workspace as module_
try:
    from GRIM_Backend.assembly import tree as tree_module
except ImportError:                     # UPD-143 took the window Combine datasets out.
    tree_module = None
from GRIM_Backend.po import entries
pictures.mkdir(parents=True, exist_ok=True)
window.resize(1500, 900)
table, head, listing = panel.parts_table, panel.parts_table.horizontalHeader(), space.assembly_tree_panel.tree if tree_module else None
EYE, SHOW = 5, tree_module._COLUMN_VISIBILITY if tree_module else None


def rows_of(name):
    return (files / name).read_text().split()


def shifted(name, source, dx=0., dy=0., dz=0., out=0.):
    """The same places somewhere else, in inches. ``out`` moves them away from the axis of the tube."""
    first, *rows = rows_of(source)
    moved = []
    for row in rows:
        x, y, z, *rest = row.split(',')
        x, y, z = float(x), float(y), float(z)
        away = np.hypot(x, z)
        moved.append(','.join([*(f'{v:.5f}' for v in (x * (1 + out / away) + dx, y + dy, z * (1 + out / away) + dz)), *rest]))
    (p.work / name).write_text('\n'.join([first, *moved]) + '\n')


shifted('bolts.csv', 'latches.csv', dy=-7.)
shifted('lifted.csv', 'latches.csv', dy=9., out=1.5)
(p.work / 'seam.csv').write_text('x,y,z\n' + '\n'.join(f'-3.93701,{y},0.00000' for y in ('24.00000', '2.00000', '-20.00000')) + '\n')


def add(kind, name, response, csv=None):
    def answer(dialog):
        dialog.pickers['response'].set_path(str(p.work / response))
        dialog.pickers['response'].editing_finished.emit()
        if csv:
            dialog.csv.set_path(str(p.work / csv))
            dialog.csv.editing_finished.emit()
        if hasattr(dialog, 'name_edit'):
            dialog.name_edit.setText(name)
        dialog.accept()
        return dialog.result()

    p.on_dialog['SolidDialog' if kind == 'piece' else 'LineDialog'] = answer
    panel.add_part_actions[kind].trigger()
    settle()


def vehicle(lifted=False):
    panel.clear_all()
    settle()
    browse(panel.base_picker, 'rocket.grim')
    if not panel.surface_picker.path():
        browse(panel.surface_picker, 'rocket.stl')
    choose(panel.surface_units, 'inches')
    choose(panel.coordinate_units, 'inches')
    add('piece', 'inlet', 'inlet.grim')
    add('piece', 'latch', 'latch.grim', 'latches.csv')
    add('piece', 'bolts', 'latch.grim', 'bolts.csv')
    if lifted:
        add('piece', 'lifted', 'latch.grim', 'lifted.csv')
    add('line', 'joint', 'joint.grim', 'joint.csv')
    add('line', 'seam', 'joint.grim', 'seam.csv')
    space.btn_display_options.setChecked(True)
    space.sld_orientation_scale.setValue(200)
    space.cmb_camera_preset.setCurrentIndex(max(0, space.cmb_camera_preset.findText('Isometric')))
    settle()


def keys():
    return [part.key for part in panel.vehicle_parts()]


def named(name):
    return next(key for key in keys() if (key[1] or key[0]) == name)


def to_row(row):
    """A long list scrolls."""
    table.scrollTo(table.model().index(row, EYE))
    p.pump()


def click_eye(key):
    to_row(keys().index(key))
    target = table.cellWidget(keys().index(key), EYE)
    QTest.mouseClick(target, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, target.rect().center())
    p.pump()


def click_head():
    place = QPoint(head.sectionViewportPosition(EYE) + head.sectionSize(EYE) // 2, head.height() // 2)
    QTest.mouseClick(head.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, place)
    p.pump()


def use(key, on):
    table.item(keys().index(key), 0).setCheckState(Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)
    settle()


def mask(icon):
    image = icon.pixmap(16, 16).toImage()
    return np.array([[image.pixelColor(x, y).alpha() > 100 for x in range(image.width())] for y in range(image.height())])


def drawing(shut):
    from PySide6.QtGui import QIcon
    return mask(QIcon(entries._picture(16, table.devicePixelRatioF(), lambda painter: entries._eye(painter, '#000000', shut))))


OPEN, SHUT = drawing(False), drawing(True)
assert (OPEN != SHUT).sum() > 8


def state_of(icon):
    """What an icon shows: an open eye, a shut one, or none."""
    if icon.isNull():
        return None
    found = mask(icon)
    return True if np.array_equal(found, OPEN) else False if np.array_equal(found, SHUT) else 'something else'


def eyes():
    return {key: state_of(table.cellWidget(row, EYE).icon()) for row, key in enumerate(keys())}


def shown():
    """For each part that the 3-D view has: whether it is really drawn."""
    found = {}
    for group, (kind, name, _ids) in space._part_groups.items():
        stored = canvas._artists.get(group)
        artists = stored if isinstance(stored, tuple) else (stored,)
        found[kind, name] = {bool(space.scene_model.group(group).visible),      # The skin holds only the parts that are drawn.
                             *(bool(artist.get_visible()) if hasattr(artist, 'get_visible') else group in canvas._skin._parts for artist in artists if artist is not None)}
    return {key: next(iter(value)) if len(value) == 1 else 'half' for key, value in found.items()}


def picture():
    """The 3-D view without the words in its upper left corner.

    The marks of the chosen part are drawn anew first. Otherwise they are under or over the arrows, whichever was drawn last (as in main).
    """
    canvas._draw_mark()
    canvas._request_draw()
    image = scene()
    ratio = canvas.device_pixel_ratio
    image[:int(45 * ratio), :int(330 * ratio)] = 0
    return image


def saved_view():
    return canvas._limits().copy(), canvas._box_shape, (canvas.axes.elev, canvas.axes.azim, canvas.axes.roll)


def same_view(view):
    limits, box, angles = view
    canvas._set_limits(limits)
    canvas._box_shape = box
    canvas._fill_panel()
    canvas.axes.view_init(*angles)
    canvas._request_draw()


def points_apart(one, two):
    return int((np.abs(one.astype(int) - two).max(axis=-1) > 0).sum()) if one.shape == two.shape else -1


def vehicle_text():
    """What would be saved of the vehicle."""
    path = p.work / 'state.assembly.json'
    changed = panel._recipe_dirty
    where = panel._recipe_path
    panel.save_recipe_path(path)
    panel._recipe_path, panel._recipe_dirty = where, changed
    # Each save gives the lists of points beside it new names and times.
    return re.sub(r'"mtime_ns": \d+', '"mtime_ns": 0', re.sub(r'(state_(?:point|line))_\w+\.csv', r'\1.csv', path.read_text()))


def each_():
    vehicle()
    parts = [key for key in keys() if key in shown() and key[0] != 'body']
    say(sorted(name for _kind, name in parts) == ['bolts', 'joint', 'latch', 'seam'] and eyes()[named('inlet')] is None, f'parts with an eye: {[name or kind for kind, name in shown()]}, and none for the inlet')
    canvas.fit_bounds(space.scene_model.bounds(visible_only=True), padding_fraction=.2)            # A zoomed view stays where it is.
    settle()
    view, text = saved_view(), vehicle_text()
    slowest = 0.
    for frames in False, True:
        space.chk_orientation_frames.setChecked(frames)
        for chosen in named('body'), named('latch'), named('joint'):
            panel.show_part(*chosen)
            settle()
            same_view(view)
            whole = picture()
            for key in parts:
                before = camera(), panel._selected_part, panel.next_step_label.text(), panel._recipe_dirty
                start = time.perf_counter()
                click_eye(key)
                slowest = max(slowest, time.perf_counter() - start)
                hidden = picture()
                after = camera(), panel._selected_part, panel.next_step_label.text(), panel._recipe_dirty
                look_of = (eyes()[key], shown()[key], sum(value is False for value in shown().values()))
                click_eye(key)
                again = picture()
                use(key, False)
                same_view(view)
                left_out = picture()
                none = eyes()[key]
                use(key, True)
                same_view(view)
                say(before == after and look_of == (False, False, 1) and none is None and points_apart(hidden, left_out) == 0 and points_apart(whole, again) == 0 and points_apart(whole, hidden) > 20,
                    f'{key[1]} hidden, {chosen[1] or "body"} chosen{", with arrows" if frames else ""}: {points_apart(whole, hidden)} points less, {points_apart(hidden, left_out)} differ from the vehicle without it, '
                    f'{points_apart(whole, again)} from before after a second click' + ('' if before == after else f'; {before} became {after}'))
    space.chk_orientation_frames.setChecked(False)
    say(vehicle_text() == text, f'the vehicle that would be saved is the same; the slowest click took {slowest * 1e3:.0f} ms with its drawing')
    # The body alone, and everything but the body.
    whole = picture()
    click_head()
    say(shown() == {key: key[0] == 'body' for key in shown()} and state_of(table.horizontalHeaderItem(EYE).icon()) is False, f'the header hides all parts but the body: {shown()}')
    click_head()
    say(all(shown().values()) and points_apart(picture(), whole) == 0, 'and shows them all again')
    click_eye(named('body'))
    say(shown() == {key: key[0] != 'body' for key in shown()}, 'the body hidden: the points and lines on its far side can be seen')
    window.grab().save(str(pictures / 'body hidden.png'))
    click_eye(named('body'))
    say(points_apart(picture(), whole) == 0, 'the body shown again')


def mouse(kind, place):
    """The left button over the 3-D view."""
    held = Qt.MouseButton.NoButton if kind == QEvent.Type.MouseButtonRelease else Qt.MouseButton.LeftButton
    QApplication.sendEvent(canvas, QMouseEvent(kind, QPointF(place), QPointF(canvas.mapToGlobal(place)), Qt.MouseButton.NoButton if kind == QEvent.Type.MouseMove
                                               else Qt.MouseButton.LeftButton, held, Qt.KeyboardModifier.NoModifier))
    p.pump()


def wait_for(timer):
    while timer.isActive():
        p.pump()
        time.sleep(.01)
    p.pump()


def parents(item):
    """The branches of Combine datasets whose box does not sum up the boxes below them."""
    below = [item.child(index) for index in range(item.childCount())]
    states = {each.checkState(SHOW) for each in below}
    wrong = [name for each in below for name in parents(each)]
    if below and item.checkState(SHOW) != (next(iter(states)) if len(states) == 1 else Qt.CheckState.PartiallyChecked):
        wrong.append(item.text(0))
    return wrong


def random_(number):
    seed = int(os.environ.get('SEED', 1))
    rng = np.random.default_rng(seed)
    vehicle(lifted=True)
    hidden, wrong, done = set(), 0, []
    count = dict(steps=0, hidden=0, pictures=0)
    group_of = lambda key: next(group for group, (kind, name, _ids) in space._part_groups.items() if (kind, name) == key)
    root = lambda: listing.preview_item_for_key(group_of(('body', ''))).parent()
    left_out = set()

    def now_drawn():
        return [key for key in keys() if key[0] != 'piece' and key not in left_out]

    kinds = ['eye', 'eye', 'eye', 'eye', 'head', *(['leaf', 'leaf', 'branch', 'root', 'all'] if listing else []), 'use', 'choose', 'theme', 'frames', 'look', 'units', 'remove',
             'open', 'click', 'mirror', 'detail', 'solid', 'opacity', 'shown units', 'fit', 'drag', 'wheel', 'instance']
    for step in range(number):
        kind = str(rng.choice(kinds))
        drawn = now_drawn()
        key = drawn[int(rng.integers(len(drawn)))]
        if kind == 'eye':
            click_eye(key)
            hidden ^= {key}
        elif kind == 'head':
            click_head()
            hidden = set() if hidden & set(drawn) else {each for each in drawn if each[0] != 'body'}
        elif kind == 'leaf':
            item = listing.preview_item_for_key(group_of(key))
            item.setCheckState(SHOW, Qt.CheckState.Checked if key in hidden else Qt.CheckState.Unchecked)
            hidden ^= {key}
        elif kind == 'branch':
            word = str(rng.choice(['point', 'line']))
            of_it = {each for each in drawn if each[0] == word}
            if not of_it:
                continue
            on = bool(rng.random() < .5)
            listing.preview_item_for_key(group_of(min(of_it))).parent().setCheckState(SHOW, Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)
            hidden = hidden - of_it if on else hidden | of_it
        elif kind in ('root', 'all'):
            on = bool(rng.random() < .6)
            state = Qt.CheckState.Checked if on else Qt.CheckState.Unchecked
            box = space.assembly_tree_panel.chk_show_all
            if kind == 'root':
                root().setCheckState(SHOW, state)
            else:
                box.setCheckState(state)
            hidden = hidden - set(drawn) if on else hidden | set(drawn)
        elif kind == 'use':
            parts = [each for each in keys() if each[0] in ('point', 'line')]
            key = parts[int(rng.integers(len(parts)))]
            use(key, key in left_out)
            left_out ^= {key}
        elif kind == 'choose':
            key = keys()[int(rng.integers(len(keys())))]
            table.selectRow(keys().index(key)) if rng.random() < .7 else panel.show_part('review')
        elif kind == 'theme':
            window._apply_application_palette(str(rng.choice(THEMES)), persist=False)
        elif kind == 'frames':
            space.chk_orientation_frames.setChecked(not space.chk_orientation_frames.isChecked())
        elif kind == 'look':
            box = space.cmb_camera_preset
            box.setCurrentIndex(int(rng.integers(box.count())))
        elif kind == 'units':                       # Everything is drawn again, much larger or smaller.
            now = panel.coordinate_units.currentData()
            choose(panel.coordinate_units, 'meters' if now == 'inches' else 'inches')
            choose(panel.coordinate_units, now)
        elif kind == 'remove':
            if rng.random() < .5:
                continue
            key = named('bolts')
            panel.show_part(*key)
            panel.remove_part_button.click()
            settle()
            hidden, left_out = hidden - {key}, left_out - {key}
            add('piece', 'bolts', 'latch.grim', 'bolts.csv')
        elif kind == 'open':
            if rng.random() < .5:
                continue
            path = p.work / f'random{seed}.assembly.json'
            panel.save_recipe_path(path)
            panel._load_recipe_file(str(path))
            hidden = set()
        elif kind == 'click':                       # In the 3-D view, on something that is drawn.
            box = canvas.rect()
            QTest.mouseClick(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                             QPoint(int(box.width() * rng.uniform(.3, .7)), int(box.height() * rng.uniform(.3, .7))))
        elif kind == 'mirror':                      # The copies on the other side belong to their part.
            key = named(str(rng.choice(['latch', 'seam', 'joint'])))
            panel.show_part(*key)
            choice = panel.vehicle_feature_controls[key[0]]['mirror']
            box = getattr(choice, 'box', choice)    # Before UPD-144 there was only the check box, for x.
            box.setChecked(not box.isChecked())
            if box is not choice and box.isChecked():
                settle()
                choice.axes[str(rng.choice(list('xyz')))].click()
        elif kind == 'detail':
            box = space.cmb_triangle_detail
            box.setCurrentIndex(int(rng.integers(box.count())))
        elif kind == 'solid':
            box = space.cmb_body_render
            box.setCurrentIndex(int(rng.integers(box.count())))
        elif kind == 'opacity':
            space.sld_body_opacity.setValue(int(rng.choice([30, 60, 100, 100])))
            wait_for(space._opacity_timer)          # The slider waits a moment before it draws,
        elif kind == 'shown units':
            box = space.cmb_display_units
            box.setCurrentIndex(int(rng.integers(box.count())))
        elif kind == 'fit':
            space.btn_fit_visible.click()
        elif kind in ('drag', 'wheel'):
            middle = canvas.rect().center()
            if kind == 'drag':
                angle = canvas.axes.azim
                mouse(QEvent.Type.MouseButtonPress, middle)
                for number_ in range(1, 4):
                    mouse(QEvent.Type.MouseMove, middle + QPoint(9 * number_, 5 * number_))
                if rng.random() < .5 and drawn:     # An eye by the keyboard, while the button of the mouse is down.
                    key = drawn[int(rng.integers(len(drawn)))]
                    table.cellWidget(keys().index(key), EYE).click()
                    hidden ^= {key}
                mouse(QEvent.Type.MouseButtonRelease, middle + QPoint(27, 15))
                assert canvas.axes.azim != angle, 'the view was not turned'
            else:
                QApplication.sendEvent(canvas, QWheelEvent(QPointF(middle), QPointF(canvas.mapToGlobal(middle)), QPoint(), QPoint(0, int(rng.choice([-120, 120]))),
                                                  Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False))
                wait_for(canvas._wheel_timer)       # and the wheel a moment before it draws the skin smooth again.
        elif kind == 'instance' and space._feature_instance_geometry:
            one = list(space._feature_instance_geometry)[int(rng.integers(len(space._feature_instance_geometry)))]
            space.focus_feature_instance(*one)
        settle()
        done.append(kind)
        count['steps'] += 1
        drawn, faults = now_drawn(), []
        want = {key: (key not in hidden) if key in drawn else None for key in keys()}
        if eyes() != want:
            faults.append(f'the eyes are {eyes()}')
        if shown() != {key: key not in hidden for key in drawn}:
            faults.append(f'drawn are {shown()}')
        tips = {key: table.cellWidget(row, EYE).toolTip() for row, key in enumerate(keys())}
        if any(bool(tips[key]) != (key in drawn) or tips[key].startswith('Show') != (key in drawn and key in hidden) for key in keys()):
            faults.append(f'the tooltips are {tips}')
        features = [key for key in drawn if key[0] != 'body']
        of_head = None if not (hidden & set(drawn)) and not features else not hidden & set(drawn)
        if state_of(table.horizontalHeaderItem(EYE).icon()) != of_head:
            faults.append(f'the eye of the header is {state_of(table.horizontalHeaderItem(EYE).icon())}')
        if listing:
            boxes = {key: listing.preview_item_for_key(group_of(key)).checkState(SHOW) == Qt.CheckState.Checked for key in drawn}
            if boxes != {key: key not in hidden for key in drawn}:
                faults.append(f'Combine datasets shows {boxes}')
            above = parents(root())
            if above or space.assembly_tree_panel.chk_show_all.checkState() != root().checkState(SHOW):
                faults.append(f'in Combine datasets {above} do not fit what is below them, Show All is {space.assembly_tree_panel.chk_show_all.checkState()}')
        red = 'lifted' if ('point', 'lifted') in drawn and ('point', 'lifted') not in hidden else None
        marks_ = [group for group in space.scene_model.group_ids if 'loose' in group.lower() or space.scene_model.group(group).label == 'Off the surface']
        if bool(marks_) != bool(red):
            faults.append(f'red marks: {marks_}')
        badge = canvas._stage_artist.get_text() if canvas._stage_artist.get_visible() else ''
        fine = '' if hasattr(sys.modules[type(space).__module__], '_dot_size') else 'ALL ON THE SURFACE'         # since UPD-172 only problems are told
        if badge != ('NOT ALL ON THE SURFACE' if ('point', 'lifted') in drawn else fine) and features:
            faults.append(f'the badge says {badge!r}')
        if canvas._mark_artists and panel._selected_part in hidden:
            faults.append(f'{panel._selected_part} is hidden, but its marks are drawn')
        words = canvas._feedback_artist.get_text() if canvas._feedback_artist is not None and canvas._feedback_artist.get_visible() else ''
        single = module_.FEATURE_SELECTION_GROUP_KEY in space.scene_model.group_ids         # one placement, marked by the checks
        if ('Everything is hidden' in words) != (not any(key not in hidden for key in drawn) and not single):
            faults.append(f'the view says {words!r}')
        count['hidden'] = max(count['hidden'], len(hidden))
        if step % 12 == 11 and features:
            # The same view as with the hidden parts left out, red marks and all. The mark of a single placement goes when the vehicle is drawn again.
            space._clear_instance_mark()
            view, first = saved_view(), picture()
            gone = [key for key in features if key in hidden]
            for key in gone:
                use(key, False)
            same_view(view)
            second = picture()
            for key in gone:
                use(key, True)
            same_view(view)
            third = picture()
            count['pictures'] += 1
            if points_apart(first, second) or points_apart(first, third):
                faults.append(f'{points_apart(first, second)} points differ from the vehicle without {gone}, {points_apart(first, third)} once they are used again')
                window.grab().save(str(pictures / f'wrong, seed {seed}, step {step}.png'))
                np.savez_compressed(str(pictures / f'wrong, seed {seed}, step {step}.npz'), first=first, second=second, third=third)
            if eyes() != {key: (key not in hidden) if key in drawn else None for key in keys()}:
                faults.append('not hidden anymore after Use was off and on')
        if faults:
            wrong += 1
            print(f'WRONG step {step} ({", ".join(done[-4:])}), hidden {sorted(name or kind for kind, name in hidden)}: ' + '; '.join(each[:400] for each in faults[:4]), flush=True)
    say(not wrong, f'random use, seed {seed}: {count}, {wrong} wrong')
    window.grab().save(str(pictures / f'random, seed {seed}.png'))


def rings_():
    from GRIM_Backend.tests.test_assembly_features import CAD2AXIS, RingGaps, revolved, write_stl
    make = RingGaps('round')
    make.dir = p.work
    make.round('tube.grim', RingGaps.TUBE)
    make.round('notched.grim', [*RingGaps.TUBE[:2], *RingGaps.GAP, *RingGaps.TUBE[2:]], .02)
    write_stl(p.work / 'tube.stl', revolved(RingGaps.TUBE) @ CAD2AXIS)
    panel.clear_all()
    settle()
    browse(panel.base_picker, 'tube.grim')

    def answer(dialog):
        for name, file in ('response', 'notched.grim'), ('without_gap', 'tube.grim'):
            dialog.pickers[name].set_path(str(p.work / file))
            dialog.pickers[name].editing_finished.emit()
        dialog.name_edit.setText('Joint')
        dialog.accept()
        return dialog.result()

    p.on_dialog['SolidDialog'] = answer
    panel.add_part_actions['piece'].trigger()
    settle()
    ring = ('ring', 'Joint')
    say(eyes() == {('body', ''): True, ring: True} == shown(), f'the body and the gap have an eye: {eyes()}')
    space.scene_canvas.fit_visible()
    view, whole = saved_view(), picture()
    click_eye(ring)
    hidden = picture()
    use(ring, False)
    same_view(view)
    left_out = picture()
    use(ring, True)
    say(points_apart(hidden, left_out) == 0 and points_apart(whole, hidden) > 20 and eyes()[ring] is False and shown()[ring] is False,
        f'the gap hidden: {points_apart(whole, hidden)} points less, {points_apart(hidden, left_out)} differ from the vehicle without it; still hidden after Use was off and on')
    panel.show_part(*ring)
    panel.ring_page.name_edit.setText('Seal')
    panel.ring_page.name_edit.editingFinished.emit()
    settle()
    print(f'     the hidden gap gets another name: {eyes()}, drawn {shown()}', flush=True)
    say(eyes() == shown(), 'its eye tells what is drawn')
    window.grab().save(str(pictures / 'gap around a round body.png'))


def colors_():
    vehicle()
    click_eye(named('seam'))
    for theme in THEMES:
        window._apply_application_palette(theme, persist=False)
        settle()
        for chosen in (*named('latch'),), (*named('seam'),), ('review', ''):
            panel.show_part(*chosen)
            settle()
            worst = []
            for row, key in enumerate(keys()):
                button = table.cellWidget(row, EYE)
                if button.icon().isNull():
                    continue
                to_row(row)
                image = table.window().grab(table.viewport().rect().translated(table.viewport().mapTo(table.window(), QPoint(0, 0)))).toImage()
                ratio = image.devicePixelRatio()
                corner = button.mapTo(table.viewport(), QPoint(0, 0))
                box = [(x, y) for x in range(int(corner.x() * ratio), int((corner.x() + button.width()) * ratio)) for y in range(int(corner.y() * ratio), int((corner.y() + button.height()) * ratio))
                       if 0 <= x < image.width() and 0 <= y < image.height()]
                if not box:
                    say(False, f'{theme}, {chosen[1] or chosen[0]} chosen: the eye of {key[1] or key[0]} is not in the list: {button.geometry()}, list {table.viewport().size()}')
                    continue
                seen = Counter(image.pixelColor(x, y).name() for x, y in box)
                ground = seen.most_common(1)[0][0]
                ink = max(seen, key=lambda color: contrast(color, ground))
                worst.append((round(contrast(ink, ground), 1), key[1] or key[0], ink, ground))
            say(min(worst)[0] >= 3, f'{theme}, {chosen[1] or chosen[0]} chosen: the faintest eye is {min(worst)}')
        window.grab().save(str(pictures / f'{theme}.png'))
    window._apply_application_palette('Dark', persist=False)


def build_():
    vehicle()
    whole = build('whole.grim')
    click_head()
    hidden = build('hidden.grim')
    say(np.array_equal(whole, hidden) and not any(value for key, value in shown().items() if key[0] != 'body'), f'the same field with all parts hidden, {whole.shape}')
    for key in [key for key in keys() if key[0] in ('point', 'line')]:
        use(key, False)
    bare = build('bare.grim')
    for key in [key for key in keys() if key[0] in ('point', 'line')]:
        use(key, True)
    say(not np.array_equal(whole, bare), f'without the parts it is another one: up to {np.abs(whole - bare).max():.3g}')
    say(not any(value for key, value in shown().items() if key[0] != 'body'), f'still hidden after Use was off and on: {shown()}')
    # A click while the vehicle is built.
    browse(panel.output_picker, 'meanwhile.grim')
    failures.clear()
    panel.build_button.click()
    busy = panel._thread is not None
    click_eye(named('seam'))
    click_eye(named('body'))
    middle = shown()
    settle(lambda: 'meanwhile' in dataset_names() or failures)
    found = window.table.item(dataset_names().index('meanwhile'), 0).data(Qt.ItemDataRole.UserRole).rcs / np.sqrt(4 * np.pi) if not failures else None
    say(not failures and np.array_equal(found, whole) and shown() == middle and shown()[named('seam')] and not shown()[named('body')], f'two clicks during a build ({"busy" if busy else "it was already done"}): the same field, and the eyes stay: {shown()}')
    path = p.work / 'eyes.assembly.json'
    panel.save_recipe_path(path)
    told = re.findall(r'"[^"]*(?:hidden|visible|visibility|_eye|eyes)[^"]*"[^\n]*', path.read_text().lower().replace('eyes.assembly', '').replace('eyes_', ''))
    say(not told, f'the saved vehicle does not tell what was hidden: {told}')
    panel._load_recipe_file(str(path))
    settle()
    say(all(shown().values()) and all(value in (True, None) for value in eyes().values()), f'opened again, everything is shown: {shown()}')


def zoom_():
    vehicle()
    size = lambda: float(np.ptp(canvas._limits(), axis=1).max())
    fitted = size()
    click_eye(named('body'))
    say(size() == fitted, 'hiding the body does not move the camera')
    use(named('seam'), False)
    print(f'     fitted view, body hidden, then a line left out: {fitted:.3f} m across became {size():.3f} m', flush=True)
    click_eye(named('body'))
    print(f'     then the body shown again: {size():.3f} m across; the body has {float(np.ptp(space.scene_model.bounds(visible_only=True), axis=0).max()):.3f} m', flush=True)
    window.grab().save(str(pictures / 'body shown again.png'))
    use(named('seam'), True)
    print(f'     and with the next change of the vehicle: {size():.3f} m', flush=True)
    canvas.fit_bounds(np.array([[-.1, .2, -.1], [.1, .5, .1]]), padding_fraction=.1)
    near_ = size()
    for hide in False, True:
        if hide:
            click_eye(named('body'))
        use(named('seam'), False)
        use(named('seam'), True)
        say(size() == near_, f'a zoomed view stays while the vehicle is drawn again{" with the body hidden" if hide else ""}: {size():.3f} m')


def unfinished_():
    """A part whose response is gone is still drawn. The points of a CSV are read once, so they stay when that file is gone."""
    vehicle()
    for name, lost in (('bolts', 'its response'), ('seam', 'its response'), ('latch', 'its points'), ('joint', 'its points')):
        key = named(name)
        panel.show_part(*key)
        settle()
        controls = panel.vehicle_feature_controls[key[0]]
        picker = controls['response'] if lost == 'its response' else controls['csv']
        kept = picker.path()
        whole, words = picture(), panel.next_step_label.text()
        picker.set_path(str(p.work / 'gone.grim' if lost == 'its response' else p.work / 'gone.csv'))
        picker.editing_finished.emit()
        settle()
        there = shown()
        said = panel.next_step_label.text()
        fits = eyes() == {each: there.get(each) for each in keys()}
        hides = 'has no eye'
        if key in there:
            before = picture()
            click_eye(key)
            hides = eyes()[key] is False and shown()[key] is False and points_apart(before, picture()) > 20 and panel.next_step_label.text() == said
            click_eye(key)
            hides = hides and points_apart(before, picture()) == 0
        click_head()
        head_ = {each: value for each, value in shown().items()}
        click_head()
        say(fits and hides in (True, 'has no eye') and all(value == (each[0] == 'body') for each, value in head_.items()) and (said == words) == (lost == 'its points'),
            f'{name} without {lost}: {"drawn" if key in there else "not drawn"}, its eye {hides if isinstance(hides, str) else "hides and shows it"}; GRIM says {said[:150]!r}')
        picker.set_path(kept)
        picker.editing_finished.emit()
        settle()
        say(panel.next_step_label.text() == words and all(shown().values()) and len(shown()) == 5, f'   with the file again: {panel.next_step_label.text()[:80]!r}, all parts are drawn')


for part in mine_:
    name, _, number = part.partition('=')
    with p.step(part):
        random_(int(number)) if name == 'random' else {'each': each_, 'colors': colors_, 'build': build_, 'zoom': zoom_, 'rings': rings_, 'unfinished': unfinished_}[name]()
for problem in p.problems:                          # Errors that the steps above have kept to themselves.
    say(False, f"{problem['where']}: {problem['error']}\n{problem['trace']}")
print(bad, 'WRONG', flush=True)
from probe_kit import leave
panel._recipe_dirty = False
window._confirm_python_script_close = lambda *_: True
leave(0)
