"""UPD-169 in the real window: "Bare metal: correct slanted looks" on the page of a line part, and what stands under its Advanced.

    PYTHONPATH=orchestration/checks python bare_metal.py save CHECKOUT FOLDER                   vehicles with every setting, written and built by this version (no window)
    PYTHONPATH=orchestration/checks python bare_metal.py CHECKOUT OUT FILES [PART ...]          SEED=…  PICTURES=folder  START=theme  KEPT=folder of "save"

FILES is a folder that UPD-123/rocket_files.py has written.

page       the line page of the example rocket: what can be read, in which order, in each theme; nothing of the old button is left
box        the check box with the mouse and the keyboard: what is stored, what the check says, and the field that is built
typed      numbers typed into the three boxes: taken with Enter, Tab or a click elsewhere, not before; odd texts, limits, arrows
locked     the panel is locked by a short job while a number is typed: what the box shows then is what is stored
away       a number is typed, then another program comes to the front; meanwhile a job runs, files are dropped, a new vehicle is started
two        two lines with other settings, one picked after the other; a change of one leaves the other alone
saved      the vehicles of "save", opened in each way: the settings, Advanced, and the field
told       what the check says about a slant or a fade, for one line and for several
low        the page in small windows: no text is cut, and each control can be brought into view
random=N   N random actions on several lines; after each the page has to say what is stored, and that has to be what was entered
"""
import json
import os
import sys
from pathlib import Path

SETTINGS = {
    'plain': {},
    'slant': dict(slant_correction=True),
    'no phase': dict(psi_tm_deg=0., psi_te_deg=0.),
    'long numbers': dict(psi_tm_deg=12.3456789012, psi_te_deg=-7.000049),
    'fade': dict(grazing_taper_deg=10.),
    'small fade': dict(grazing_taper_deg=.00002),
    'all': dict(psi_tm_deg=540., psi_te_deg=-180., grazing_taper_deg=33.3, slant_correction=True, mirror='x', flip_drawing=True),
}

if sys.argv[1] == 'save':
    tree_169, folder_169 = Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
    sys.path[:0] = [str(tree_169), str(tree_169 / 'tools/GHOST')]
    folder_169.mkdir(parents=True)
    from GRIM_Backend.assembly import headless
    example_169 = tree_169 / 'GRIM_Backend/assembly/example'
    for number_169, (name_169, given_169) in enumerate(SETTINGS.items()):
        place_169 = folder_169 / f'vehicle {number_169}'
        place_169.mkdir()
        for each_169 in ('rocket.stl', 'rocket.grim', 'seam.grim', 'seam.csv'):
            (place_169 / each_169).write_bytes((example_169 / each_169).read_bytes())
        vehicle_169 = headless.Vehicle(place_169 / 'rocket.grim', place_169 / 'rocket.stl', name=name_169)
        vehicle_169.add_line(place_169 / 'seam.grim', place_169 / 'seam.csv', name='seam', mirror=given_169.get('mirror', False),
                             flip_drawing=given_169.get('flip_drawing', False), correct_slant=given_169.get('slant_correction', False))
        vehicle_169.values.line_response_settings.setdefault('seam', {}).update(given_169)
        vehicle_169.save(place_169 / 'kept.assembly.json', output=place_169 / 'kept.grim')
        done_169 = headless.run_recipe(place_169 / 'kept.assembly.json', acknowledge_warnings=True)
        (place_169 / 'said.json').write_text(json.dumps(dict(settings=vehicle_169.values.line_response_settings['seam'],
                                                             said=list(headless.prepare_recipe(place_169 / 'kept.assembly.json').validation_warnings))), encoding='utf-8')
        print(name_169, Path(done_169.output_path).name, vehicle_169.values.line_response_settings['seam'], flush=True)
    sys.exit(0)

