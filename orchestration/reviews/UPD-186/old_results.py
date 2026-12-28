"""UPD-186: does a result count as that of the vehicle only while the vehicle's files are those that it was made from?

    PYTHONPATH=orchestration/checks python old_results.py CHECKOUT OUT FILES [PART ...]        AT_MOST=…

each       every file of the vehicle is saved again, one at a time, while GRIM's window and the Assembly tab stay in front, as when a
           run in another tab ends in the background; then Check placements and Save, Save alone, Save as, or a copy with files.
           Once right after a build, and once with a vehicle that was opened. And the same without a change.
typed      text that is still being typed in each field of the tab when GRIM is closed: the same as if the field had been left before
"""
import os
import sys
from pathlib import Path

mine_o = sys.argv[4:] or ['each']
sys.argv[4:] = ['none']
HERE_O = Path(__file__).resolve().parent
__file__ = str(HERE_O / 'folders.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nfor part_f in mine_f')[0], __file__, 'exec'), globals())
from GRIM_Backend.assembly.recipe import read_feature_assembly_recipe as read_o


def later_o(path):
    """The same file, saved again a second later."""
    when = path.stat().st_mtime_ns + 10 ** 9
    os.utime(path, ns=(when, when))


def saved_again_o(path):
    if path.suffix == '.grim':
        louder_f(path, 1.5)
    elif path.suffix == '.csv':
        path.write_bytes(path.read_bytes() + b'\n')
    else:
        later_o(path)


def current_o(vehicle):
    return read_o(vehicle).result_is_current


def each_o():
    place = rocket_170('each')
    vehicle = place / 'rocket_vehicle.assembly.json'
    say(build_186() and current_o(vehicle), f'built: {told_186()["bar"]}')
    kept = D / 'each kept'
    shutil_186.copytree(place, kept)
    files = {role: Path(path).name for role, path in panel.model.files_in_use()}
    own = {name for name in files.values() if (place / name).is_file()}
    print('   ', files)

    def back(state):
        """The folder as it was right after the first build, with the vehicle opened, or opened and built again."""
        for name in there_186(place):
            (place / name).unlink()
        shutil_186.copytree(kept, place, dirs_exist_ok=True)
        panel._recipe_dirty = False
        panel.load_recipe_path(vehicle); settle(); wait_160()
        if state == 'built':
            build_186('Yes')

    def check():
        panel.preview_button.click(); settle(); wait_160()

    def save():
        menu_186(panel.save_vehicle_action)
        return current_o(vehicle)

    def save_as():
        """Under another name, but with the same result."""
        output = panel.output_picker.path()
        menu_186(panel.save_vehicle_as_action, place / 'second')
        if panel.output_picker.path() != output:
            return None                     # it has a result of its own, which is not built yet
        return current_o(place / 'second.assembly.json')

    def copied():
        shutil_186.rmtree(D / 'each copy', ignore_errors=True)
        copy_f(D / 'each copy')
        held = (D / 'each copy/rocket_vehicle.grim').is_file()
        assert held == current_o(next((D / 'each copy').glob('*.json'))), 'the copy and its vehicle do not agree'
        return held

    ways = {'Save': save, 'Check placements, Save': lambda: (check(), save())[1], 'Save as': save_as, 'copy': copied,
            'Check placements, copy': lambda: (check(), copied())[1]}
    if not hasattr(panel, 'save_copy_action'):
        ways = {way: act for way, act in ways.items() if 'copy' not in way}
    for state in ('built', 'opened'):
        for name in (None, *sorted(own)):
            found = {}
            for way, act in ways.items():
                back(state)
                before = bool(panel._result_files())
                if name:
                    time.sleep(.01)
                    saved_again_o(place / name)
                found[way] = act()
                assert before, f'{state}: the result is not taken as current before anything was changed'
            wanted = name is None or name.endswith('.csv')      # the points stay as they were read until they are read again
            say(all(value in (wanted, None) for value in found.values()),
                f'{state}, {name or "nothing"} saved again meanwhile: the result counts as current: {found}')
    # A part that is not used does not matter.
    for state in ('built', 'opened'):
        back(state)
        check_part('Inlet', False)
        build_186('Yes')
        louder_f(place / 'inlet.grim', 2.)
        check()
        say(save(), f'{state}, the file of a part that is not used was saved again: the result counts as current')
    panel._recipe_dirty = False


