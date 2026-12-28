"""UPD-186: folders in the parts list of the Assembly tab, and the copy of a vehicle with all its files.

    PYTHONPATH=orchestration/checks python folders.py CHECKOUT OUT FILES [PART ...]        SEED=… AT_MOST=… PICTURES=folder

FILES is the folder with the rocket, as for vehicle_files.py.

typed      a folder's name that is still being typed when the vehicle is saved, copied, built or closed
stale      a copy, and a saved vehicle, after a file of the vehicle was solved again: is the result from before taken as that of the vehicle?
kept       the folder of a part while its files, its points, its name and its kind change; while parts are removed and added again
marked     check boxes and eyes of folders, several rows, closed folders, a folder that is moved into itself; parts without a check box
random=N   N random steps with the mouse, the keys and the menu in the list, each compared with a plain tree of my own; saved, opened, built
copies     the copy against the vehicle: every file, the same result after the first files are gone, odd names, equal names, missing files
failures   the copy can't be made: a folder that is there, a place without rights, a full disk, a file that is held; what is left behind
large      a copy that takes long: does the window answer, what can be done meanwhile
"""
import os
import random
import sys
from pathlib import Path
from unittest import mock

mine_f = sys.argv[4:] or ['kept']
sys.argv[4:] = ['none']
HERE_F = Path(__file__).resolve().parent
__file__ = str(HERE_F / 'vehicle_files.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nBox_186.question, ')[0], __file__, 'exec'), globals())
from PySide6.QtCore import QEvent, QPoint as Spot, QPointF as SpotF
from PySide6.QtGui import QDrag, QDragEnterEvent as Enter_f, QDragMoveEvent as Move_f, QDropEvent as Drop_f, QMouseEvent
from PySide6.QtWidgets import QApplication as App_f

Box_186.question, Box_186.warning = answer_186('question'), answer_186('warning')
table_f = panel.parts_table


def rows_f():
    """The rows of the list: '>' for each folder that they are in, '+' before a closed folder, '*' behind a selected row."""
    marked = table_f.marked_rows()
    return ['>' * depth + '+' * closed + ('/' if part.kind == 'folder' else '') + part.label + '*' * (row in marked)
            for row, (part, depth, closed) in enumerate(panel._shown_rows)]


def at_f(key):
    return next(row for row, (part, _depth, _closed) in enumerate(panel._shown_rows) if part.key == key)


def spot_f(key, arrow=False):
    row = at_f(key)
    table_f.scrollToItem(table_f.item(row, 1)); p.pump()
    where = table_f.visualItemRect(table_f.item(row, 1))
    return Spot(where.left() + 14 * panel._shown_rows[row][1] + (8 if arrow else 30), where.center().y())


def click_f(key, *keys, arrow=False, double=False):
    held = Qt.KeyboardModifier.NoModifier
    for each in keys:
        held |= each
    spot = spot_f(key, arrow)
    (QTest.mouseDClick if double else QTest.mouseClick)(table_f.viewport(), Qt.MouseButton.LeftButton, held, spot)
    settle()


