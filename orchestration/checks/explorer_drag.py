"""Files dragged out of a real Explorer window with the real mouse, and dropped on GRIM.

    python explorer_drag.py CHECKOUT OUT [po] [assembly] [folders] [datasets]        PICTURES=folder  OWN=1

GRIM stands at the left of the screen, and Explorer at the right with a folder of files. Windows itself says where each file stands
(UI Automation). Then the mouse is pressed on it, moved over GRIM, and let go, once as it is and once with Shift held, where Explorer
would move the file and remove its own copy. After each drag: did GRIM take it, and does the file still lie in its folder?
With OWN=1, or where no Explorer window opens, the files stand in a small window of another program (drag_source.py), which removes a file
that was moved. On Linux the same drags are only sent to the window, to try the script itself.

po          a material file on a block in the view, on a line, on All blocks, and on places where nothing takes it
assembly    a body and its mesh, a part with its points
folders     after "assembly", parts onto the folders of the parts list (UPD-186); not done unless it is asked for
datasets    a result onto the list of datasets
"""
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
wanted_here = sys.argv[3:] or ['po', 'assembly', 'datasets']
sys.argv[3:] = ['none']
source = HERE.parent / 'reviews/UPD-183/drops.py'
exec(compile(source.read_text(encoding='utf-8').split("\nif {'random', 'turned'")[0].replace("Probe('drops'", "Probe('explorer'"), str(source), 'exec'))
import ctypes
import ctypes.wintypes
from PySide6.QtWidgets import QLabel, QLineEdit

REAL = sys.platform == 'win32'
SHIFT = 0x10
if REAL:
    user = ctypes.WinDLL('user32')
    user.GetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
    user.GetClassNameW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
    user.IsWindowVisible.argtypes = [ctypes.c_void_p]
    user.MoveWindow.argtypes = [ctypes.c_void_p, *[ctypes.c_int] * 4, ctypes.c_bool]
    user.PostMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
    VISIT = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_ssize_t)
    WIDE, HIGH = user.GetSystemMetrics(0), user.GetSystemMetrics(1)
else:
    WIDE, HIGH = 1920, 1080
SCALE = p.app().primaryScreen().devicePixelRatio()      # the mouse counts in pixels of the screen, Qt in its own
own_window = bool(os.environ.get('OWN'))
others = []


def explorers():
    """The open Explorer windows, {handle: title}."""
    found = {}

    def look(handle, _):
        name = ctypes.create_unicode_buffer(256)
        user.GetClassNameW(handle, name, 256)
        if name.value == 'CabinetWClass' and user.IsWindowVisible(handle):
            user.GetWindowTextW(handle, name, 256)
            found[handle] = name.value
        return True

    user.EnumWindows(VISIT(look), 0)
    return found


FIND = p.work / 'find.ps1'
FIND.write_text('''
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$A = [System.Windows.Automation.AutomationElement]
$C = [System.Windows.Automation.PropertyCondition]
$root = $A::RootElement
foreach ($w in $root.FindAll('Children', (New-Object $C($A::ClassNameProperty, 'CabinetWClass')))) {
  foreach ($i in $w.FindAll('Descendants', (New-Object $C($A::ControlTypeProperty, [System.Windows.Automation.ControlType]::ListItem)))) {
    $r = $i.Current.BoundingRectangle
    "$($i.Current.Name)|$([int]$r.X)|$([int]$r.Y)|$([int]$r.Width)|$([int]$r.Height)"
  }
}
''', encoding='utf-8')


def in_a_window_of_its_own(folder, names):
    """The files in the window of another program: {name: (x, y) to press on}."""
    told = p.work / f'source_{len(others)}.txt'
    left = int((window.frameGeometry().right() + 12) * SCALE)
    others.append(subprocess.Popen([sys.executable, str(HERE / 'drag_source.py'), str(folder), str(left), str(told)], env=dict(os.environ, QT_SCALE_FACTOR='1')))
    end = time.time() + 40
    while time.time() < end and not (told.is_file() and 'ready' in told.read_text()):
        pause(.2)
    pause(.5)
    rows = [line.split('|') for line in told.read_text().splitlines() if line.count('|') == 2] if told.is_file() else []
    return others[-1], {name: (int(x), int(y)) for name, x, y in rows if name in names}