def typed_o():
    """The X of the window does not end the typing in a field, as a click elsewhere does."""
    import json
    from PySide6.QtWidgets import QAbstractSpinBox, QLineEdit
    from GRIM_Backend.assembly.vehicle_ui import REVIEW
    in_front(window); settle()
    place = rocket_170('typing')
    click_f(('point', 'Latch')); folder_f('Fasteners', holding=True)
    say(build_186(), f'built: {told_186()["bar"]}')
    vehicle = panel._recipe_path
    kept = D / 'typing kept'
    shutil_186.copytree(place, kept)
    names = {id(value): name for name, value in vars(panel).items()}
    for holder in (panel.base_picker, panel.surface_picker, panel.output_picker, panel.piece_page, panel.point_mapping, panel.line_mapping):
        mine = next((name for name, value in vars(panel).items() if value is holder), '?')
        names.update({id(value): f'{mine}.{name}' for name, value in vars(holder).items()})
    names.update({id(value): name for name, value in panel.study_fields.items()})

    def fields():
        found = []
        for edit in panel.findChildren(QLineEdit):
            if edit.isVisible() and edit.isEnabled() and not edit.isReadOnly():
                owner = edit.parentWidget() if isinstance(edit.parentWidget(), QAbstractSpinBox) else edit
                found.append(owner)
        return found

    def opened(page):
        for name in there_186(place):
            if not (kept / name).is_file():
                (place / name).unlink()
        for name in there_186(kept):
            shutil_186.copy2(kept / name, place / name)
        panel._recipe_dirty = False
        panel.load_recipe_path(vehicle); settle(); wait_160()
        for section in ('body_more_section', 'advanced_section', 'feature_selection_section', 'tolerance_section', 'checks_section', 'record_notes_section', 'line_advanced_section'):
            getattr(panel, section).header.setChecked(True)
        panel.show_part(*page); settle(); p.pump()

    def closed(page, number, text, leave_first):
        opened(page)
        field = fields()[number]
        field.setFocus(); p.pump()
        assert field.hasFocus() or panel.focusWidget() is field, f'no focus in {names.get(id(field))}'
        QTest.keyClick(field, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
        QTest.keyClicks(field, text); p.pump()
        if leave_first:
            panel.parts_table.setFocus(); p.pump(); settle(); wait_160()
        asked_186.clear(); answers_186[:] = ['Save']
        done = panel.request_close()
        questions, said = [each[2] for each in asked_186], panel.status_label.text()
        settle(); wait_160()
        saved = json.loads(vehicle.read_text(encoding='utf-8'))
        return done, questions, said, saved['values'], saved.get('built')

    tried = 0
    for page in (('body', ''), ('piece', 'Inlet'), ('point', 'Latch'), ('line', 'joint'), ('folder', ('Fasteners',)), REVIEW):
        opened(page)
        for number, field in enumerate(fields()):
            name = names.get(id(field)) or field.objectName() or type(field).__name__
            found = {}
            for text in ('3', '3x'):
                one, other = closed(page, number, text, True), closed(page, number, text, False)
                same = one == other
                changed = sorted(key for key in one[3] if one[3][key] != json.loads((kept / vehicle.name).read_text(encoding='utf-8'))['values'][key])
                found[text] = f'closes {one[0]}, asked {len(one[1])}, {one[2]!r}, changed {changed}' + ('' if same else (
                    f'; WHILE TYPING closes {other[0]}, asked {len(other[1])}, {other[2]!r}, changed '
                    f'{sorted(key for key in other[3] if other[3][key] != json.loads((kept / vehicle.name).read_text(encoding="utf-8"))["values"][key])}'))
                tried += 1
                say(same, f'{page[0]}, {name}, {text!r} typed when GRIM is closed: {found[text]}')
    print(f'    {tried} tried')
    panel._recipe_dirty = False


def other_o():
    """The name of a folder is being typed when another vehicle is opened that has a folder of the same first name."""
    in_front(window); settle()
    saved = {}
    for which in ('one', 'two'):
        place = rocket_170(which)
        click_f(('point', 'Latch')); folder_f('Fasteners', holding=True)
        saved[which] = panel.save_recipe_path(place / f'{which}.assembly.json')
        panel._remember_vehicle(saved[which])

    def begin(unsaved=False):
        panel._recipe_dirty = False
        if unsaved:
            rocket_170('new'); click_f(('point', 'Latch')); folder_f('Fasteners', holding=True)
        else:
            panel.load_recipe_path(saved['one']); settle(); wait_160()
        click_f(('folder', ('Fasteners',)))
        panel.folder_name.setFocus(); p.pump()
        QTest.keyClick(panel.folder_name, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
        QTest.keyClicks(panel.folder_name, 'Bolts'); p.pump()

    def recent():
        panel.file_button.menu().aboutToShow.emit()
        actions = panel.recent_menu.actions()
        next(each for each in actions if each.toolTip() and Path(each.toolTip()) == Path(saved['two'])).trigger()

    def recent_by_mouse():
        """A click on File, one on Recent, and one on the vehicle."""
        from PySide6.QtCore import QTimer
        menu, chosen = panel.file_button.menu(), []

        def second():
            entries = panel.recent_menu.actions()
            entry = next(each for each in entries if each.toolTip() and Path(each.toolTip()) == Path(saved['two']))
            QTest.mouseClick(panel.recent_menu, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, panel.recent_menu.actionGeometry(entry).center())
            chosen.append(entry)

        def first():
            QTimer.singleShot(300, second)
            QTest.mouseClick(menu, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, menu.actionGeometry(panel.recent_menu.menuAction()).center())
        QTimer.singleShot(300, first)
        QTest.mouseClick(panel.file_button, Qt.MouseButton.LeftButton)
        p.pump(lambda: bool(chosen), 20, 'the vehicle under Recent')

    ways = {'Recent, with the mouse': recent_by_mouse, 'Open…, with the mouse': lambda: by_mouse_f(panel.open_vehicle_action, saved['two']),
            'Recent, by its entry': recent,
            'Open…, by its entry': lambda: (p.files.append(str(saved['two'])), panel.open_vehicle_action.trigger()),
            'the file dropped on the tab': lambda: quiet_154(drop, ['two/two.assembly.json'])}
    for unsaved in (False, True):
        for way, act in ways.items():
            begin(unsaved)
            asked_186.clear(); answers_186[:] = ['Save'] * 2
            act(); settle(); wait_160(); p.pump(); p.files.clear()
            now, title = folders_f(), told_186()['title']
            first = folders_f(read_o(saved['one']).values)
            say(title == 'Vehicle: two' and now == {'Fasteners': ['Latch']} and (unsaved or first == {'Bolts': ['Latch']}),
                f'{"a new vehicle" if unsaved else "a saved vehicle"}, {way}: opened {title!r} with {now}; asked {[each[2] for each in asked_186]}' + ('' if unsaved else f'; the first one was saved with {first}'))
            if not unsaved:                 # the first one as it was
                panel.load_recipe_path(saved['one']); settle(); wait_160()
                for folder in list(folders_f()):
                    panel._rename_folder((folder,), 'Fasteners')
                panel.save_recipe_path(saved['one'])
    panel._recipe_dirty = False


ALL_O = dict(each=each_o, typed=typed_o, other=other_o)
for part_o in mine_o:
    name_, _, number_ = part_o.partition('=')
    print(f'== {part_o}', flush=True)
    ALL_O[name_](*([int(number_)] if number_ else []))
for problem in p.problems:
    print('PROBLEM', problem.get('where'), str(problem.get('error'))[:900])
print(f'=== {wrong} WRONG', flush=True)
window._confirm_python_script_close = lambda *_: True
panel._recipe_dirty = False
leave(int(bool(wrong)))