mine_169 = sys.argv[4:] or ['page', 'box', 'typed', 'locked', 'two', 'saved', 'told', 'random=100']
sys.argv[4:] = ['none']
HERE_169 = Path(__file__).resolve().parent
__file__ = str(HERE_169.parent / 'UPD-160' / 'less_text.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nfor part_160 in mine_160:')[0], __file__, 'exec'), globals())
from GRIM_Backend.assembly.values import LINE_RESPONSE_DEFAULTS
from probe_kit import in_front
print('GRIM is in front:', in_front(window), flush=True)             # else no typed number is taken when its box is left
KEYS_169 = ('psi_tm_deg', 'psi_te_deg', 'grazing_taper_deg')
line_169 = panel.vehicle_feature_controls['line']
box_169, numbers_169 = line_169['bare_metal'], line_169['advanced']
section_169, page_169 = panel.line_advanced_section, panel._part_scrolls['line']
if os.environ.get('START'):
    window._apply_application_palette(os.environ['START'], persist=False); settle()


def stored(name='seam'):
    return {**LINE_RESPONSE_DEFAULTS, **panel.model.values.line_response_settings.get(name, {})}


def shown():
    return {'slant_correction': box_169.isChecked(), **{key: numbers_169[key].value() for key in KEYS_169}}


def fits(name='seam'):
    """What the page says is what is stored, and each text is that of its number."""
    kept = stored(name)
    return (all(kept[key] == value or (key in KEYS_169 and round(kept[key], 12) == value) for key, value in shown().items())
            and all(numbers_169[key].text() == f'{kept[key] + 0.:.4f}'.rstrip('0').rstrip('.') + '°' for key in KEYS_169))


def look(name='seam'):
    return f"page {shown()}, texts {[numbers_169[key].text() for key in KEYS_169]}, stored { {key: stored(name)[key] for key in ('slant_correction', *KEYS_169)} }"


def view_169(widget):
    """Scroll to it, as a user does. In a low window the left side as a whole scrolls, too."""
    outer = widget.parentWidget()
    while outer is not None:
        if isinstance(outer, QScrollArea):
            outer.ensureWidgetVisible(widget); p.pump()
        outer = outer.parentWidget()


def open_advanced(wanted=True):
    if section_169.header.isChecked() != wanted:
        view_169(section_169.header)
        click(section_169.header); settle()