def where_files_stand(folder, names):
    """Open the folder in Explorer at the right of the screen, and learn where its files are: {name: (x, y) to press on}."""
    if not REAL:
        return None, {name: folder / name for name in names}
    if own_window:
        return in_a_window_of_its_own(folder, names)
    handle, places = in_explorer(folder, names)
    if len(places) == len(names):
        return handle, places
    print('     Explorer does not show the files here, so another program does', flush=True)
    close(handle)
    return in_a_window_of_its_own(folder, names)


def close(handle):
    if isinstance(handle, subprocess.Popen):
        handle.kill()
    elif handle:
        user.PostMessageW(handle, 0x10, 0, 0)
    pause(1)


def in_explorer(folder, names):
    before = explorers()
    subprocess.Popen(['explorer.exe', str(folder)])
    end = time.time() + 40
    while time.time() < end and not (set(explorers()) - set(before)):
        pause(.2)
    new = set(explorers()) - set(before)
    if not new:
        return None, {}
    handle = new.pop()
    left = int((window.frameGeometry().right() + 12) * SCALE)
    user.MoveWindow(handle, left, 0, WIDE - left - 8, HIGH - 90, True)
    pause(1.5)
    rows = {}
    for _attempt in range(4):
        out = p.work / 'found.txt'
        with open(out, 'w') as told:
            job = subprocess.Popen(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(FIND)], stdout=told, stderr=subprocess.STDOUT)
            end = time.time() + 60
            while job.poll() is None and time.time() < end:
                pause(.1)
        lines = [line.split('|') for line in out.read_text(errors='replace').splitlines() if line.count('|') == 4]
        for name, x, y, wide, high in lines:
            rows[name] = int(x), int(y), int(wide), int(high)
        if any(name in rows or Path(name).stem in rows for name in names):
            break
        print('     Explorer lists', out.read_text(errors='replace')[:400], flush=True)
        pause(1)
    places = {}
    for name in names:
        box = rows.get(name) or rows.get(Path(name).stem)
        if box and box[2] > 0:
            places[name] = box[0] + min(box[2] // 2, 40), box[1] + box[3] // 2
    return handle, places


def mouse(x, y, pressed=None):
    user.SetCursorPos(int(x), int(y))
    user.mouse_event(1, 0, 0, 0, 0)                 # so that a program that waits for a move gets one
    if pressed is not None:
        user.mouse_event(2 if pressed else 4, 0, 0, 0, 0)


def drag(start, stops, shift=False, look=None):
    """Press the mouse on a file, go over these places of the screen, and let go at the last one."""
    if not REAL:
        sent = Drag(start, shift=shift)
        for x, y in stops:
            sent.move(window.mapFromGlobal(QPoint(round(x / SCALE), round(y / SCALE))))
        seen = look() if look else None
        sent.drop()
        pause(.3)
        return seen
    mouse(*start)
    pause(.25)
    mouse(*start, pressed=True)
    pause(.15)
    for step in range(1, 9):                        # Windows begins a drag after a few pixels
        mouse(start[0] - 2 * step, start[1] + step)
        pause(.03)
    if shift:
        user.keybd_event(SHIFT, 0, 0, 0)
    here = np.array([start[0] - 16, start[1] + 8], float)
    for stop in stops:
        way = np.array(stop, float) - here
        for part in np.linspace(0, 1, 14)[1:]:
            mouse(*(here + part * way))
            pause(.025)
        here = np.array(stop, float)
        pause(.25)
    seen = look() if look else None
    mouse(*here, pressed=False)
    pause(.35)
    if shift:
        user.keybd_event(SHIFT, 0, 2, 0)
    pause(.4)
    return seen


def on_screen_at(widget, place=None):
    at = widget.mapToGlobal(widget.rect().center() if place is None else place)
    return at.x() * SCALE, at.y() * SCALE


def screen_picture(name):
    if pictures:
        pictures.mkdir(parents=True, exist_ok=True)
        p.app().primaryScreen().grabWindow(0).save(str(pictures / f'{name}.png'))


print(f'screen {WIDE} x {HIGH}, {p.app().primaryScreen().devicePixelRatio():g} times the size', flush=True)
window.setGeometry(0, 32, min(1240, int(WIDE / SCALE) - 460), min(int(HIGH / SCALE) - 110, 900))
pause(.5)

if 'po' in wanted_here:
    folder = p.work / 'from_here'
    folder.mkdir()
    for name in ('ram', 'foam', 'paint', 'tile'):
        (folder / f'{name}.csv').write_text(HEAD + ROWS, encoding='utf-8')
    enter(rocket)
    page._choose_units('inches')
    BLOCKS = list(listed.lines())
    print(f'     GRIM {window.geometry().getRect()}, blocks {BLOCKS}', flush=True)
    handle, places = where_files_stand(folder, ['foam.csv', 'paint.csv', 'ram.csv', 'tile.csv'])
    screen_picture('explorer')
    say(len(places) == 4, f'Explorer shows the files: {places}')
    if places:
        seen, owner = paint_blocks({key: '' for key in BLOCKS})
        # a place well inside of each block, from a picture in which each has its own color
        skins = dict(zip(BLOCKS, ['', RAM, FOAM]))
        seen, owner = paint_blocks(skins)
        spots = {}
        for color, key in owner.items():
            inside = np.argwhere(seen == color)
            best = max(inside[:: max(len(inside) // 400, 1)], key=lambda at: min(np.ptp(np.flatnonzero(seen[at[0]] == color)), np.ptp(np.flatnonzero(seen[:, at[1]] == color)))
                       if in_the_view(seen, owner, QPointF(*(at[::-1] / canvas.device_pixel_ratio))) == (key,) else -1)
            spots[key] = QPoint(*(int(value / canvas.device_pixel_ratio) for value in best[::-1]))
        shown = lambda: (pointed_out(), canvas._marked_group)
        for shift in (False, True):
            how = 'with Shift' if shift else 'as it is'
            for name, (what, goal, keys) in zip(('ram.csv', 'foam.csv', 'paint.csv', 'tile.csv'), (
                    (f'the {BLOCKS[0]} in the view', on_screen_at(canvas, spots[BLOCKS[0]]), (BLOCKS[0],)),
                    (f'the {BLOCKS[2]} in the view', on_screen_at(canvas, spots[BLOCKS[2]]), (BLOCKS[2],)),
                    (f'the line of {BLOCKS[1]}', on_screen_at(listed.choice(BLOCKS[1])), (BLOCKS[1],)),
                    ('All blocks', on_screen_at(listed.choice(None)), tuple(BLOCKS)))):
                listed.use(dict.fromkeys(BLOCKS, ''))
                rows, dialogs = window.table.rowCount(), len(p.dialogs)
                pointed = drag(places[name], [on_screen_at(canvas, spots[BLOCKS[1]]), goal], shift, shown)
                files_now = {key: Path(file).name for key, file in listed.files.items() if file}
                say(files_now == dict.fromkeys(keys, name) and pointed[0] == keys and pointed[1] == (f'block/{keys[0]}' if len(keys) == 1 else None) and pointed_out() == ()
                    and (folder / name).is_file() and window.table.rowCount() == rows and len(p.dialogs) == dialogs,
                    f'{name} dragged {how} from Explorer onto {what}: {files_now}, pointed out {pointed}, the file is still there: {(folder / name).is_file()}, {p.dialogs[dialogs:]}')
            listed.use(dict.fromkeys(BLOCKS, ''))
            for what, goal in (('beside the rocket', on_screen_at(canvas, QPoint(12, 12))), ('the Solve button', on_screen_at(page.solve_button))):
                rows, dialogs = window.table.rowCount(), len(p.dialogs)
                pointed = drag(places['ram.csv'], [on_screen_at(canvas, spots[BLOCKS[1]]), goal], shift, shown)
                say(not any(listed.files.values()) and pointed == ((), None) and (folder / 'ram.csv').is_file() and len(p.dialogs) == dialogs,
                    f'ram.csv dragged {how} from Explorer to {what}: nothing coated, pointed out {pointed}, {p.dialogs[dialogs:]}')
        screen_picture('after_po')
    close(handle)

if 'assembly' in wanted_here:
    folder = p.work / 'vehicle_files'
    folder.mkdir()
    FILES = {'vehicle.grim': 'rocket.grim', 'hull.stl': 'rocket.stl', 'bolts.csv': 'fastener.csv', 'one_bolt.grim': 'fastener.grim'}      # different names even without their endings
    for name, original in FILES.items():
        (folder / name).write_bytes((p.tree / 'GRIM_Backend/assembly/example' / original).read_bytes())
    window.main_tabs.setCurrentIndex([window.main_tabs.tabText(at).startswith('Assembly') for at in range(window.main_tabs.count())].index(True))
    pause(1.5)
    panel, space = window.feature_assembly_panel, window.assembly_workspace
    handle, places = where_files_stand(folder, list(FILES))
    screen_picture('explorer_assembly')
    say(len(places) == 4, f'Explorer shows the files: {places}')
    opened = []                                     # points alone open the window that adds a 3-D part, with the file in it

    def adds_a_part(dialog):
        texts = [box.text() for box in dialog.findChildren(QLineEdit)] + [box.currentText() for box in dialog.findChildren(QComboBox)] + [label.text() for label in dialog.findChildren(QLabel)]
        opened.append((dialog.windowTitle(), any('bolts.csv' in text for text in texts)))
        return 0

    p.on_dialog['SolidDialog'] = adds_a_part
    if len(places) == 4:
        view = on_screen_at(space.scene_canvas)
        for shift, name, came in ((False, 'vehicle.grim', lambda: Path(panel.base_picker.path()).name), (True, 'hull.stl', lambda: Path(panel.surface_picker.path()).name),
                                  (True, 'bolts.csv', lambda: str(opened)),
                                  (False, 'one_bolt.grim', lambda: str([(part.label, Path(str(part.response)).name) for part in panel.vehicle_parts()[1:]]))):
            dialogs, problems = len(p.dialogs), len(p.problems)
            before = came()
            drag(places[name], [view], shift)
            pause(1)
            now = came()
            told = p.dialogs[dialogs:] + [each['error'] for each in p.problems[problems:]]
            del p.problems[problems:]
            say(now != before and (folder / name).is_file() and 'False' not in now, f'{name} dragged {"with Shift" if shift else "as it is"} from Explorer onto the Assembly tab: {before!r} -> {now!r}, '
                f'still in its folder: {(folder / name).is_file()}, {told}')
        screen_picture('after_assembly')
    close(handle)

if 'folders' in wanted_here:
    folder, example = p.work / 'for_folders', p.tree / 'GRIM_Backend/assembly/example'
    folder.mkdir()
    for number, name in enumerate(('bolt_a.grim', 'bolt_b.grim', 'bolt_c.grim')):
        held = dict(np.load(example / 'fastener.grim', allow_pickle=False))
        held['rcs_complex'] = held['rcs_complex'] * (1.1 + number / 10)
        with open(folder / name, 'wb') as file:
            np.savez(file, **held)
    window.main_tabs.setCurrentIndex([window.main_tabs.tabText(at).startswith('Assembly') for at in range(window.main_tabs.count())].index(True))
    pause(1)
    panel = window.feature_assembly_panel
    for name in ('Fasteners', 'Upper'):
        panel._change_folders(lambda folders: folders.add((name,)))
    panel._change_folders(lambda folders: folders.add(('Fasteners', 'Size one')))
    panel._refresh_vehicle_ui(); pause(.5)
    table = panel.parts_table

    def row_of(key):
        # Where the row of a folder or a part is, to drop on.
        at = next(row for row, (part, *_) in enumerate(panel._shown_rows) if part.key == key)
        return on_screen_at(table.viewport(), table.visualItemRect(table.item(at, 1)).center())

    handle, places = where_files_stand(folder, ['bolt_a.grim', 'bolt_b.grim', 'bolt_c.grim'])
    say(len(places) == 3, f'Explorer shows the files: {places}')
    if len(places) == 3:
        for shift, name, key, goal in ((False, 'bolt_a.grim', ('folder', ('Upper',)), ('Upper',)), (True, 'bolt_b.grim', ('folder', ('Fasteners', 'Size one')), ('Fasteners', 'Size one'))):
            dialogs, had = len(p.dialogs), {part.key for part in panel.vehicle_parts()}
            look = (lambda: screen_picture('over_a_folder')) if shift else None
            drag(places[name], [on_screen_at(table.viewport(), QPoint(60, 12)), row_of(key)], shift, look)
            p.pump(lambda: not panel.job_is_running(), 40, 'the part')
            pause(1)
            new = [part.key for part in panel.vehicle_parts() if part.key not in had]
            say(len(new) == 1 and panel.model.values.folders.of(new[0]) == goal and (folder / name).is_file(), f'{name} dragged {"with Shift" if shift else "as it is"} from Explorer onto {key[1]}: '
                f'new {new} in {[panel.model.values.folders.of(each) for each in new]}, still in its folder: {(folder / name).is_file()}, {p.dialogs[dialogs:]}')
        # One that is dropped on a part is the response of that part from then on.
        before = [part.key for part in panel.vehicle_parts()]
        drag(places['bolt_c.grim'], [on_screen_at(table.viewport(), QPoint(60, 12)), row_of(('piece', 'Bolt a'))])
        p.pump(lambda: not panel.job_is_running(), 40, 'the response')
        pause(1)
        now = {part.key: Path(str(part.response)).name for part in panel.vehicle_parts()}
        say(list(now) == before and now['piece', 'Bolt a'] == 'bolt_c.grim' and panel.model.values.folders.of(('piece', 'Bolt a')) == ('Upper',) and (folder / 'bolt_c.grim').is_file(),
            f'bolt_c.grim dragged from Explorer onto the part Bolt a: {now}, still in its folder: {(folder / "bolt_c.grim").is_file()}')
        screen_picture('after_folders')
    panel._recipe_dirty = False
    close(handle)

if 'datasets' in wanted_here:
    folder = p.work / 'results'
    folder.mkdir()
    (folder / 'result.grim').write_bytes((p.tree / 'GRIM_Backend/assembly/example/fastener.grim').read_bytes())
    window.main_tabs.setCurrentIndex(0)
    pause(.6)
    handle, places = where_files_stand(folder, ['result.grim'])
    if places:
        for shift in (False, True):
            rows = window.table.rowCount()
            drag(places['result.grim'], [on_screen_at(window.table.viewport())], shift)
            p.pump(lambda: not window._background_job_active(), what='the dataset')
            pause(.5)
            say(window.table.rowCount() == rows + 1 and (folder / 'result.grim').is_file(), f'result.grim dragged {"with Shift" if shift else "as it is"} onto the datasets: '
                f'{rows} -> {window.table.rowCount()}, still in its folder: {(folder / "result.grim").is_file()}')
    else:
        say(False, 'Explorer does not show the file')
    close(handle)

for each in p.problems:
    say(False, f"{each['where']}: {each['error'][:300]}")
print(f'=== {right} right, {wrong} wrong, {time.time() - started:.0f} s, {p.tree.name}, {" ".join(wanted_here)}', flush=True)
leave(bool(wrong))