def drag_f(key, to):
    """Drag the row, with all that is marked if it is, to another one. None is the room below the rows, if there is any."""
    view, taken = table_f.viewport(), []
    if to is None:
        table_f.scrollToBottom(); p.pump()
        if table_f.rowAt(view.height() - 1) >= 0:
            return False                                # a list that is full has no room below its rows
    begin = spot_f(key)

    def moved(drag, _actions):
        about = (drag.mimeData(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        if to is None:                                  # a long list scrolls while something is held at its edge
            table_f.scrollToBottom(); end = Spot(20, view.height() - 1)
        else:
            end = spot_f(to)
        for kind, place in ((Enter_f, begin), (Move_f, end), (Drop_f, SpotF(end))):
            event = kind(place, Qt.DropAction.MoveAction, *about)
            App_f.sendEvent(view, event)
            taken.append(event.isAccepted())
        return Qt.DropAction.MoveAction

    with mock.patch.object(QDrag, 'exec', moved):
        for kind, button, place in ((QEvent.Type.MouseButtonPress, Qt.MouseButton.LeftButton, begin), *(
                (QEvent.Type.MouseMove, Qt.MouseButton.NoButton, begin + Spot(far, 0)) for far in (0, 40))):
            App_f.sendEvent(view, QMouseEvent(kind, SpotF(place), SpotF(view.mapToGlobal(place)), button, Qt.MouseButton.LeftButton,
                                              Qt.KeyboardModifier.NoModifier))
    if not taken:           # nothing was dragged, so the button is still down
        QTest.mouseRelease(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, begin)
    settle()
    return taken


def menu_f(*choice):
    """Choose in the menu of the list, or tell what is in it."""
    held = []

    def entries(menu):
        found = {action.text().replace('&&', '&'): action for action in menu.actions() if not action.isSeparator()}
        held.append(found)
        return found
    menu = panel._list_menu()
    held.append(menu)
    if not choice:
        told_ = {text: list(entries(action.menu())) if action.menu() else [] for text, action in entries(menu).items()}
        menu.deleteLater()
        return told_
    here = menu
    for text in choice[:-1]:
        here = entries(here)[text].menu()
        held.append(here)
    entries(here)[choice[-1]].trigger()
    settle()
    menu.deleteLater()


def name_f(name):
    """Type the name of the folder whose page is shown, with Enter."""
    QTest.keyClick(panel.folder_name, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
    QTest.keyClicks(panel.folder_name, name)
    QTest.keyClick(panel.folder_name, Qt.Key.Key_Return)
    settle()


def folder_f(name, holding=False):
    if holding:
        menu_f('Move to', 'New folder')
    else:
        panel.add_part_actions['folder'].trigger(); settle()
    name_f(name)


def folders_f(values=None):
    """{folder: its parts}"""
    return {'/'.join(folder): sorted(name for _kind, name in parts) for folder, parts in (values or panel.model.values).folders.parts.items()}


def copy_f(place, *answers):
    """File > Save copy with files…; what GRIM says then."""
    menu_186(panel.save_copy_action, place, answers=answers)
    return panel.status_label.text()


def by_mouse_f(action, *files):
    """Click File, and then an entry of its menu, as a person does."""
    from PySide6.QtCore import QTimer
    menu = panel.file_button.menu()
    p.files.extend(str(each) for each in files)
    chosen = []

    def choose():
        QTest.mouseClick(menu, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, menu.actionGeometry(action).center())
        chosen.append(action.text())
    QTimer.singleShot(300, choose)
    QTest.mouseClick(panel.file_button, Qt.MouseButton.LeftButton)
    p.pump(lambda: bool(chosen), 20, 'the File menu')
    settle(); wait_160()
    p.files.clear()


# ---- a name that is still being typed ---------------------------------------

def typed_f():
    in_front(window); settle()                          # else a click takes the keyboard from no field
    place = rocket_170('typed')
    click_f(('point', 'Latch')); folder_f('Fasteners', holding=True)
    vehicle = panel.save_recipe_path(place / 'typed.assembly.json')

    def half(name):
        """Type a name without Enter, and leave the pointer in the field."""
        click_f(('folder', (list(folders_f())[0],)))
        panel.folder_name.setFocus(); p.pump()
        QTest.keyClick(panel.folder_name, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
        QTest.keyClicks(panel.folder_name, name); p.pump()

    half('Bolts')
    by_mouse_f(panel.save_vehicle_action)
    kept_ = folders_f(read_186(vehicle).values)
    say(list(kept_) == ['Bolts'], f'File > Save while a name is typed: saved {kept_}, in the tab {folders_f()}, title {told_186()["title"]!r}')
    settle()
    half('Screws')
    by_mouse_f(panel.save_copy_action, place / 'a copy')
    said = panel.status_label.text()
    there = there_186(place / 'a copy')
    say(any(each.startswith('Screws/') for each in there), f'Save copy with files… while a name is typed: {sorted({each.split("/")[0] for each in there if "/" in each})}, {said!r}')
    half('Nuts')
    QTest.mouseClick(panel.build_button, Qt.MouseButton.LeftButton); settle(); wait_160()
    kept_ = folders_f(read_186(panel._recipe_path).values)
    say(list(kept_) == ['Nuts'], f'Build vehicle while a name is typed: saved {kept_}, in the tab {folders_f()}, {told_186()["below"]!r}, {told_186()["title"]!r}')
    half('Washers')
    asked_186.clear(); answers_186[:] = ['Save']
    closed = panel.request_close(); settle()
    kept_ = folders_f(read_186(panel._recipe_path).values)
    say(list(kept_) == ['Washers'] or len(asked_186) == 1, f'GRIM is closed while a name is typed: closes {closed}, asked {[each[2] for each in asked_186]}, saved {kept_}')
    panel._recipe_dirty = False


# ---- a result from before a change ------------------------------------------

def field_f(path):
    return field_again(path)


def stale_f():
    place = rocket_170('stale')
    say(build_186() and (place / 'rocket_vehicle.grim').is_file(), f'built: {told_186()}')
    first = field_f(place / 'rocket_vehicle.grim')
    said = copy_f(place / 'fresh')
    say((place / 'fresh/rocket_vehicle.grim').is_file(), f'a copy right after the build has the result: {said!r}')
    # The inlet is solved again by another program, and GRIM comes to the front.
    louder_f(place / 'inlet.grim', 3.)
    activate(); wait_160()
    say(not told_186()['title'].endswith('(not saved)'), f'the inlet was solved again: {told_186()}')
    said = copy_f(place / 'after a change')
    held = (place / 'after a change/rocket_vehicle.grim').is_file()
    say(not held, f'a copy then: the result from before is in it: {held}; {said!r}')
    panel.save_vehicle_action.trigger(); settle(); wait_160()
    reopened_f('saved after the change', panel._recipe_path, False)
    # The same without GRIM having looked at the files again: the change comes while its window is in front, and the copy is the next click.
    panel._recipe_dirty = False
    say(build_186('Yes'), f'built again: {told_186()}')
    louder_f(place / 'inlet.grim', 1 / 3.)
    said = copy_f(place / 'not noticed')
    held = (place / 'not noticed/rocket_vehicle.grim').is_file()
    say(not held, f'a copy right after a change that GRIM has not looked for yet: the result from before is in it: {held}; {said!r}')
    if held:
        reopened_f('that copy', place / 'not noticed/rocket_vehicle.assembly.json', False)
    # The same with Save in place of a copy.
    panel.load_recipe_path(place / 'rocket_vehicle.assembly.json'); settle(); wait_160()
    say(build_186('Yes'), f'built again: {told_186()}')
    louder_f(place / 'inlet.grim', 2.)
    panel.save_vehicle_action.trigger(); settle(); wait_160()
    reopened_f('saved right after a change that GRIM has not looked for yet', panel._recipe_path, False)
    # A part is solved again while the build runs.
    panel._recipe_dirty = False
    before = field_f(place / 'rocket_vehicle.grim')
    quiet_154(lambda: panel.build_button.click())
    p.pump(lambda: panel.job_is_running(), 20, 'the build to begin')
    time.sleep(.02)
    louder_f(place / 'inlet.grim', .5)
    settle(); wait_160()
    print(f'    a part was solved again while the build ran: {told_186()}, its result counts as current: {bool(panel._result_files())}')
    panel._recipe_dirty = False
    # Another result file of the same name is put in place of the built one.
    panel.load_recipe_path(place / 'rocket_vehicle.assembly.json'); settle(); wait_160()
    say(build_186('Yes'), f'built once more: {told_186()}')
    shutil_186.copy(place / 'rocket.grim', place / 'rocket_vehicle.grim')
    said = copy_f(place / 'another result')
    held = (place / 'another result/rocket_vehicle.grim').is_file()
    say(not held, f'the result was replaced by another file: it is in the copy: {held}; {said!r}')
    panel._recipe_dirty = False


def tab_f():
    """The body is solved again in another tab of the same window, which stays in front all the time."""
    place = rocket_170('another tab')
    here = window.main_tabs.currentIndex()
    solver = [window.main_tabs.tabText(at).startswith('PO') for at in range(window.main_tabs.count())].index(True)
    say(build_186() and (place / 'rocket_vehicle.grim').is_file(), f'built: {told_186()["bar"]}')
    window.main_tabs.setCurrentIndex(solver); settle()
    louder_f(place / 'rocket.grim', 2.)
    window.main_tabs.setCurrentIndex(here); settle(); wait_160()
    said = told_186()
    say(not said['bar'].startswith('Done'), f'the body was solved again in another tab, and the Assembly tab is shown again: {said}')
    if hasattr(panel, 'save_copy_action'):
        said = copy_f(place / 'copy')
        held = (place / 'copy/rocket_vehicle.grim').is_file()
        say(not held, f'a copy then: the result from before is in it: {held}; {said!r}')
        panel.save_vehicle_action.trigger(); settle(); wait_160()
        reopened_f('saved then', panel._recipe_path, False)
    panel._recipe_dirty = False


def louder_f(path, factor):
    """Solve a file again: another field at another time."""
    held = dict(np.load(path, allow_pickle=False))
    held['rcs_complex'] = held['rcs_complex'] * factor
    for key in ('rcs_power', 'rcs'):
        if key in held:
            held[key] = held[key] * factor ** 2
    time.sleep(.03)
    with open(path, 'wb') as file:
        np.savez(file, **held)


def reopened_f(what, vehicle, wanted):
    """Open a saved vehicle: does GRIM take the result that is there as that of the vehicle?"""
    panel._recipe_dirty = False
    panel.load_recipe_path(vehicle); settle(); wait_160()
    say(bool(panel._result_files()) == wanted, f'{what}, opened again: its result counts as current: {bool(panel._result_files())}; {told_186()["below"]!r}')


# ---- the folder of a part ---------------------------------------------------

def kept_f():
    place = rocket_170('kept')
    for key, name in ((('piece', 'Inlet'), 'Intake'), (('point', 'Latch'), 'Fasteners'), (('line', 'joint'), 'Upper lines')):
        click_f(key); folder_f(name, holding=True)
    first = dict(Intake=['Inlet'], Fasteners=['Latch'], **{'Upper lines': ['joint']})
    say(folders_f() == first, f'one folder for each: {rows_f()}')

    def same(what, wanted=first):
        say(folders_f() == wanted, f'{what}: {folders_f()}' + ('' if folders_f() == wanted else f' INSTEAD OF {wanted}'))
    newer(place / 'latches.csv'); newer(place / 'inlet.grim'); activate(); wait_160()
    same('files were written again')
    click_f(('body', ''))
    quiet_154(drop, ['kept/latch.grim', 'kept/latches.csv']); wait_160()
    same('the latch and its points dropped again beside the list')
    quiet_154(drop, ['kept/joint.csv']); wait_160()
    same('the CSV of the joint dropped again')
    quiet_154(drop, ['kept/inlet.grim']); wait_160()
    same('the inlet dropped again')
    # A name on the page of a part.
    click_f(('piece', 'Inlet'))
    edit = panel.piece_page.name_edit
    edit.setFocus(); QTest.keyClick(edit, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
    QTest.keyClicks(edit, 'Top inlet'); QTest.keyClick(edit, Qt.Key.Key_Return); settle(); wait_160()
    same('the inlet got another name', {**first, 'Intake': ['Top inlet']})
    say(rows_f()[rows_f().index('/Intake') + 1].startswith('>Top inlet'), f'{rows_f()}')
    # Removed, and another part of the same name later.
    click_f(('line', 'joint'))
    panel.remove_part_button.click(); settle(); wait_160()
    same('the joint was removed', {**first, 'Intake': ['Top inlet'], 'Upper lines': []})
    click_f(('body', ''))
    quiet_154(drop, ['kept/joint.grim', 'kept/joint.csv']); wait_160()
    same('and added again with the body selected', {**first, 'Intake': ['Top inlet'], 'Upper lines': []})
    print('   ', rows_f())
    vehicle = panel.save_recipe_path(place / 'kept.assembly.json')
    before = rows_f()
    panel.load_recipe_path(vehicle); settle(); wait_160()
    say([each.rstrip('*') for each in rows_f()] == [each.rstrip('*') for each in before], f'saved and opened: {rows_f()}')
    panel._recipe_dirty = False


# ---- check boxes, eyes, several rows ----------------------------------------

def many_f(folder='many'):
    """The rocket with six latches and lines more, all with files of their own."""
    place = rocket_170(folder)
    for number, (name, dy) in enumerate((('Left latch', 1.), ('Right latch', 2.), ('Rear latch', 3.))):
        (place / f'{name}.csv').write_text('x,y,z,angle\n' + '\n'.join(
            f'{x},{round(float(y) - dy, 4)},{z},{a}' for x, y, z, a in latch_rows[:number + 1]) + '\n', encoding='utf-8')
        with_field(place / 'latch.grim', place / f'{name}.grim', lambda field, share=.5 + number: share * field)
        quiet_154(add_it, [f'{folder}/{name}.grim', f'{folder}/{name}.csv'], name)
    wait_160()
    return place


def used_f():
    return {part.name: part.used for part in panel.vehicle_parts() if part.name}


def box_f(key):
    item = table_f.item(at_f(key), 0)
    return item.checkState() if item.flags() & Qt.ItemFlag.ItemIsUserCheckable else None


def hidden_f():
    return sorted(name for _kind, name in panel.part_eyes.hidden())


def marked_f():
    place = many_f()
    print('   ', rows_f(), used_f())
    left, right, rear, latch = (('point', name) for name in ('Left_latch', 'Right_latch', 'Rear_latch', 'Latch'))
    click_f(left); click_f(rear, Qt.KeyboardModifier.ShiftModifier)
    folder_f('Fasteners', holding=True)
    click_f(right); folder_f('Size two', holding=True)
    two, all_ = ('folder', ('Fasteners', 'Size two')), ('folder', ('Fasteners',))
    say(folders_f() == {'Fasteners': ['Left_latch', 'Rear_latch'], 'Fasteners/Size two': ['Right_latch']}, f'{rows_f()}')
    # A check box with the mouse.
    def press_box(key):
        item = table_f.item(at_f(key), 0)
        table_f.scrollToItem(item); p.pump()
        where = table_f.visualItemRect(item)
        QTest.mouseClick(table_f.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, Spot(where.left() + 10, where.center().y()))
        settle(); wait_160()
    press_box(two)
    say(used_f()['Right_latch'] == 0 and used_f()['Left_latch'] == 2 and box_f(all_) == Qt.CheckState.PartiallyChecked, f'the inner folder unchecked: {used_f()}, the outer box {box_f(all_)}')
    press_box(all_)
    say({used_f()[name] for name in ('Left_latch', 'Right_latch', 'Rear_latch')} == {2}, f'the outer one pressed, which was partly checked: {used_f()}')
    press_box(all_)
    say({used_f()[name] for name in ('Left_latch', 'Right_latch', 'Rear_latch')} == {0} and used_f()['Latch'] == 2, f'and once more: {used_f()}')
    press_box(left)
    say(box_f(all_) == Qt.CheckState.PartiallyChecked and box_f(two) == Qt.CheckState.Unchecked, f'one of them checked: {used_f()}, boxes {box_f(all_)}, {box_f(two)}')
    # What is built is that of the parts that are checked, whatever the folder says.
    say(build_186(), f'built with these: {told_186()["bar"]}')
    first = field_f(place / 'rocket_vehicle.grim')
    plain = place / 'without folders'; plain.mkdir()
    panel._remove_folder(('Fasteners', 'Size two')); panel._remove_folder(('Fasteners',)); settle()
    say(folders_f() == {}, f'both folders removed: {rows_f()}')
    panel.output_picker.set_path(str(plain / 'again.grim')); panel._output_path_changed(); settle()
    say(build_186() and same_170(first, field_f(plain / 'again.grim')), f'the same result without the folders: {told_186()["bar"]}')
    # Eyes. That of a part that is unchecked is off, as the view does not show it.
    for name in ('Right_latch', 'Rear_latch'):
        check_part(name, True)
    click_f(left); click_f(rear, Qt.KeyboardModifier.ShiftModifier); folder_f('Fasteners', holding=True)
    click_f(right); folder_f('Size two', holding=True)

    def eye(key):
        p.pump(lambda: table_f.cellWidget(at_f(key), 5).isEnabled(), 30, 'the view, which the eye needs')
        QTest.mouseClick(table_f.cellWidget(at_f(key), 5), Qt.MouseButton.LeftButton); settle()
    eye(two)
    say(hidden_f() == ['Right_latch'], f'the eye of the inner folder: hidden {hidden_f()}')
    eye(all_); outer = hidden_f(); eye(all_)
    say(outer == ['Left_latch', 'Rear_latch', 'Right_latch'] and hidden_f() == [], f'that of the outer one: hidden {outer}, then {hidden_f()}')
    # A closed folder keeps the selected part in view when it is picked in the 3-D view, and closing takes the selection along.
    click_f(right); click_f(all_, arrow=True)
    say(rows_f().count('+/Fasteners*') == 1, f'closed while a part in it is selected: {rows_f()}')
    panel.pick_part('point', 'Right_latch'); settle()
    say('>>Right latch*' in rows_f(), f'the part is picked in the view: {rows_f()}')
    # A folder into itself, into its own, beside itself.
    before = folders_f()
    for to in (all_, two, right, left):
        drag_f(all_, to)
        say(folders_f() == before, f'the outer folder dragged on {to[1]}: {rows_f()}')
    # All rows at once, the body too, into the inner folder.
    click_f(('body', '')); click_f(('line', 'joint'), Qt.KeyboardModifier.ShiftModifier)
    said = menu_f()
    print('    all rows marked, the menu:', said)
    drag_f(latch, two)
    say(folders_f() == before or sorted(sum(folders_f().values(), [])) == sorted(name for name in used_f()), f'all rows dragged into the inner folder: {rows_f()}')
    print('   ', rows_f(), folders_f())
    panel._recipe_dirty = False


# ---- random use of the list, against a plain tree ----------------------------

class Tree_f:
    """A folder of my own with the folders and parts in it."""

    def __init__(self, name='', folders=(), parts=()):
        self.name, self.folders, self.parts = name, list(folders), list(parts)

    def find(self, path):
        here = self
        for name in path:
            here = next(each for each in here.folders if each.name == name)
        return here

    def free(self, name):
        used, unique, number = {each.name.casefold() for each in self.folders}, name, 2
        while unique.casefold() in used:
            unique, number = f'{name} {number}', number + 1
        return unique

    def all(self, outer=()):
        return [place for each in self.sorted() for place in ((*outer, each.name), *each.all((*outer, each.name)))]

    def sorted(self):
        import re
        return sorted(self.folders, key=lambda each: [int(text) if text.isdigit() else text for text in re.split(r'(\d+)', each.name.casefold())])

    def held(self):
        return self.parts + [part for each in self.folders for part in each.held()]

    def without(self, some):
        self.parts = [part for part in self.parts if part not in some]
        for each in self.folders:
            each.without(some)

    def rows(self, order, closed, depth=0, outer=()):
        found = []
        for each in self.sorted():
            place = (*outer, each.name)
            found.append('>' * depth + '+' * (place in closed) + '/' + each.name)
            if place not in closed:
                found += each.rows(order, closed, depth + 1, place)
        return found + ['>' * depth + order[key] for key in order if key in self.parts]


def random_f(count=60):
    rng = random.Random(int(os.environ.get('SEED', 1)))
    place = many_f('random')
    if rng.random() < .5:                       # the second half of the parts comes with another kind of file
        panel.output_picker.set_path(str(place / 'out.grim')); panel._output_path_changed(); settle()
    say(build_186('Yes'), f'built first: {told_186()["bar"]}')
    result = Path(panel.output_picker.path())
    first = field_f(result)
    NAMES = ['A', 'B', 'a', 'Size 2', 'Size 10', 'Fasteners & bolts', 'Upper lines', 'x' * 70]
    tree, closed = Tree_f(parts=[part.key for part in panel.vehicle_parts()[1:]]), set()
    on = {part.key: True for part in panel.vehicle_parts()[1:]}
    steps, clean = 0, panel._recipe_path is not None
    story = []

    def labels():
        return {part.key: part.label for part in panel.vehicle_parts()[1:]}

    def chosen():
        return [panel._shown_rows[row][0].key for row in table_f.marked_rows()]

    def moved(what, to):
        """In my tree: these rows into a folder, as the guide says."""
        folders_ = [key[1] for key in what if key[0] == 'folder']
        folders_ = [each for each in folders_ if not any(each != other and each[:len(other)] == other for other in folders_)]
        parts_ = [key for key in what if key[0] not in ('folder', 'body') and not any(key in tree.find(each).held() for each in folders_)]
        for each in folders_:
            if to[:len(each)] == each or each[:-1] == to:
                continue
            home, own, goal = tree.find(each[:-1]), tree.find(each), tree.find(to)
            home.folders.remove(own)
            before, own.name = each, goal.free(own.name)
            goal.folders.append(own)
            follow(before, (*to, own.name))
        tree.without(parts_)
        tree.find(to).parts += parts_

    def follow(before, now):
        for each in list(closed):
            if each[:len(before)] == before:
                closed.discard(each); closed.add((*now, *each[len(before):]))

    def opened(folder):
        for depth in range(1, len(folder) + 1):
            closed.discard(folder[:depth])

    bad = 0
    while steps < count:
        keys = [part.key for part, _depth, _closed in panel._shown_rows]
        places = tree.all()
        kind = rng.choice(['click', 'click', 'shift', 'control', 'drag', 'drag', 'drag', 'new', 'around', 'name', 'name', 'to', 'to', 'close', 'close', 'keys',
                           'remove', 'use', 'use', 'save', 'build', 'part name', 'gone'])
        what = ''
        if kind in ('click', 'shift', 'control'):
            key = rng.choice(keys)
            click_f(key, *{'shift': [Qt.KeyboardModifier.ShiftModifier], 'control': [Qt.KeyboardModifier.ControlModifier]}.get(kind, []))
            what = f'{kind} {key}'
        elif kind == 'drag':
            marked = chosen()
            key = rng.choice(marked) if marked and rng.random() < .7 else rng.choice(keys)
            to = rng.choice([*keys, None])
            what_ = marked if key in marked else [key]
            taken = drag_f(key, to)
            what = f'drag {what_} to {to}: {taken}'
            if key == ('body', '') and what_ == [key]:
                say(not taken, f'the body is not dragged: {taken}') if taken else None
            elif taken and all(each == ('body', '') for each in what_):
                pass
            elif taken:
                goal = to[1] if to and to[0] == 'folder' else next((each for each in places if to in tree.find(each).parts), ()) if to else ()
                moved(what_, goal)
        elif kind == 'new' and len(places) < 9:
            marked = chosen()
            before = set(panel.model.values.folders.parts)
            selected = panel._selected_part
            outer = selected[1] if selected[0] == 'folder' else next((each for each in places if selected in tree.find(each).parts), ())
            panel.add_part_actions['folder'].trigger(); settle()
            name = tree.find(outer).free('New folder')
            tree.find(outer).folders.append(Tree_f(name)); opened((*outer, name))
            what = f'new folder in {outer}'
            if rng.random() < .8:
                kind, typed = 'name', rng.choice(NAMES)
                named((*outer, name), typed, tree, follow, NAMES)
                what += f' named {typed}'
        elif kind == 'around' and len(places) < 9 and any(key[0] != 'body' for key in chosen()) and 'Move to' in menu_f():
            marked = chosen()
            homes = [key[1][:-1] if key[0] == 'folder' else next((each for each in places if key in tree.find(each).parts), ()) for key in marked if key[0] != 'body'
                     and not any(other[0] == 'folder' and other != key and (key[1][:len(other[1])] == other[1] if key[0] == 'folder' else key in tree.find(other[1]).held()) for other in marked)]
            outer = os.path.commonprefix(homes)
            outer = tuple(outer)
            menu_f('Move to', 'New folder')
            name = tree.find(outer).free('New folder')
            tree.find(outer).folders.append(Tree_f(name)); opened((*outer, name))
            moved(marked, (*outer, name))
            what = f'new folder around {marked} in {outer}'
        elif kind == 'name' and panel._selected_part[0] == 'folder':
            folder, typed = panel._selected_part[1], rng.choice(NAMES)
            named(folder, typed, tree, follow, NAMES)
            what = f'{folder} named {typed}'
        elif kind == 'to':
            offered = menu_f().get('Move to', [])
            marked = chosen()
            offered = [each for each in offered if each != 'New folder' or 0]
            if not offered:
                continue
            text = rng.choice(offered)
            goal = () if text == 'No folder' else tuple(text.split(' › '))
            menu_f('Move to', text)
            moved(marked, goal)
            what = f'{marked} moved with the menu to {goal}'
        elif kind == 'close' and places:
            shown = [key for key in keys if key[0] == 'folder']
            key = rng.choice(shown)
            click_f(key, arrow=True)
            closed.symmetric_difference_update({key[1]})
            what = f'arrow of {key}'
        elif kind == 'keys' and panel._selected_part[0] == 'folder' and panel._selected_part in keys:
            click_f(panel._selected_part)
            left = rng.random() < .5
            QTest.keyClick(table_f, Qt.Key.Key_Left if left else Qt.Key.Key_Right); settle()
            (closed.add if left else closed.discard)(panel._selected_part[1])
            what = f'{"left" if left else "right"} on {panel._selected_part}'
        elif kind == 'remove' and panel._selected_part[0] == 'folder':
            folder = panel._selected_part[1]
            panel.remove_part_button.click(); settle()
            home, own = tree.find(folder[:-1]), tree.find(folder)
            clash = any(each.name.casefold() == folder[-1].casefold() for each in own.folders)
            home.folders.remove(own); home.parts += own.parts
            for each in own.sorted():
                each.name = home.free(each.name); home.folders.append(each)
            for each in list(closed):
                if each[:len(folder)] == folder:
                    closed.discard(each)
            what = f'{folder} removed' + (', which has one of its own name in it' if clash else '')
        elif kind == 'use':
            key = rng.choice([key for key in keys if key[0] != 'body'])
            item = table_f.item(at_f(key), 0)
            if not item.flags() & Qt.ItemFlag.ItemIsUserCheckable:
                continue
            now = item.checkState() != Qt.CheckState.Checked
            item.setCheckState(Qt.CheckState.Checked if now else Qt.CheckState.Unchecked); settle(); wait_160()
            for each in (tree.find(key[1]).held() if key[0] == 'folder' else [key]):
                on[each] = now
            what = f'use of {key} {now}'
        elif kind == 'save':
            vehicle = panel.save_recipe_path(place / f'random {rng.randint(1, 3)}.assembly.json')
            panel.load_recipe_path(vehicle); settle(); wait_160()
            closed.clear()
            what = 'saved and opened'
        elif kind == 'build' and rng.random() < .4 and any(on.values()):
            built_ = build_186('Yes', 'Yes')
            what = f'built: {told_186()["bar"][:60]}'
            if built_ and all(on.values()):
                same = same_170(field_f(panel.output_picker.path()), first)
                say(same, f'the result with folders {rows_f()} is that without: {same}')
        elif kind == 'part name' and panel._selected_part[0] == 'piece':
            before = panel._selected_part
            name = rng.choice(['Inlet', 'Top inlet', 'inlet 2'])
            edit = panel.piece_page.name_edit
            edit.setFocus(); QTest.keyClick(edit, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
            QTest.keyClicks(edit, name); QTest.keyClick(edit, Qt.Key.Key_Return); settle(); wait_160()
            home = next((tree.find(each) for each in places if before in tree.find(each).parts), tree)
            home.parts = [('piece', name) if each == before else each for each in home.parts]
            on[('piece', name)] = on.pop(before)
            what = f'{before} named {name}'
        else:
            continue
        steps += 1
        story.append(what)
        # What is selected is always listed.
        kind_, name_ = panel._selected_part
        if kind_ == 'folder':
            opened(name_[:-1])
        elif kind_ not in ('body', 'review'):
            opened(next((each for each in tree.all() if panel._selected_part in tree.find(each).parts), ()))
        wanted = ['Body (estimate)', *tree.rows(labels(), closed)]
        shown = [each.rstrip('*') for each in rows_f()]
        used_ = {part.key: part.used for part in panel.vehicle_parts()[1:]}
        fits = shown == wanted and used_ == {key: 2 if value else 0 for key, value in on.items()}
        boxes_ = all(box_f(('folder', each)) == (
            None if not tree.find(each).held() else {2: Qt.CheckState.Checked, 0: Qt.CheckState.Unchecked, 1: Qt.CheckState.PartiallyChecked}[
                2 if all(on[key] for key in tree.find(each).held()) else 1 if any(on[key] for key in tree.find(each).held()) else 0])
            for each in tree.all() if ('folder', each) in [part.key for part, _d, _c in panel._shown_rows])
        lines = [table_f.item(row, 2).text() for row in range(table_f.rowCount())]
        counted = all(lines[at_f(('folder', each))] == ((f'{len(tree.find(each).held())} part' + 's' * (len(tree.find(each).held()) != 1)) if tree.find(each).held() else 'empty')
                      for each in tree.all() if ('folder', each) in [part.key for part, _d, _c in panel._shown_rows])
        if not (fits and boxes_ and counted):
            bad += 1
            say(False, f'step {steps}, {what}:\n     shown  {shown}\n     wanted {wanted}\n     used {used_} {on}, boxes {boxes_}, counts {counted}, closed {closed}\n     before that: {story[-4:-1]}')
            tree = as_shown_f(); on = {key: value == 2 for key, value in used_.items()}
            closed = set(panel._closed_folders)
            if bad > 3:
                break
    print(f'    {steps} steps, {bad} differ, at the end {rows_f()}')
    panel._recipe_dirty = False


def named(folder, typed, tree, follow, _names):
    """Type this name on the page of the folder; my tree takes it if it is free."""
    name_f(typed)
    home, own = tree.find(folder[:-1]), tree.find(folder)
    if typed.casefold() not in {each.name.casefold() for each in home.folders if each is not own}:
        own.name = typed
        follow(folder, (*folder[:-1], typed))


def as_shown_f():
    """My tree as GRIM has the folders now, to go on after a difference."""
    tree, folders_ = Tree_f(), panel.model.values.folders
    for place_ in folders_.all():
        tree.find(place_[:-1]).folders.append(Tree_f(place_[-1], parts=folders_.parts[place_]))
    tree.parts = [part.key for part in panel.vehicle_parts()[1:] if part.key not in tree.held()]
    return tree


# ---- a copy of the vehicle with all its files -------------------------------

def digest_f(path):
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def content_f(values):
    """All that a vehicle holds, with each file by its content."""
    from dataclasses import asdict

    def plain_f(value):
        if isinstance(value, dict):
            return {str(key): plain_f(each) for key, each in value.items()}
        if isinstance(value, (list, tuple, set, frozenset)):
            return [plain_f(each) for each in value]
        if isinstance(value, str) and os.path.isabs(value):
            return digest_f(value) if Path(value).is_file() else f'not there: {Path(value).name}'
        return value
    found = {key: plain_f(value) for key, value in asdict(values).items() if key not in ('output_grim', 'base_dir', 'folders')}
    found['folders'] = values.folders.saved()
    return found


def files_f(values):
    """Every file that a vehicle names."""
    from GRIM_Backend.assembly.recipe import all_files
    return all_files(values)


def checked_copy_f(what, place, missing=()):
    """A copy against the vehicle in the tab: everything in it, nothing from outside, each file in the folder of its part."""
    place = Path(place)
    vehicles = [path for path in place.glob('*.assembly.json')]
    if len(vehicles) != 1:
        say(False, f'{what}: {len(vehicles)} vehicles in {there_186(place) if place.is_dir() else "no folder"}; {panel.status_label.text()!r}')
        return None
    loaded = read_186(vehicles[0])
    outside = [path for path in files_f(loaded.values) if not Path(path).resolve().is_relative_to(place.resolve())]
    before, now = content_f(panel.model.values), content_f(loaded.values)
    differ = [key for key in before if before[key] != now[key]]
    named_ = {Path(path).resolve() for path in files_f(loaded.values)}
    spare = [name for name in there_186(place) if (place / name).resolve() not in named_ and not name.endswith('.assembly.json')]
    results = [name for name in spare if '/' not in name and name.endswith('.grim')]
    good = sorted(Path(path).name for path in outside) == sorted(missing) and not differ and spare == results and len(results) in (0, 2)
    say(good, f'{what}: {len(there_186(place))} files in {sorted({name.rpartition("/")[0] or "." for name in there_186(place)})}' + ('' if good else
        f'; outside {outside}, different {[(key, before[key], now[key]) for key in differ]}, not needed {spare}'))
    return vehicles[0]


def where_f(place, vehicle):
    """{part: the folder of its response in the copy}"""
    from GRIM_Backend.assembly.vehicle_copy import files_of_parts
    loaded = read_186(vehicle)
    return {key[1]: [str(Path(path).resolve().parent.relative_to(place.resolve())).replace(os.sep, '/') for path in paths if path] for key, paths in files_of_parts(loaded.values)}


def copies_f():
    place = many_f('copies')
    click_f(('point', 'Left_latch')); folder_f('Fasteners', holding=True)
    click_f(('point', 'Right_latch')); menu_f('Move to', 'Fasteners')
    click_f(('point', 'Right_latch')); folder_f('Size 2', holding=True)
    click_f(('line', 'joint')); folder_f('Upper lines', holding=True)
    click_f(('body', '')); folder_f('Nothing in it')
    # Never saved, never built.
    said = copy_f(place / 'first')
    vehicle = checked_copy_f('a vehicle that was never saved', place / 'first')
    say(told_186()['title'] == 'New vehicle' and 'rocket' in vehicle.name, f'{vehicle.name}: {said!r}, the tab still has {told_186()["title"]!r}')
    print('   ', where_f(place / 'first', vehicle))
    say(build_186(), f'built: {told_186()["bar"]}')
    result = field_f(place / 'rocket_vehicle.grim')
    copy_f(place / 'second')
    vehicle = checked_copy_f('after a build', place / 'second')
    say((place / 'second/rocket_vehicle.grim').is_file() and (place / 'second/rocket_parts.grim').is_file(), f'with the result: {there_186(place / "second")[-4:]}')
    print('    Recent:', recent_186())
    # The first files are gone, the copy was moved: it opens, and builds the same.
    away = D / 'moved elsewhere'
    shutil_186.move(place / 'second', away)
    kept_away = D / 'the first files'
    place.rename(kept_away)
    panel._recipe_dirty = False
    panel.load_recipe_path(away / vehicle.name); settle(); wait_160()
    say(told_186()['bar'].startswith('Ready') and not panel.files_to_find() and bool(panel._result_files()), f'moved and opened without the first files: {told_186()}, {rows_f()}')
    out = Path(panel.output_picker.path())
    say(out.parent.resolve() == away.resolve(), f'its result goes to {out.name} in the copy: {out.parent.resolve() == away.resolve()}')
    out.unlink(); (away / 'rocket_parts.grim').unlink()
    say(build_186() and same_170(result, field_f(out)), f'built there: {told_186()["bar"]}, the same result {same_170(result, field_f(out)) if out.is_file() else None}')
    say([each.rstrip('*') for each in rows_f()] == ['Body (estimate)', '/Fasteners', '>/Size 2', '>>Right latch', '>Left latch', '/Nothing in it', '/Upper lines', '>joint', 'Inlet', 'Latch', 'Rear latch'],
        f'the same folders: {rows_f()}')
    # A copy of the copy, into an empty folder that is there.
    (D / 'empty folder').mkdir()
    copy_f(D / 'empty folder')
    checked_copy_f('a copy of the copy, in an empty folder', D / 'empty folder')
    kept_away.rename(place)
    panel._recipe_dirty = False


def names_f():
    """Folders with names that a drive does not take as they are, equal names, and files of equal names."""
    place = many_f('names')
    (place / 'more').mkdir()
    for name in ('latch.grim', 'latches.csv'):                      # another part from files of the same names
        shutil_186.copy(place / name, place / 'more' / name)
    louder_f(place / 'more/latch.grim', .3)
    (place / 'more/latches.csv').write_text('x,y,z,angle\n3.40955,12.,1.9685,90\n', encoding='utf-8')
    quiet_154(add_it, ['names/more/latch.grim', 'names/more/latches.csv'], 'Second'); wait_160()
    keys = [part.key for part in panel.vehicle_parts()[1:]]
    print('   ', rows_f())
    ODD = ['CON', 'a/b', 'a?b', 'A*B', 'dots...', '..', '.', 'Body', 'parts', 'PARTS', 'rocket_vehicle.grim', 'rocket_vehicle.assembly.json', 'Café 部品 Δ', '<b>x</b>', 'nul.txt', 'COM1',
           'tab\tin it', '..\\..\\up', '../../up', 'Latch.grim', 'latches.csv', 'x' * 120, 'C:', ' ', 'latch', '%TEMP%', "it's", '"quoted"', 'a & b', '-', 'CONIN$', 'aux .txt', 'Aux. panels', 'Ⅷ', 'ß', 'SS']
    rng = random.Random(int(os.environ.get('SEED', 1)))
    from GRIM_Backend.assembly.folders import PartFolders
    for turn in range(int(os.environ.get('TURNS', 14))):
        folders_, made_ = PartFolders(), [()]
        for name in rng.sample(ODD, 9):
            outer = rng.choice(made_)
            if name.strip() and len(outer) < 4:
                made_.append(folders_.add((*outer, folders_.free_name(name.strip(), outer))))
        for key in keys:
            folders_.put([key], rng.choice(made_))
        panel.model.values.folders = folders_
        panel._forget_folder_view(); panel._refresh_vehicle_ui(); settle()
        name = f'copy {turn}'
        said = copy_f(place / name)
        vehicle = checked_copy_f(f'{[("/".join(each)) for each in folders_.all()]}', place / name)
        if vehicle is None:
            continue
        homes = where_f(place / name, vehicle)
        # Each part's file is in the folder of its own part, unless an earlier part has the same file.
        flat_ = {}
        for key in keys:
            flat_.setdefault(folders_.of(key), set()).update(homes[key[1]])
        shared_ = [(one, other, flat_[one] & flat_[other]) for one in flat_ for other in flat_ if one < other and flat_[one] & flat_[other]
                   and not {each[0].casefold() for each in (one, other) if each} & {'body', 'parts'}]
        say(not shared_ and all(len(each) == 1 for each in flat_.values()), f'   each folder of the list has one of its own: {({"/".join(key): sorted(value) for key, value in flat_.items()})}' if shared_ else '   each folder of the list has one of its own')
        if any(part in '/'.join(there_186(place / name)) for part in '<>:"\\|?*'):
            say(False, f'   a name that Windows does not take: {there_186(place / name)}')
    panel._recipe_dirty = False


def lost_f():
    """Files that are not found, files that parts share, and a vehicle with hardly anything in it."""
    place = many_f('lost')
    quiet_154(add_it, ['lost/latch.grim', 'lost/Left latch.csv'], 'Shares'); wait_160()
    click_f(('point', 'Shares')); folder_f('Shared', holding=True)
    said = copy_f(place / 'shared')
    vehicle = checked_copy_f('two parts with the same response, two with the same CSV', place / 'shared')
    print('   ', where_f(place / 'shared', vehicle), said)
    names_ = {}
    for name in there_186(place / 'shared'):
        names_.setdefault(digest_f(place / 'shared' / name), []).append(name)
    twice = [each for each in names_.values() if len(each) > 1]
    say(not twice, f'no file is there twice: {twice}')
    for name in ('joint.csv', 'inlet.grim', 'rocket.stl'):
        (place / name).rename(place / f'{name}.away')
    activate(); wait_160()
    said = copy_f(place / 'without three')
    checked_copy_f('three files are not there', place / 'without three', missing=('joint.csv', 'inlet.grim', 'rocket.stl'))
    say('joint.csv' in said and 'inlet.grim' in said and 'rocket.stl' in said, f'said: {said!r}')
    panel._recipe_dirty = False
    panel.load_recipe_path(next((place / 'without three').glob('*.assembly.json'))); settle(); wait_160()
    print('    opened:', told_186(), panel.files_to_find())
    for name in ('joint.csv', 'inlet.grim', 'rocket.stl'):
        (place / f'{name}.away').rename(place / name)
    activate(); wait_160()
    say(not panel.files_to_find(), f'the files are back in their first place: {told_186()}')
    panel.clear_all(); settle()
    said = copy_f(D / 'nothing')
    print('    a vehicle with nothing in it:', repr(said), there_186(D / 'nothing') if (D / 'nothing').is_dir() else 'no folder')
    panel.base_picker.set_path(str(place / 'rocket.grim')); panel._base_path_changed() if hasattr(panel, '_base_path_changed') else None; settle(); wait_160()
    said = copy_f(D / 'body alone')
    print('    a body without a mesh:', repr(said), there_186(D / 'body alone') if (D / 'body alone').is_dir() else 'no folder')
    p.files.append(''); panel.save_copy_action.trigger(); settle(); wait_160()
    say(panel.status_label.text() == said, f'the window was canceled: {panel.status_label.text()!r}')
    panel._recipe_dirty = False


# ---- a copy that can't be made ----------------------------------------------

def failures_f():
    import errno
    import stat
    from GRIM_Backend.assembly import recipe as recipe_f, vehicle_copy as module
    place = rocket_170('failures')
    click_f(('point', 'Latch')); folder_f('Fasteners', holding=True)
    say(build_186(), f'built: {told_186()["bar"]}')
    title, recent = told_186()['title'], recent_186()

    def tried(what, target, left=(), word=''):
        """A copy that must fail: what GRIM says, and what is there then."""
        problems = len(p.problems)
        said = copy_f(target)
        errors = [str(each.get('error'))[-200:] for each in p.problems[problems:]]
        del p.problems[problems:]
        there = there_186(target) if os.path.isdir(target) else ('a file' if os.path.isfile(target) else None)
        good = there == left and not said.startswith('Saved') and bool(said) and not errors and word in said and 'Errno' not in said and 'WinError' not in said
        say(good, f'{what}: {said!r}; there now {there}' + (f'; errors {errors}' if errors else ''))
        say(told_186()['title'] == title and recent_186() == recent and panel.build_button.isEnabled(), f'   the tab is as before: {told_186()["title"]!r}, Recent {len(recent_186())}')
        activate()

    (D / 'there').mkdir(); (D / 'there/notes.txt').write_text('mine', encoding='utf-8')
    tried('a folder with a file in it', D / 'there', ['notes.txt'], 'there exists already')
    (D / 'a file').write_text('mine', encoding='utf-8')
    tried('the name of a file', D / 'a file', 'a file', 'exists already')
    say((D / 'a file').read_text(encoding='utf-8') == 'mine', 'the file is as it was')
    tried('in a folder that is not there', D / 'not there' / 'copy', None)
    with held_170(place / 'joint.csv'):
        tried('a file of the vehicle is held by another program', D / 'held', None, 'joint.csv')
    with held_170(place / 'rocket_vehicle.grim'):
        tried('the result is held by another program', D / 'held', None)
    closed = D / 'closed'; closed.mkdir()
    with private_170(closed):
        try:
            os.listdir(closed)
            print('    this user may enter it: nothing is tested here')
        except PermissionError:
            tried('in a folder without rights', closed / 'copy', None)
    # One that may be read, but not written, as a share with an archive.
    if REAL:
        print('      ', subprocess_170.run(['icacls', str(closed), '/deny', '*S-1-1-0:(WD,AD)'], capture_output=True, text=True).stdout.strip()[:120])
    else:
        closed.chmod(0o555)
    try:
        (closed / 'try').mkdir()
        (closed / 'try').rmdir()
        print('    this user may write in it: nothing is tested here')
    except PermissionError:
        tried('in a folder that may only be read', closed / 'copy', None, "GRIM can't write to")
    if REAL:
        print('      ', subprocess_170.run(['icacls', str(closed), '/remove:d', '*S-1-1-0'], capture_output=True, text=True).stdout.strip()[:120])
    else:
        closed.chmod(0o755)
    # The drive is full while the fourth file is written.
    copy_, count_ = shutil_186.copyfile, []

    def full(source_, target_, **more):
        count_.append(target_)
        if len(count_) >= stop_at:
            Path(target_).write_bytes(b'x' * 1000)
            raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC), str(target_))
        return copy_(source_, target_, **more)
    for stop_at in (1, 4, 8):
        for there in (False, True):
            target = D / f'full {stop_at} {there}'
            if there:
                target.mkdir()
            count_.clear()
            problems = len(p.problems)
            with mock.patch.object(shutil_186, 'copyfile', full):
                said = copy_f(target)
            left = there_186(target) if target.is_dir() else None
            del p.problems[problems:]
            say(left == ([] if there else None) and not said.startswith('Saved'), f'a full drive at file {stop_at}, the folder {"was there" if there else "is new"}: {said!r}; there now {left}')
            activate()
    # Files that are read-only, as on a disc or in an archive.
    for name in ('inlet.grim', 'rocket.stl'):
        os.chmod(place / name, stat.S_IREAD)
    stop_at = 4
    count_.clear()
    target = D / 'read only and full'
    with mock.patch.object(shutil_186, 'copyfile', full):
        said = copy_f(target)
    left = there_186(target) if target.is_dir() else None
    say(left is None, f'read-only files, and a full drive: {said!r}; there now {left}')
    activate()
    said = copy_f(D / 'read only')
    vehicle = checked_copy_f('read-only files', D / 'read only')
    panel._recipe_dirty = False
    panel.load_recipe_path(vehicle); settle(); wait_160()
    say(build_186('Yes'), f'that copy is built again: {told_186()["bar"]}')
    for name in ('inlet.grim', 'rocket.stl'):
        os.chmod(place / name, stat.S_IREAD | stat.S_IWRITE)
    # A place whose path is so long that Windows does not take the names in it.
    deep = D / ('d' * 100) / ('e' * 60)
    try:
        deep.mkdir(parents=True)
    except OSError as error:
        print('    not to be made:', error)
    else:
        said = copy_f(deep / 'a copy with a name that is as long as names are')
        target = deep / 'a copy with a name that is as long as names are'
        left = there_186(target) if target.is_dir() else None
        good = said.startswith('Saved') and left or left is None and not said.startswith('Saved')
        say(good, f'a path of {len(str(target))} characters: {said!r}; there now {len(left) if left is not None else None} files')
    panel._recipe_dirty = False


def large_f():
    """A copy that takes long, as from a slow network drive."""
    place = rocket_170('large')
    copy_, began = shutil_186.copyfile, []

    def slow(source_, target_, **more):
        time.sleep(.8)
        return copy_(source_, target_, **more)
    seen = []
    with mock.patch.object(shutil_186, 'copyfile', slow):
        p.files.append(str(place / 'slow'))
        started = time.time()
        panel.save_copy_action.trigger()
        back = time.time() - started
        print(f'    the window is back after {back:.2f} s: {panel.status_label.text()!r}, bar {panel.next_step_label.text()!r}')
        say(back < .5 and panel.job_is_running(), 'the copy goes on in the background')
        picture_186('copying')
        longest, last = 0., time.time()
        tried_ = False
        while panel.job_is_running() and time.time() - started < 60:
            App_f.processEvents(); time.sleep(.005)
            longest, last = max(longest, time.time() - last), time.time()
            if not tried_ and time.time() - started > 1.5:
                tried_ = True
                closes = panel.request_close()
                said = panel.status_label.text()
                enabled = {name: action.isEnabled() for name, action in (('Save', panel.save_vehicle_action), ('New', panel.new_vehicle_action), ('copy', panel.save_copy_action))}
                button = panel.build_button.isEnabled()
                rows_before = folders_f()
                last = time.time()
        settle()
    say(not closes and 'copied' in said, f'GRIM is closed meanwhile: closes {closes}, says {said!r}')
    say(not any(enabled.values()) and not button, f'the File menu meanwhile: {enabled}, Build {button}')
    say(longest < 1., f'the window answered all the time: at most {longest:.2f} s, in {time.time() - started:.1f} s')
    checked_copy_f('the slow copy', place / 'slow')
    say(panel.status_label.text().startswith('Saved slow'), f'{panel.status_label.text()!r}')
    panel._recipe_dirty = False


# ---- files dropped on the rows, and folders in scripts ----------------------

def drops_f():
    """Where the parts of dropped files go: the folder they are dropped on, that of the part they are dropped on, or the selected one."""
    place = many_f('drops')
    for name in 'abcdefgh':
        shutil_186.copy(place / 'latch.grim', place / f'{name}.grim')
        louder_f(place / f'{name}.grim', .1 + ord(name) / 500.)
        (place / f'{name}.csv').write_text(f'x,y,z,angle\n3.40955,{ord(name) - 90}.,1.9685,90\n', encoding='utf-8')
    click_f(('point', 'Latch')); folder_f('Fasteners', holding=True)
    click_f(('point', 'Left_latch')); folder_f('Upper', holding=True)
    fasteners, upper = ('folder', ('Fasteners',)), ('folder', ('Upper',))

    def dropped(names_, to, wanted, selected=('body', '')):
        click_f(selected)
        before = {key: folder for folder, parts in panel.model.values.folders.parts.items() for key in parts}
        had = {part.key for part in panel.vehicle_parts()}
        files_ = [f'drops/{name}.{end}' for name in names_ for end in ('grim', 'csv')]
        on, spot = (table_f.viewport(), spot_f(to)) if to else (space.scene_canvas, None)
        quiet_154(drop, files_, on, spot); wait_160()
        new = [part.key for part in panel.vehicle_parts() if part.key not in had]
        got = {panel.model.values.folders.of(key) for key in new}
        after = {key: folder for folder, parts in panel.model.values.folders.parts.items() for key in parts if key not in new}
        say(len(new) == len(names_) and got == {wanted} and after == before, f'{names_} dropped on {to[1] if to else "the view"} with {selected[1] or "the body"} selected: '
            f'{len(new)} new in {got}' + ('' if after == before else f'; others moved: {before} {after}'))

    dropped('a', fasteners, ('Fasteners',))
    dropped('bc', upper, ('Upper',), ('point', 'Latch'))
    dropped('d', ('point', 'Left_latch'), ('Upper',))
    dropped('e', ('body', ''), ())
    dropped('f', None, ('Fasteners',), ('point', 'Latch'))
    dropped('g', None, ())
    click_f(fasteners, arrow=True)
    dropped('h', fasteners, ('Fasteners',))
    print('   ', rows_f())
    # The result: a folder on which something else than a part's files is dropped.
    before = folders_f()
    quiet_154(drop, ['drops/rocket.grim'], table_f.viewport(), spot_f(upper)); wait_160()
    say(folders_f() == before and Path(panel.base_picker.path()).name == 'rocket.grim', f'the body dropped on a folder: {folders_f() == before}, {Path(panel.base_picker.path()).name}')
    saved_ = panel.save_recipe_path(place / 'saved.assembly.json')
    panel._recipe_dirty = False
    quiet_154(drop, ['drops/saved.assembly.json'], table_f.viewport(), spot_f(upper)); wait_160()
    say(folders_f() == before and told_186()['title'] == 'Vehicle: saved', f'a vehicle dropped on a folder: {told_186()["title"]!r}')
    panel._recipe_dirty = False


def scripts_f():
    """Folders in scripts, opened in the tab; odd values of folder."""
    from GRIM_Backend.assembly.headless import Vehicle
    place = rocket_170('scripts')
    first, _told = result_170(place, 'by hand.grim')
    made_ = Vehicle(place / 'rocket.grim', place / 'rocket.stl')
    made_.add_3d_part(place / 'inlet.grim', name='Inlet', folder='Top')
    made_.add_3d_part(place / 'latch.grim', place / 'latches.csv', name='Latch', folder=('Fasteners', 'Size one'))
    made_.add_line(place / 'joint.grim', place / 'joint.csv', folder=['FASTENERS', 'Lines'])
    made_.build(place / 'by script.grim', acknowledge_warnings=True)
    say(same_170(first, field_f(place / 'by script.grim')), 'a script with folders builds the same')
    panel._recipe_dirty = False
    panel.load_recipe_path(place / 'by script.assembly.json'); settle(); wait_160()
    say([each.rstrip('*') for each in rows_f()] == ['Body (estimate)', '/Fasteners', '>/Lines', '>>joint', '>/Size one', '>>Latch', '/Top', '>Inlet'], f'in the tab: {rows_f()}')
    say(bool(panel._result_files()), 'its result counts as that of the vehicle')
    for odd in ('', '  ', (), [], ('',), ('a', ''), ('a/b',), (' a ', ' b '), None, 3, ('a', 3)):
        made_ = Vehicle(place / 'rocket.grim', place / 'rocket.stl')
        try:
            made_.add_3d_part(place / 'inlet.grim', name='Inlet', folder=odd)
            print(f'    folder={odd!r}: {folders_f(made_.values)}')
        except Exception as error:
            print(f'    folder={odd!r}: {type(error).__name__}: {error}')
    # A damaged entry in the file of a vehicle.
    kept = json_186.loads((place / 'by script.assembly.json').read_text(encoding='utf-8'))
    for what, change in (('none', lambda values: values.pop('folders')), ('a list of nothing', lambda values: values.update(folders=[])),
                         ('text', lambda values: values.update(folders='Fasteners')), ('a part twice', lambda values: values['folders'].append(dict(name='x', parts=[['piece', 'Inlet']], folders=[]))),
                         ('a part that is not there', lambda values: values['folders'].append(dict(name='x', parts=[['point', 'other']], folders=[]))),
                         ('no name', lambda values: values['folders'].append(dict(name='', parts=[], folders=[])))):
        changed = json_186.loads(json_186.dumps(kept))
        change(changed['values'])
        (place / 'changed.assembly.json').write_text(json_186.dumps(changed), encoding='utf-8')
        panel._recipe_dirty = False
        try:
            panel.load_recipe_path(place / 'changed.assembly.json'); settle(); wait_160()
            print(f'    folders in the file: {what}: opened, {rows_f()}')
        except Exception as error:
            print(f'    folders in the file: {what}: {type(error).__name__}: {error}')
    panel._recipe_dirty = False


# ---- while a build or a copy goes on ------------------------------------------

def during_f():
    """Folders are made, named, filled and removed while a build runs (it is held for some seconds): what is saved with the result?"""
    global settle
    patient, quick = settle, lambda *_: [p.pump() or time.sleep(.01) for _turn in range(20)]        # the first waits for the end of each job
    place = many_f('during')
    click_f(('point', 'Latch')); folder_f('Fasteners', holding=True)
    start = panel._start_operation

    def held_back(kind, work, *more, **named):
        def slower(*given_, **more_):
            time.sleep(6.)
            return work(*given_, **more_)
        return start(kind, slower if kind in ('build', 'copy') else work, *more, **named)

    def meanwhile(what, *acts):
        global settle
        settle = quick
        for act in acts:
            if not panel.job_is_running():
                say(False, f'{what}: it was over too early'); break
            act(); p.pump()
        settle = patient
        print(f'    {what}: {rows_f()}, running {panel.job_is_running()}, title {told_186()["title"]!r}')

    settle(); wait_160()
    with mock.patch.object(panel, '_start_operation', held_back):
        quiet_154(lambda: panel.build_button.click())
        p.pump(lambda: panel._active_kind == 'build', 30, 'the build to begin')
        meanwhile('while the build runs', lambda: click_f(('point', 'Left_latch')), lambda: menu_f('Move to', 'Fasteners'),
                  lambda: drag_f(('point', 'Right_latch'), ('folder', ('Fasteners',))), lambda: click_f(('line', 'joint')), lambda: menu_f('Move to', 'New folder'))
        print(f'    its name can be typed: {panel.folder_name.isEnabled()}, it has the keyboard: {panel.folder_name.hasFocus()}, build {panel._active_kind}')
        if panel.folder_name.isEnabled():
            settle = quick; name_f('Upper lines'); settle = patient
        during = folders_f()
        wait_160()
    say(during in ({'Fasteners': ['Latch', 'Left_latch', 'Right_latch'], name: ['joint']} for name in ('New folder', 'Upper lines')), f'the folders could be changed: {during}')
    said = told_186()
    say(said['bar'].startswith('Done') and folders_f() == during and not said['title'].endswith('(not saved)'), f'after the build: {said}, the folders are as they were left: {folders_f() == during}')
    kept_ = panel._recipe_path
    first = field_f(place / 'rocket_vehicle.grim')
    panel._recipe_dirty = False
    panel.load_recipe_path(kept_); settle(); wait_160()
    say(folders_f() == during and bool(panel._result_files()), f'opened again: the same folders {folders_f() == during}, its result is current {bool(panel._result_files())}')
    lines_ = next(name for name, parts in during.items() if parts == ['joint'])
    # The same while a copy is written: the copy has the folders that there were when it was asked for.
    with mock.patch.object(panel, '_start_operation', held_back):
        p.files.append(str(place / 'copy'))
        panel.save_copy_action.trigger()
        p.pump(panel.job_is_running, 20, 'the copy to begin')
        meanwhile('while the copy is written', lambda: click_f(('folder', (lines_,))), lambda: menu_f('Remove folder'), lambda: click_f(('point', 'Latch')), lambda: menu_f('Move to', 'No folder'))
        after = folders_f()
        wait_160()
    say(after == {'Fasteners': ['Left_latch', 'Right_latch']} and folders_f() == after and told_186()['title'].endswith('(not saved)'), f'the open vehicle has the change, and is not saved: {after}, {told_186()}')
    panel._recipe_dirty = False
    panel.load_recipe_path(next((place / 'copy').glob('*.assembly.json'))); settle(); wait_160()
    say(folders_f() == during, f'the copy has the folders from before: {folders_f()}')
    # A part is removed, with its folder open, after a check: its folder stays, empty, and its place in the file is gone.
    panel._recipe_dirty = False
    panel.load_recipe_path(kept_); settle(); wait_160()
    panel.remove_vehicle_feature('line', 'joint'); settle(); wait_160()
    say(folders_f() == {**during, lines_: []}, f'the line removed: {rows_f()}')
    saved_ = panel.save_recipe_path(kept_)
    panel.load_recipe_path(saved_); settle(); wait_160()
    say(folders_f() == {**during, lines_: []}, f'saved and opened again: {rows_f()}')
    say(build_186('Yes', 'Yes') and not same_170(first, field_f(place / 'rocket_vehicle.grim')), f'built without the line: {told_186()["bar"]}')
    panel._recipe_dirty = False


# ---- how it looks -----------------------------------------------------------

def look_f():
    """Pictures: folders in each theme, long names, narrow windows, the menu, and the mark while something is dragged."""
    place = many_f('look')
    click_f(('point', 'Left_latch')); folder_f('Fasteners', holding=True)
    click_f(('point', 'Right_latch')); menu_f('Move to', 'Fasteners')
    click_f(('point', 'Right_latch')); folder_f('Size two', holding=True)
    click_f(('point', 'Latch')); menu_f('Move to', 'Fasteners')
    click_f(('point', 'Latch')); folder_f('Size one', holding=True)
    click_f(('line', 'joint')); folder_f('Upper lines', holding=True)
    click_f(('piece', 'Inlet')); folder_f('A folder with a name that is much longer than the list is wide', holding=True)
    window.resize(1500, 950); p.pump()
    for theme in ('Colorful', 'Dark', 'Neutral Dark', 'Windows Classic'):
        window._apply_application_palette(theme, persist=False); settle()
        click_f(('folder', ('Fasteners', 'Size two')))
        picture_186(f'theme_{theme.replace(" ", "_")}', panel)
    # A folder with a part in use and one that is not, beside a folder with none in use.
    def use(on):
        for key in (('point', 'Right_latch'), ('line', 'joint')):
            table_f.item(at_f(key), 0).setCheckState(Qt.CheckState.Checked if on else Qt.CheckState.Unchecked); settle(); wait_160()

    use(False)
    for theme in ('Colorful', 'Dark', 'Neutral Dark', 'Windows Classic'):
        window._apply_application_palette(theme, persist=False); settle()
        click_f(('piece', 'Inlet')); table_f.scrollToItem(table_f.item(at_f(('folder', ('Fasteners',))), 1), table_f.ScrollHint.PositionAtTop); settle()
        picture_186(f'half_{theme.replace(" ", "_")}', table_f)
    use(True)
    window._apply_application_palette('Dark', persist=False); settle()
    menu = panel._list_menu()
    entries_ = menu.actions()                           # Qt's Python objects go with the last name for them
    first = entries_[0].menu()
    menu.popup(table_f.viewport().mapToGlobal(Spot(60, 60))); p.pump()
    menu.grab().save(str(pictures_186 / 'menu.png'))
    first.popup(table_f.viewport().mapToGlobal(Spot(200, 60))); p.pump()
    first.grab().save(str(pictures_186 / 'menu_move_to.png'))
    first.close(); menu.close(); p.pump()
    table_f._aim_at(at_f(('folder', ('Upper lines',)))); p.pump()
    table_f.grab().save(str(pictures_186 / 'aimed_at.png'))
    table_f._aim_at(None)
    add = panel.add_part_button.menu() if hasattr(panel, 'add_part_button') else None
    if add:
        add.popup(panel.mapToGlobal(Spot(60, 60))); p.pump(); add.grab().save(str(pictures_186 / 'menu_add.png')); add.close()
    # Deep in folders, in the narrowest window.
    click_f(('point', 'Right_latch'))
    for name in ('Left side', 'Front row', 'Titanium screws', 'Second lot'):
        folder_f(name, holding=True); click_f(('point', 'Right_latch'))
    for width, height in ((1500, 950), (1126, 760), (1024, 650)):
        window.resize(width, height); settle()
        picture_186(f'deep_{width}', window)
        shown = [table_f.columnWidth(column) for column in range(table_f.columnCount())]
        print(f'    window {window.width()} x {window.height()}, list {table_f.width()} wide, columns {shown}, rows that show {table_f.viewport().height() // table_f.rowHeight(0)} of {table_f.rowCount()}')
    panel._recipe_dirty = False


ALL_F = dict(look=look_f, typed=typed_f, stale=stale_f, tab=tab_f, during=during_f, kept=kept_f, marked=marked_f, random=random_f, copies=copies_f, names=names_f, lost=lost_f, failures=failures_f,
             large=large_f, drops=drops_f, scripts=scripts_f)
for part_f in mine_f:
    name_, _, number_ = part_f.partition('=')
    print(f'== {part_f}', flush=True)
    ALL_F[name_](*([int(number_)] if number_ else []))
for problem in p.problems:
    print('PROBLEM', problem.get('where'), str(problem.get('error'))[:900])
print(f'=== {wrong} WRONG', flush=True)
window._confirm_python_script_close = lambda *_: True
panel._recipe_dirty = False
leave(int(bool(wrong)))