def enter(key, text, end='return'):
    """Click into the box, choose all of it, type, and end it in one of the ways that a user has."""
    open_advanced()
    edit = numbers_169[key].lineEdit()
    view_169(numbers_169[key])
    QTest.mouseClick(edit, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(8, edit.height() // 2))
    edit.selectAll()
    if text:
        QTest.keyClicks(edit, text)
    else:
        QTest.keyClick(edit, Qt.Key.Key_Delete)
    p.pump()
    if end == 'return':
        QTest.keyClick(edit, Qt.Key.Key_Return)
    elif end == 'tab':
        QTest.keyClick(edit, Qt.Key.Key_Tab)
    elif end == 'escape':
        QTest.keyClick(edit, Qt.Key.Key_Escape)
    if end:
        settle()
    return edit


def second_line(name='other', turn=70.):
    """The example's seam once more, turned about the axis of the rocket."""
    place = D / 'the example'
    rows = (place / 'seam.csv').read_text().splitlines()
    c, s = np.cos(np.deg2rad(turn)), np.sin(np.deg2rad(turn))
    head, out = rows[0].split(','), [rows[0]]
    at = [head.index(axis) for axis in 'xyz']
    for row in rows[1:]:
        cells = row.split(',')
        x, y, z = (float(cells[each]) for each in at)
        cells[at[0]], cells[at[1]], cells[at[2]] = f'{c * x + s * z:.6f}', f'{y:.6f}', f'{-s * x + c * z:.6f}'
        out.append(','.join(cells))
    (place / f'{name}.csv').write_text('\n'.join(out) + '\n')
    shutil_154.copy(place / 'seam.grim', place / f'{name}.grim')
    quiet_154(drop, [f'the example/{name}.csv', f'the example/{name}.grim'])
    settle()


def lines_169():
    return [part.name for part in panel.vehicle_parts() if part.kind == 'line']


def warnings_():
    return list(panel.model.prepared_plan.validation_warnings) if panel.model.prepared_plan is not None else None


# ---- the parts --------------------------------------------------------------

def page_():
    example_vehicle()
    click_row(('line', 'seam'))
    say(not box_169.isChecked() and not section_169.header.isChecked() and fits(), f'at the start: {look()}, Advanced open {section_169.header.isChecked()}')
    told_160('the line page', page_169.widget())
    picture('1_line')
    say(not any('esponse model' in each for each in texts(panel, all_=True)), 'nothing says "Response model" any more')
    open_advanced()
    told_160('with Advanced', page_169.widget())
    say(all(in_view(each) for each in numbers_169.values()), 'Advanced opened with a click: its three boxes are in view')
    for each in ('Colorful', 'Neutral Dark', 'Windows Classic', 'Dark'):
        window._apply_application_palette(each, persist=False); settle()
        say(fits(), f'{each}: the page fits')
        picture(f'2_line_{each.replace(" ", "_")}')
    print('      hover texts:', [(name, widget.toolTip()) for name, widget in (('bare metal', box_169), *numbers_169.items())])


def field_built(name):
    panel.output_picker.set_path(str(D / f'{name}.grim')); panel._output_path_changed(); settle()
    click(panel.build_button); wait_160()
    return amplitude_169(D / f'{name}.grim')


def amplitude_169(path):
    with np.load(path, allow_pickle=False) as archive:
        return archive['rcs_complex'].copy()


def box_():
    example_vehicle()
    click_row(('line', 'seam'))
    check_160()
    before = warnings_()
    print('      checked, box off:', before)
    say(sum('correct slanted looks' in each for each in before) == 1, 'the check names the box once')
    shape = [np.asarray(each.get_segments3d() if hasattr(each, 'get_segments3d') else 0) for artists in space.scene_canvas._artists.values() if isinstance(artists, list) for each in artists]
    off = field_built('off')
    say(panel.model.values.line_response_settings.get('seam', {}).get('slant_correction', False) is False, 'off is stored as off')
    click_row(('line', 'seam'))
    view_169(box_169); click(box_169); settle()
    say(stored()['slant_correction'] is True and fits() and warnings_() is None, f'on with the mouse: {look()}, checked plan {warnings_()}')
    say(panel.next_step_label.text() == 'Ready to build.', f'next step {panel.next_step_label.text()!r}')
    check_160()
    say(not any('slanted looks' in each for each in warnings_()), f'on: {warnings_()}')
    on = field_built('on')
    apart = np.abs(on - off).max()
    say(apart > 0, f'the field changes by up to {apart:.3g}')
    # what a script gives with the same choice
    vehicle = headless.Vehicle(D / 'the example/rocket.grim', D / 'the example/rocket.stl')
    vehicle.add_3d_part(D / 'the example/fastener.grim', D / 'the example/fastener.csv')
    vehicle.add_line(D / 'the example/seam.grim', D / 'the example/seam.csv', correct_slant=True)
    vehicle.build(D / 'script.grim', acknowledge_warnings=True)
    say(np.array_equal(amplitude_169(D / 'script.grim'), on), 'the script with correct_slant gives the same field')
    click_row(('line', 'seam')); view_169(box_169)
    box_169.setFocus(); p.pump(); QTest.keyClick(box_169, Qt.Key.Key_Space); settle()
    say(stored()['slant_correction'] is False and fits(), f'off with the space key: {look()}')
    say(np.array_equal(field_built('off again'), off), 'and the field is the first one again')
    say({key: value for key, value in stored().items() if key != 'slant_correction'} == {key: value for key, value in LINE_RESPONSE_DEFAULTS.items() if key != 'slant_correction'},
        f'the other settings did not change: {stored()}')


def typed_():
    example_vehicle()
    second_line()
    click_row(('line', 'seam'))
    changes = []
    panel.line_mapping.response_settings_changed.connect(lambda: changes.append(stored()))
    for key, label in zip(KEYS_169, ('TM phase', 'TE phase', 'Fade')):
        begin = stored()[key]
        changes.clear()
        edit = enter(key, '33.5', end=None)
        say(stored()[key] == begin and not changes, f'{label}: 33.5 is typed, stored is still {stored()[key]:g}')
        panel._refresh_vehicle_ui(); p.pump()
        say(edit.text().startswith('33.5'), f'{label}: a refresh leaves what is being typed: {edit.text()!r}')
        QTest.keyClick(edit, Qt.Key.Key_Return); settle()
        say(stored()[key] == 33.5 and fits() and len(changes) == 1, f'{label}: Enter takes it, {len(changes)} change')
        QTest.keyClick(edit, Qt.Key.Key_Return); settle()
        say(len(changes) == 1, f'{label}: Enter again changes nothing')
        enter(key, '12.345678901', 'tab')
        say(stored()[key] == 12.345678901 and numbers_169[key].text() == '12.3457°', f'{label}: Tab takes it: {stored()[key]!r}, shown {numbers_169[key].text()!r}')
        changes.clear()
        for end in ('return', 'tab'):
            view_169(numbers_169[key])
            QTest.mouseClick(edit, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(8, edit.height() // 2))
            QTest.keyClick(edit, Qt.Key.Key_Return if end == 'return' else Qt.Key.Key_Tab); settle()
        say(stored()[key] == 12.345678901 and not changes, f'{label}: Enter and Tab without an edit keep {stored()[key]!r}')
        # a click elsewhere: on the check box, on another part, on Check placements
        enter(key, '7', end=None); view_169(box_169); click(box_169); settle()
        say(stored()[key] == 7 and fits(), f'{label}: 7 and a click on the check box: {look()}')
        enter(key, '8', end=None); click_row(('line', 'other')); settle()
        say(stored('seam')[key] == 8 and stored('other')[key] == LINE_RESPONSE_DEFAULTS[key] and fits('other'), f'{label}: 8 and a click on the other line: {look("other")}, the first one has {stored("seam")[key]:g}')
        click_row(('line', 'seam')); settle()
        say(fits() and numbers_169[key].value() == 8, f'{label}: back at the first line: {look()}')
        # odd texts
        for text, wanted in (('', 8.), ('abc', None), ('-', 8.), ('1e2', None), ('99999', None), ('-5', -5. if key != 'grazing_taper_deg' else None), ('0', 0.), ('360', 360.), ('+20', 20.), ('.5', .5), ('45°', 45.), ('1,5', None)):
            before_ = stored()[key]
            enter(key, text)
            agree = fits()
            say(agree and (wanted is None or stored()[key] == wanted or (text in ('', '-') and stored()[key] == before_)), f'{label}: {text!r} typed over {before_:g}: stored {stored()[key]:g}, shown {numbers_169[key].text()!r}')
        enter(key, '20'); changes.clear()
        for name, press, wanted in (('up', Qt.Key.Key_Up, 21.), ('down', Qt.Key.Key_Down, 20.), ('page up', Qt.Key.Key_PageUp, 30.)):
            QTest.keyClick(edit, press); settle()
            say(stored()[key] == wanted and fits(), f'{label}: the {name} key gives {stored()[key]:g}')
        enter(key, '50', 'escape')
        print(f'      {label}: Escape after typing 50: stored {stored()[key]:g}, shown {numbers_169[key].text()!r}')
        enter(key, '4', end=None)
        panel.save_recipe_path(D / 'typed.assembly.json'); panel._recipe_dirty = False
        kept = json.loads((D / 'typed.assembly.json').read_text(encoding='utf-8'))
        print(f'      {label}: saved from a script while 4 stands in the box: stored {stored()[key]:g}')
        QTest.keyClick(edit, Qt.Key.Key_Return); settle()
        enter(key, f'{LINE_RESPONSE_DEFAULTS[key]:g}')
        say(stored()[key] == LINE_RESPONSE_DEFAULTS[key] and fits(), f'{label}: back at {LINE_RESPONSE_DEFAULTS[key]:g}')
    # what is typed counts for a build that is started with a click
    panel.output_picker.set_path(str(D / 'typed.grim')); panel._output_path_changed(); settle()
    enter('psi_tm_deg', '90', end=None)
    began = time.time()
    click(panel.build_button); wait_160()
    say(stored()['psi_tm_deg'] == 90. and fits(), f'90 typed, then Build vehicle: {look()}')
    beside = [path for path in D.glob('typed*.json') if path.stat().st_mtime > began]
    found = {path.name: json.loads(path.read_text(encoding='utf-8')).get('values', {}).get('line_response_settings', {}).get('seam', {}).get('psi_tm_deg') for path in beside}
    say(not found or set(found.values()) == {90.}, f'what the build wrote beside its result says {found}')
    vehicle = headless.Vehicle(D / 'the example/rocket.grim', D / 'the example/rocket.stl')
    vehicle.add_3d_part(D / 'the example/fastener.grim', D / 'the example/fastener.csv')
    for name in ('seam', 'other'):
        vehicle.add_line(D / f'the example/{name}.grim', D / f'the example/{name}.csv')
    vehicle.values.line_response_settings.setdefault('seam', {}).update(stored())
    vehicle.build(D / 'script 90.grim', acknowledge_warnings=True)
    say(np.array_equal(amplitude_169(D / 'typed.grim'), amplitude_169(D / 'script 90.grim')), 'the result is that of a script with 90')


def locked_():
    """A short job locks the panel while a number is typed."""
    example_vehicle()
    click_row(('line', 'seam'))
    for key in KEYS_169:
        for text in ('3', '33.25'):
            enter(key, '20')
            edit = enter(key, text, end=None)
            panel._mark_preview_stale(); panel._schedule_geometry_preview()
            seen = []
            until = time.monotonic() + 6
            while time.monotonic() < until and (panel._geometry_preview_pending or panel.job_is_running() or not seen):
                p.pump(); time.sleep(.005)
                if panel.job_is_running() and not seen:
                    seen.append((edit.text(), stored()[key], numbers_169[key].isEnabled(), edit.hasFocus()))
            settle()
            say(fits(), f'{key}: {text!r} typed, then a job: during it {seen or "(too short to be seen)"}, afterward {look()}')
            QTest.keyClick(edit, Qt.Key.Key_Return); settle()
            say(fits(), f'      and after Enter: stored {stored()[key]:g}, shown {numbers_169[key].text()!r}')


def away_():
    from PySide6.QtWidgets import QWidget as Widget
    other = Widget(); other.resize(200, 100)

    def to_front(widget):
        widget.show(); widget.activateWindow(); widget.raise_()
        end = time.monotonic() + 2
        while time.monotonic() < end and not widget.isActiveWindow():
            p.pump(); time.sleep(.01)
        settle()                                    # Windows says so before Qt has told the box that the keyboard is gone
        return widget.isActiveWindow()
    for what in ('nothing', 'a job', 'the same files dropped', 'another line dropped', 'a new vehicle'):
        for key in KEYS_169:
            example_vehicle(); second_line(); click_row(('line', 'seam')); settle()
            enter(key, '20'); enter(key, '33.25', end=None)
            gone, taken = to_front(other), stored()[key]
            if what == 'a job':
                panel._mark_preview_stale(); panel._schedule_geometry_preview(); wait_160()
            elif what == 'the same files dropped':
                quiet_154(drop, ['the example/seam.csv', 'the example/seam.grim']); wait_160()
            elif what == 'another line dropped':
                quiet_154(drop, ['the example/other.csv', 'the example/other.grim']); wait_160()
            elif what == 'a new vehicle':
                panel._recipe_dirty = False; panel.clear_all(); settle()
            other.hide(); back = to_front(window); settle()
            there = 'seam' in lines_169()
            say(gone and back and taken == 33.25 and (not there or stored()[key] == 33.25), f'{what}, {key}: another window in front {gone}, taken {taken:g}, afterward {stored()[key] if there else "no part"}')
    example_vehicle()


def two_():
    example_vehicle()
    second_line(); second_line('third', 140.)
    say(lines_169() == ['seam', 'other', 'third'], f'three lines: {lines_169()}')
    wanted = {name: dict(LINE_RESPONSE_DEFAULTS) for name in lines_169()}
    click_row(('line', 'seam')); view_169(box_169); click(box_169); wanted['seam']['slant_correction'] = True
    click_row(('line', 'other')); settle()
    say(not section_169.header.isChecked() and fits('other'), f'the other line: {look("other")}')
    enter('psi_tm_deg', '10'); wanted['other']['psi_tm_deg'] = 10.
    click_row(('line', 'third')); settle()
    say(section_169.header.isChecked() and fits('third'), f'the third line, Advanced stays open: {look("third")}')
    enter('grazing_taper_deg', '5'); wanted['third']['grazing_taper_deg'] = 5.
    for name in ('seam', 'other', 'third', 'seam', 'third', 'other'):
        click_row(('line', name)); settle()
        say(fits(name) and stored(name) == {**LINE_RESPONSE_DEFAULTS, **wanted[name]}, f'{name}: {look(name)}')
    for key in (('body', ''), ('point', 'Fastener')):
        found = [part.key for part in panel.vehicle_parts() if part.kind == key[0]]
        click_row(found[0]); settle()
        click_row(('line', 'other')); settle()
        say(fits('other'), f'back from the {key[0]}')
    # Mirror and the drawing turned around keep the others
    mirror = line_169['mirror']
    view_169(mirror.box); click(mirror.box); wait_160()
    view_169(line_169['flip']); click(line_169['flip']); wait_160()
    say(stored('other') == {**LINE_RESPONSE_DEFAULTS, 'psi_tm_deg': 10., 'mirror': mirror.axis(), 'flip_drawing': True} and fits('other'), f'mirrored and flipped: {stored("other")}')
    # the same files dropped again keep them, and another response file, too
    quiet_154(drop, ['the example/other.csv', 'the example/other.grim']); settle()
    say(stored('other')['psi_tm_deg'] == 10. and lines_169() == ['seam', 'other', 'third'], f'dropped again: {stored("other")}')
    # a part that is removed and added again starts plain
    click_row(('line', 'third')); p.on_dialog.setdefault('QMessageBox', lambda box: 0)
    panel.remove_part_button.click(); settle()
    say('third' not in lines_169(), f'removed: {lines_169()}')
    second_line('third', 140.)
    click_row(('line', 'third')); settle()
    say(stored('third') == LINE_RESPONSE_DEFAULTS and fits('third'), f'added again: {look("third")}')


def saved_():
    folder = Path(os.environ['KEPT'])
    for number, (name, given) in enumerate(SETTINGS.items()):
        place = D / f'vehicle {number}'
        if not place.exists():
            shutil_154.copytree(folder / f'vehicle {number}', place)
        was = json.loads((place / 'said.json').read_text(encoding='utf-8'))
        special = any(given.get(key, LINE_RESPONSE_DEFAULTS[key]) != LINE_RESPONSE_DEFAULTS[key] for key in KEYS_169)
        for way in ('open', 'drop', 'draft'):
            panel.clear_all(); settle()
            say(not section_169.header.isChecked(), f'{name}: Advanced is closed for a new vehicle')
            if way == 'open':
                p.files.append(str(place / 'kept.assembly.json')); panel.load_recipe_button.click(); wait_160()
            elif way == 'drop':
                quiet_154(drop, [f'vehicle {number}/kept.assembly.json']); wait_160()
            else:
                panel.load_recipe_path(place / 'kept.assembly.json'); wait_160()
            click_row(('line', 'seam')); settle()
            say(stored() == {**LINE_RESPONSE_DEFAULTS, **was['settings']} and fits() and section_169.header.isChecked() == special and not panel._recipe_dirty,
                f'{name}, {way}: {look()}, Advanced open {section_169.header.isChecked()}, changed {panel._recipe_dirty}')
        if special:
            picture(f'3_opened_{number}')
        # each part of the page used and left as it was: nothing changes
        open_advanced()
        for key in KEYS_169:
            edit = numbers_169[key].lineEdit(); view_169(numbers_169[key])
            QTest.mouseClick(edit, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(8, edit.height() // 2))
            QTest.keyClick(edit, Qt.Key.Key_Return); QTest.keyClick(edit, Qt.Key.Key_Tab); settle()
        say(stored() == {**LINE_RESPONSE_DEFAULTS, **was['settings']} and not panel._recipe_dirty, f'{name}: Enter and Tab in each box change nothing')
        check_160()
        now = warnings_()
        gone = [each for each in was['said'] if each not in now and not each.startswith('No library record was found')]        # UPD-167 took that note away
        new = [each for each in now if each not in was['said']]
        about = lambda each: 'slanted looks' in each or 'fade of' in each
        say(all(about(each) for each in gone + new) and len(gone) == len(new), f'{name}: {len(now)} warnings, {len(new)} with other words')
        for each in new:
            print('           ', each)
        panel.output_picker.set_path(str(D / f'built {number}.grim')); panel._output_path_changed(); settle()
        click(panel.build_button); wait_160()
        say(np.array_equal(amplitude_169(D / f'built {number}.grim'), amplitude_169(place / 'kept.grim')), f'{name}: the same field as from the version before')
    panel._recipe_dirty = False


def told_():
    example_vehicle()
    second_line()
    check_160()
    print('      two lines, box off:', [each for each in warnings_() if 'slant' in each])
    for name in lines_169():
        click_row(('line', name)); enter('grazing_taper_deg', '10')
    check_160()
    for each in warnings_():
        print('      with a fade:', each)
    say(sum('Set it to 0 under Advanced' in each for each in warnings_()) >= 1 and not any('esponse model' in each for each in warnings_()), 'the fade names Advanced')
    told_160('Checks and options', review_page.widget())
    click(panel.review_button); picture('4_told')


def low_():
    example_vehicle()
    click_row(('line', 'seam'))
    open_advanced()
    was = window.size()
    for width, height in ((1500, 950), (1366, 720), (1280, 680), (1100, 654), (1024, 654)):
        window.resize(width, height); settle()
        for name, widget in (('the check box', box_169), ('Advanced', section_169.header), *((key, numbers_169[key]) for key in KEYS_169)):
            view_169(widget)
            seen, need = widget.visibleRegion().boundingRect(), widget.sizeHint().width()
            whole = in_view(widget) and seen.width() >= min(need, widget.width()) and widget.width() >= (need if widget is box_169 else 60)
            say(whole, f'{width} x {height}: {name}: {seen.width()} px of {need} can be seen') if not whole else None
        cut = [label.text() for label in line_169['form'].findChildren(QLabel) if label.isVisibleTo(line_169['form']) and not label.wordWrap() and label.width() < label.sizeHint().width() - 1 and label.text()]
        say(not cut, f'{window.width()} x {window.height()}: no text is cut {cut}')
        open_advanced(False); open_advanced()                  # with a click: GRIM scrolls there
        say(in_view(numbers_169['grazing_taper_deg']), f'{window.width()} x {window.height()}: a click on Advanced brings its last box into view')
        picture(f'5_low_{width}')
    window.resize(was); settle()


def random_(number):
    dice = random.Random(int(os.environ.get('SEED', '1')))
    example_vehicle()
    second_line()
    wanted = {name: dict(LINE_RESPONSE_DEFAULTS) for name in lines_169()}
    faults = 0
    done = []
    for step in range(number):
        names = lines_169()
        name = panel._selected_part[1] if panel._selected_part[0] == 'line' else None
        what = dice.choice(['pick', 'pick', 'box', 'box', 'type', 'type', 'type', 'type', 'leave', 'advanced', 'mirror', 'flip', 'save', 'check', 'build', 'other part', 'theme', 'again'])
        if name is None and what not in ('pick', 'save', 'check', 'build', 'theme', 'again'):
            what = 'pick'
        if what == 'pick':
            name = dice.choice(names); click_row(('line', name)); detail = name
        elif what == 'box':
            view_169(box_169); click(box_169); settle()
            wanted[name]['slant_correction'] = not wanted[name]['slant_correction']; detail = wanted[name]['slant_correction']
        elif what in ('type', 'leave'):
            key = dice.choice(KEYS_169)
            value = round(dice.choice((0., 90., 180., dice.uniform(0, 360), dice.uniform(0, 10))), dice.choice((0, 2, 9)))
            if key != 'grazing_taper_deg' and dice.random() < .4:
                value = 0. - value              # -0 typed is shown as -0, which is all right
            if what == 'type':
                enter(key, f'{value:.9f}'.rstrip('0').rstrip('.'), dice.choice(('return', 'tab')))
                wanted[name][key] = value if value else 0.; detail = key, value
            else:                       # typed, and left with a click on another row or button
                enter(key, f'{value:.9f}'.rstrip('0').rstrip('.'), None)
                wanted[name][key] = value if value else 0.
                other = dice.choice([each for each in names if each != name] or names)
                if dice.random() < .5:
                    click_row(('line', other)); detail = key, value, 'then', other
                else:
                    click(panel.review_button); detail = key, value, 'then Checks and options'
        elif what == 'advanced':
            open_advanced(not section_169.header.isChecked()); detail = section_169.header.isChecked()
        elif what == 'mirror':
            view_169(line_169['mirror'].box); click(line_169['mirror'].box); wait_160()
            wanted[name]['mirror'] = line_169['mirror'].axis(); detail = wanted[name]['mirror']
        elif what == 'flip':
            view_169(line_169['flip']); click(line_169['flip']); wait_160()
            wanted[name]['flip_drawing'] = not wanted[name]['flip_drawing']; detail = wanted[name]['flip_drawing']
        elif what == 'save':
            panel.save_recipe_path(D / 'random.assembly.json'); panel._recipe_dirty = False
            panel.clear_all(); settle(); panel.load_recipe_path(D / 'random.assembly.json'); wait_160(); detail = ''
            say(section_169.header.isChecked() == any(wanted[each][key] != LINE_RESPONSE_DEFAULTS[key] for each in names for key in KEYS_169), f'      step {step}: opened again, Advanced open {section_169.header.isChecked()}') if faults < 5 else None
        elif what == 'check':
            check_160(); detail = ''
        elif what == 'build':
            panel.output_picker.set_path(str(D / 'random.grim')); panel._output_path_changed(); settle()
            click(panel.build_button); wait_160(); detail = panel.status_label.text()[:60]
        elif what == 'other part':
            click_row(dice.choice([part.key for part in panel.vehicle_parts() if part.kind != 'line'])); detail = panel._selected_part
        elif what == 'theme':
            detail = dice.choice(('Dark', 'Neutral Dark', 'Colorful', 'Windows Classic'))
            window._apply_application_palette(detail, persist=False)
        else:
            each = dice.choice(['other'] if 'other' in names else names)
            quiet_154(drop, [f'the example/{each}.csv', f'the example/{each}.grim']); detail = each
        wait_160()
        done.append((what, detail))
        at = panel._selected_part
        bad = [each for each in lines_169() if any(abs(stored(each)[key] - wanted[each][key]) > 1e-12 if key in KEYS_169 else stored(each)[key] != wanted[each][key] for key in LINE_RESPONSE_DEFAULTS)]
        if bad or lines_169() != names or (at[0] == 'line' and not fits(at[1])):
            faults += 1
            if faults < 6:
                say(False, f'step {step}, after {done[-4:]}: lines {lines_169()}, wrong {[(each, stored(each), wanted[each]) for each in bad]}, page {look(at[1]) if at[0] == "line" else at}')
            wanted = {each: stored(each) for each in lines_169()}
    say(not faults, f'{number} random actions: {faults} faults')


ALL_169 = {name[:-1]: value for name, value in list(globals().items()) if name.endswith('_') and callable(value) and name[:-1] in (
    'page', 'box', 'typed', 'locked', 'away', 'two', 'saved', 'told', 'low', 'random')}
for part_169 in mine_169:
    name_169, _, number_169 = part_169.partition('=')
    print('---', part_169, flush=True)
    begun_169 = time.perf_counter()
    with p.step(part_169):
        ALL_169[name_169](*([int(number_169)] if number_169 else []))
    print(f'      {time.perf_counter() - begun_169:.1f} s', flush=True)
window._confirm_python_script_close = lambda *_: True
panel._recipe_dirty = False
for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'], problem['trace'][-3500:])
print(f'=== {" ".join(mine_169)}: {wrong} WRONG, {len(p.problems)} problems', flush=True)
leave(1 if wrong or p.problems else 0)
