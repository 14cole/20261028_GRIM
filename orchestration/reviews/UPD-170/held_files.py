"""UPD-170: files that another program holds while the Assembly tab is used, and a saved vehicle whose body was solved again.

    PYTHONPATH=orchestration/checks python held_files.py CHECKOUT OUT FILES [PART ...]        SEED=… AT_MOST=…

FILES is the folder with the rocket (rocket.grim, rocket.stl, inlet.grim, latch.grim, latches.csv, joint.grim, joint.csv).
On Windows the files are really held, by a handle that is shared with nobody. Elsewhere it is made up: opening them, and
moving something there or away, raises the error that Windows gives.

each       each file of the vehicle saved again and held at once: what GRIM says at the return to the window, at a check and
           at a build, and that all is right again by itself once the file is free
view       a mesh that is held when it was saved again: the view has the new one after the file is free
adding     files that are held at the moment when they are added (only told)
asking     the window that asks for a part while a file is held, and after it is free (only told)
instead    a response that can't be read, dropped on a vehicle that has a body (only told)
returns    many returns to the window while a file is held: no message box, no change of the page or the entries
unused     a file of a part that is not checked is held: what an earlier check is worth
around     the same for the two files of a gap all the way around
saved      the vehicle counts as saved after its body or its mesh was solved again, also when GRIM is closed
result     the file to be built is held by another program, in two ways; a folder in which nothing may be written
private    each file of the vehicle in a folder that this user may no longer enter, and later may again
           (on Linux as root only without two rights: capsh --drop=cap_dac_override,cap_dac_read_search -- -c '…')
random=N   N random steps: files saved again, held and let go, the window used, checks and builds; in the end the build is right
"""
import contextlib
import os
import sys
from pathlib import Path

mine_170 = sys.argv[4:] or ['each', 'view', 'adding', 'asking', 'returns', 'unused', 'around', 'saved', 'result', 'random=60']
sys.argv[4:] = ['none']
HERE_170 = Path(__file__).resolve().parent
__file__ = str(HERE_170.parent / 'UPD-160' / 'read_again.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nALL_AGAIN = ')[0], __file__, 'exec'), globals())
import shutil as shutil_170
import subprocess as subprocess_170

ROCKET = ['rocket.grim', 'rocket.stl', 'inlet.grim', 'latch.grim', 'latches.csv', 'joint.grim', 'joint.csv']
REAL = os.name == 'nt'
held_now, closed_now, files_170 = set(), [], Path(sys.argv[3])
if not REAL:
    import builtins, io
    opened_, replaced_, unlinked_ = builtins.open, os.replace, os.unlink

    def open_170(file, *given, **more):
        if closed_now and isinstance(file, (str, os.PathLike)) and os.path.dirname(os.path.abspath(file)) in closed_now and set(str(given[0] if given else more.get('mode', 'r'))) & set('wax+'):
            raise PermissionError(13, 'Permission denied', str(file))
        if held_now and isinstance(file, (str, os.PathLike)) and os.path.abspath(file) in held_now:
            raise PermissionError(13, 'Permission denied', str(file))
        return opened_(file, *given, **more)

    def replace_170(before, after, **more):
        for name in (before, after):
            if os.path.abspath(name) in held_now:
                raise PermissionError(13, 'The process cannot access the file because it is being used by another process', str(before), None, str(after))
        return replaced_(before, after, **more)

    def unlink_170(name, **more):
        if os.path.abspath(name) in held_now:
            raise PermissionError(13, 'The process cannot access the file because it is being used by another process', str(name))
        return unlinked_(name, **more)

    builtins.open = io.open = open_170
    os.replace, os.unlink, os.remove = replace_170, unlink_170, unlink_170


@contextlib.contextmanager
def held_170(*paths, shared=False):
    """Another program has the files open. shared: others may read them, but not replace them."""
    if not REAL:
        names = {named(path) for path in paths for named in (os.path.abspath, os.path.realpath)}       # behind a link a file has two
        held_now.update(names)
        try:
            yield
        finally:
            held_now.difference_update(names)
        return
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateFileW.restype = wintypes.HANDLE
    kernel.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    handles = []
    for path in paths:
        handle = kernel.CreateFileW(str(path), 0x80000000, 3 if shared else 0, None, 3, 0, None)
        if handle in (None, 0, wintypes.HANDLE(-1).value):
            raise OSError(f'{path} could not be held: {ctypes.get_last_error()}')
        handles.append(handle)
    try:
        yield
    finally:
        for handle in handles:
            kernel.CloseHandle(wintypes.HANDLE(handle))


class Boxes:
    """The message boxes since the last clear(). Nobody asked for one."""
    mark = 0

    def clear(self):
        questions.clear()
        self.mark = len(p.dialogs)

    def __bool__(self):
        return bool(questions or p.dialogs[self.mark:])

    def __repr__(self):
        return repr([*questions, *p.dialogs[self.mark:]])


boxes, made = Boxes(), []          # and the files that were built


def rocket_170(folder='held'):
    """The rocket with its inlet, latches and joint, from files of its own."""
    place = D / folder
    place.mkdir(exist_ok=True)
    for name in ROCKET:
        shutil_170.copy(files_170 / name, place / name)
    panel.clear_all(); settle()
    quiet_154(drop, [f'{folder}/{name}' for name in ROCKET])
    choose(panel.surface_units, 'inches'); choose(panel.coordinate_units, 'inches')
    settle()
    return place


def everything_170():
    """All the texts of the tab that are to be seen, and the hover texts of what is wrong with a part."""
    found = [*texts(panel, all_=True), *(str(part.problem) for part in panel.vehicle_parts())]
    return [' '.join(str(each).split()) for each in found if str(each).strip()]


BAD = ('[Errno', '[WinError', 'Permission denied', 'damaged', 'Traceback', 'Export it again')


def bad_170():
    return sorted({each[:160] for each in everything_170() if any(word in each for word in BAD)})


def line_170():
    return panel.next_step_label.text(), panel.status_label.text()


def push_170(button):
    if button.isEnabled():
        button.click()
        wait_160()
        return True
    return False


def newer(path):
    """Saved again with the same content: another time."""
    time.sleep(.02)
    os.utime(path)


def result_170(place, name=''):
    """Build into a new file; the field, or None and what GRIM says."""
    made.append(name or f'built_{len(made)}.grim')
    out = place / made[-1]
    panel.output_picker.set_path(str(out)); panel._output_path_changed(); settle()
    pressed = push_170(panel.build_button)
    if not pressed or not out.is_file():
        return None, line_170()
    return field_again(out), line_170()


def same_170(a, b):
    return a is not None and b is not None and a.shape == b.shape and np.array_equal(np.nan_to_num(a), np.nan_to_num(b))


def each_():
    place = rocket_170()
    first, told_ = result_170(place)
    say(first is not None, f'nothing is held: {told_}')
    for name in ROCKET:
        print(f'   {name}')
        boxes.clear()
        newer(place / name)
        with held_170(place / name):
            activate()
            said_ = f'{name} can\'t be opened now. Another program may be using it.'
            back_, bad = line_170(), bad_170()
            print(f'      at the return to the window: {back_}, build {panel.build_button.isEnabled()}')
            panel.advanced_section.header.setChecked(True); p.pump()
            checked_ = push_170(panel.preview_button) and line_170()
            bad += bad_170()
            print(f'      a check: {checked_ or "can not be pressed"}')
            got, built_ = result_170(place)
            bad += bad_170()
            print(f'      a build: {built_ if got is None else "is done, with what was read before"}')
            told_all = ' '.join(map(str, (back_, checked_, built_)))
            say(said_ in told_all or (got is not None and same_170(got, first)), f'{name}: GRIM names the file that is in use' if said_ in told_all else f'{name}: not needed again, and the build is right')
            say(not bad, f'nothing calls it damaged or shows a raw error: {sorted(set(bad))}')
        activate()
        free_ = line_170()
        got, told_ = result_170(place)
        say(same_170(got, first) and not bad_170() and not boxes, f'{name} free again, after one return to the window: {free_}; the build is that of the start: {told_}, boxes {boxes}')
    say(not p.problems, f'nothing on the error output: {[each["error"] for each in p.problems][:3]}')


def view_():
    place = rocket_170()
    stretch = 1.
    data = (files_170 / 'rocket.stl').read_bytes()
    rows_ = np.frombuffer(data[84:], STL, int(np.frombuffer(data[80:84], '<u4')[0]))
    length = body_drawn()[1]
    for turn, times in enumerate((1, 3)):
        stretch += .1
        longer_ = rows_.copy(); longer_['corners'][:, :, 1] *= stretch
        time.sleep(.02); (place / 'rocket.stl').write_bytes(data[:84] + longer_.tobytes())
        with held_170(place / 'rocket.stl'):
            for _ in range(times):
                activate()
            held_, seen = line_170(), body_drawn()
        before = body_drawn()
        activate()
        say(abs(body_drawn()[1] - length * stretch) < .02 and 'using it' not in ' '.join(line_170()), f'the mesh saved again and held through {times} returns: {held_}, drawn {seen}; free: {line_170()}, drawn {before}, after the next return {body_drawn()}, wanted {length * stretch:.2f}')
    # the same while a check is asked for: the file is free at once afterward, and the user stays in the window
    stretch += .1
    longer_ = rows_.copy(); longer_['corners'][:, :, 1] *= stretch
    time.sleep(.02); (place / 'rocket.stl').write_bytes(data[:84] + longer_.tobytes())
    with held_170(place / 'rocket.stl'):
        activate()
        panel.advanced_section.header.setChecked(True); p.pump()
        pressed = push_170(panel.preview_button)
        print(f'      a check while it is held (pressed {pressed}): {line_170()}')
    got, told_ = result_170(place)
    say(got is not None, f'free again, and Build vehicle pressed without leaving the window: {told_}, drawn {body_drawn()}')
    activate()
    say(abs(body_drawn()[1] - length * stretch) < .02, f'after the next return the view has it: {body_drawn()}, wanted {length * stretch:.2f}')


def adding_():
    for names in (['rocket.grim'], ['rocket.stl'], ['joint.grim'], ['latch.grim'], ['inlet.grim'], ['joint.csv'], ['latches.csv']):
        place = D / 'adding'
        place.mkdir(exist_ok=True)
        for name in ROCKET:
            shutil_170.copy(files_170 / name, place / name)
            newer(place / name)
        panel.clear_all(); settle(); boxes.clear()
        with held_170(*(place / name for name in names)):
            quiet_154(drop, [f'adding/{name}' for name in ROCKET])
            choose(panel.surface_units, 'inches'); choose(panel.coordinate_units, 'inches'); settle()
            print(f'      {names} held while everything is dropped: parts {[(part.label, part.problem) for part in panel.vehicle_parts()]}, {line_170()}, windows {windows}, questions {questions}, boxes {boxes}')
            bad = bad_170()
        activate()
        missing = len(panel.vehicle_parts())
        quiet_154(drop, [f'adding/{name}' for name in ROCKET]); settle()
        activate()
        got, told_ = result_170(place)
        print(f'      {names} free again: {missing} parts, after the drop is repeated {len(panel.vehicle_parts())}: {told_}; said while it was held {bad}')


def asking_():
    """The window that asks for a part, opened while the mesh is held; then the file is free, and the user comes back to it."""
    for names, kind in ((['latch.grim', 'latches.csv'], 'SolidDialog'), (['joint.grim', 'joint.csv'], 'LineDialog')):
        place = rocket_170('asking')
        panel.clear_all(); settle()
        quiet_154(drop, ['asking/rocket.grim', 'asking/rocket.stl'])
        choose(panel.surface_units, 'inches'); choose(panel.coordinate_units, 'inches'); settle()
        for held_file in ('rocket.stl', names[1], names[0]):
            before, holding, told_ = p.on_dialog[kind], held_170(place / held_file), []

            def answer(dialog, before=before, holding=holding, told_=told_):
                told_.append(dialog.check.text())
                dialog.accept(); told_.append(dialog.problem.text() if not dialog.problem.isHidden() else '')
                holding.__exit__(None, None, None)
                QApplication.sendEvent(dialog, QEvent(QEvent.WindowActivate)); p.pump()
                told_.append(dialog.check.text())
                return 0            # left with Cancel

            newer(place / held_file)
            p.on_dialog[kind] = answer
            holding.__enter__()
            try:
                quiet_154(drop, [f'asking/{name}' for name in names])
            finally:
                p.on_dialog[kind] = before
                if not told_:
                    holding.__exit__(None, None, None)
            print(f'      {names} with {held_file} held: ' + (f'{told_[0]!r}, OK: {told_[1]!r}; free, and back in the window: {told_[2]!r}' if len(told_) == 3 else f'no window, or not to its end {told_}: {line_170()}'))
        panel.clear_all(); settle()


def instead_():
    """A response that can't be read is dropped on a vehicle that has its body: does it take the body's place?"""
    place = rocket_170('instead')
    (place / 'broken.grim').write_text('no response')
    shutil_170.copy(place / 'joint.csv', place / 'broken.csv')
    for names, held_file in ((['broken.grim'], ''), (['broken.grim', 'broken.csv'], ''), (['joint.grim'], 'joint.grim'), (['joint.grim', 'joint.csv'], 'joint.grim'), (['latch.grim', 'latches.csv'], 'latch.grim')):
        panel.clear_all(); settle()
        quiet_154(drop, ['instead/rocket.grim', 'instead/rocket.stl'])
        choose(panel.surface_units, 'inches'); choose(panel.coordinate_units, 'inches'); settle()
        before = Path(panel.base_picker.path()).name
        with held_170(*([place / held_file] if held_file else [])):
            quiet_154(drop, [f'instead/{name}' for name in names])
            now_ = Path(panel.base_picker.path()).name
            print(f'      {names} ' + (f'with {held_file} held' if held_file else 'with a file that is no response') + f': the body {before} -> {now_}, parts {[part.label for part in panel.vehicle_parts()]}, windows {[each[:1] + each[2:] for each in windows]}, questions {questions}; {line_170()}')


def returns_():
    place = rocket_170()
    for name in ('rocket.grim', 'rocket.stl', 'joint.grim', 'inlet.grim', 'latch.grim'):
        click_row(next(part.key for part in panel.vehicle_parts() if part.kind == 'line'))
        boxes.clear()
        newer(place / name)
        with held_170(place / name):
            activate()
            entries_, page_now, row_, part_ = every_entry(), panel.part_pages.currentWidget(), panel.parts_table.currentRow(), panel._selected_part
            jobs, back = watch_jobs()
            began = time.perf_counter()
            for _ in range(20):
                activate()
            took = (time.perf_counter() - began) / 20
            back()
            after = every_entry()
            changed_ = {key: (value, after.get(key)) for key, value in entries_.items() if after.get(key) != value}
            say(not changed_ and panel.part_pages.currentWidget() is page_now and panel.parts_table.currentRow() == row_ and panel._selected_part == part_ and not boxes,
                f'{name} held through 20 returns ({took:.2f} s each, with the wait of the script): {len(jobs)} jobs {sorted(set(jobs))}, the page and {len(entries_)} entries stay {changed_}, boxes {boxes}')
        activate()
        say(not bad_170(), f'{name} free again: {line_170()}')


def unused_():
    place = rocket_170()
    for name, key in (('joint.grim', ('line', 'joint')), ('latch.grim', ('point', 'Latch')), ('inlet.grim', ('piece', 'Inlet'))):
        found = next((part for part in panel.vehicle_parts() if part.key == key), None)
        if found is None:
            say(False, f'no part {key}: {[part.key for part in panel.vehicle_parts()]}'); continue
        panel.include_part(found, False) if hasattr(panel, 'include_part') else unchecked(key, False)
        settle()
        check_160()
        valid = panel._validated_plan_current
        newer(place / name)
        with held_170(place / name):
            for _ in range(3):
                activate()
            now_ = panel._validated_plan_current
            print(f'      {name} of a part that is left out is held: the check that was made before counts {valid} -> {now_}; {line_170()}')
            got, told_ = result_170(place)
            say(got is not None, f'      and the vehicle can be built: {told_}')
        activate()
        panel.include_part(found, True) if hasattr(panel, 'include_part') else unchecked(key, True)
        settle()
        got, told_ = result_170(place)
        say(got is not None and not bad_170(), f'      free again and the part back in: {told_}')


def unchecked(key, wanted):
    """The check box of a part's row, as the user sets it."""
    row = next(index for index, part in enumerate(panel.vehicle_parts()) if part.key == key)
    item = panel.parts_table.item(row, 0)
    item.setCheckState(Qt.CheckState.Checked if wanted else Qt.CheckState.Unchecked)
    settle()


def around_():
    from GRIM_Backend.tests.test_assembly_features import RingGaps
    from GRIM_Backend.tests import test_assembly_grim as tests_170
    make = RingGaps('round')
    place = make.dir = D / 'around'
    place.mkdir(exist_ok=True)
    notched = [*RingGaps.TUBE[:2], *RingGaps.GAP, *RingGaps.TUBE[2:]]
    make.round('tube.grim', RingGaps.TUBE)
    make.round('notched.grim', notched, .02)
    shutil_170.copy(place / 'tube.grim', place / 'body.grim')
    panel.clear_all(); settle()
    panel.base_picker.set_path(str(place / 'body.grim')); panel._base_path_changed(); settle()
    quiet_154(drop, ['around/tube.grim', 'around/notched.grim']); settle()
    print('      parts', [(part.key, part.problem) for part in panel.vehicle_parts()], line_170())
    first, told_ = result_170(place)
    say(first is not None, f'a gap all the way around: {told_}')
    for name in ('tube.grim', 'notched.grim', 'body.grim'):
        newer(place / name)
        with held_170(place / name):
            activate()
            back_ = line_170()
            got, told_ = result_170(place)
            said_ = f'{name} can\'t be opened now. Another program may be using it.'
            bad = bad_170()
            say(said_ in ' '.join(map(str, (*back_, *told_))) and not bad, f'{name} held: {back_}; a build {told_ if got is None else "is done"}; {bad}')
        activate()
        got, told_ = result_170(place)
        say(same_170(got, first) and not bad_170(), f'{name} free again: {told_}')


def saved_():
    place = rocket_170('kept')
    kept = place / 'my rocket.assembly.json'
    data = (files_170 / 'rocket.stl').read_bytes()
    rows_ = np.frombuffer(data[84:], STL, int(np.frombuffer(data[80:84], '<u4')[0]))

    def stretched(factor):
        longer_ = rows_.copy(); longer_['corners'][:, :, 1] *= factor
        time.sleep(.02); (place / 'rocket.stl').write_bytes(data[:84] + longer_.tobytes())

    def solved_again(factor):
        with np.load(files_170 / 'rocket.grim', allow_pickle=False) as archive:
            content = {key: archive[key] for key in archive.files}
        for key in ('rcs_complex', 'rcs_real', 'rcs_imag'):
            if key in content:
                content[key] = (content[key] * factor).astype(content[key].dtype)
        if 'rcs_power' in content:
            content['rcs_power'] = (content['rcs_power'] * factor ** 2).astype(content['rcs_power'].dtype)
        time.sleep(.02)
        with (place / 'rocket.grim').open('wb') as out:
            np.savez(out, **content)

    for number, (what, act) in enumerate((('the mesh', lambda: stretched(1.02)), ('the response', lambda: solved_again(1.1)), ('both', lambda: (stretched(1.03), solved_again(1.2))))):
        for changed_before in (False, True):
            panel.save_recipe_path(kept); settle()
            if changed_before:
                panel.shadow.click(); settle()
            act(); activate()
            said_before = len(p.dialogs)
            title, dirty = panel.vehicle_title.text(), panel._recipe_dirty
            closing = panel.request_close()
            asked = p.dialogs[said_before:]
            say(dirty is changed_before and ('(not saved)' in title) is changed_before and bool(asked) is changed_before and closing is not changed_before,
                f'{what} solved again, {"something was changed before" if changed_before else "nothing else changed"}: {title!r}, closing GRIM asks {asked}')
            if changed_before:
                panel.shadow.click(); settle()
    # the saved vehicle opened after its body was solved again
    panel.save_recipe_path(kept); settle()
    solved_again(1.3); stretched(1.05)
    panel.clear_all(); settle()
    panel.load_recipe_path(kept); settle()
    print(f'      opened after its files were saved again: {panel.vehicle_title.text()!r}, counts as changed {panel._recipe_dirty}, {line_170()}')
    activate()
    say(not panel._recipe_dirty, f'opened after its files were saved again, and back in the window: {panel.vehicle_title.text()!r}')
    # what the check said of the body before does not stay
    check_160()
    checked_ = panel._validated_plan_current
    solved_again(1.4); activate()
    say(checked_ and not panel._validated_plan_current, f'an earlier check no longer counts after the body was solved again: {checked_} -> {panel._validated_plan_current}')
    got, told_ = result_170(place)
    say(got is not None, f'and it builds: {told_}')


def result_():
    place = rocket_170('result')
    first, told_ = result_170(place, 'built.grim')
    out = place / 'built.grim'
    parts_out = next(iter(place.glob('built_parts.grim')), None)
    print('      written:', sorted(each.name for each in place.glob('*built*')))
    for shared in (False, True):
        for target in filter(None, (out, parts_out)):
            before, others = target.read_bytes(), sorted(each.name for each in place.iterdir())
            with held_170(target, shared=shared):
                pressed = push_170(panel.build_button)
                told_, bad = line_170(), bad_170()
            said_ = f'{target.name} can\'t be opened now. Another program may be using it.'
            say(pressed and said_ in ' '.join(told_) and target.read_bytes() == before and sorted(each.name for each in place.iterdir()) == others,
                f'{target.name} held by a program that {"lets others read it" if shared else "shares it with nobody"}: {told_}; it is what it was {target.read_bytes() == before}, files left over {sorted(set(each.name for each in place.iterdir()) - set(others))}, {bad}')
            push_170(panel.build_button)
            say(same_170(field_again(out), first), f'free again: {line_170()}')
    # a folder in which this user may write nothing
    closed = D / 'closed'
    closed.mkdir(exist_ok=True)
    if REAL:
        print('      ', subprocess_170.run(['icacls', str(closed), '/deny', '*S-1-1-0:(WD,AD)'], capture_output=True, text=True).stdout.strip())
    else:
        closed_now.append(os.path.abspath(closed))
    try:
        panel.output_picker.set_path(str(closed / 'vehicle.grim')); panel._output_path_changed(); settle()
        began = time.perf_counter()
        pressed = push_170(panel.build_button)
        print(f'      a folder in which nothing may be written ({time.perf_counter() - began:.1f} s, pressed {pressed}): {line_170()}')
        said_ = ' '.join(line_170())
        say(str(closed) in said_ and 'write' in said_ and '.lock' not in said_ and 'link-probe' not in said_ and not list(closed.iterdir()), f'GRIM names the folder, and nothing is left there: {[each.name for each in closed.iterdir()]}')
    finally:
        if REAL:
            subprocess_170.run(['icacls', str(closed), '/remove:d', '*S-1-1-0'], capture_output=True, text=True)
        else:
            closed_now.clear()


@contextlib.contextmanager
def private_170(folder):
    """A folder that this user may not enter: a colleague took the rights back, or the login to a network drive has ended."""
    if REAL:
        print('      ', subprocess_170.run(['icacls', str(folder), '/deny', '*S-1-1-0:(OI)(CI)(F)'], capture_output=True, text=True).stdout.strip()[:120])
    else:
        folder.chmod(0)
    try:
        yield
    finally:
        if REAL:
            print('      ', subprocess_170.run(['icacls', str(folder), '/remove:d', '*S-1-1-0'], capture_output=True, text=True).stdout.strip()[:120])
        else:
            folder.chmod(0o755)


def private_():
    for name in ROCKET:
        place, private = rocket_170('open'), D / 'private'
        shutil_170.rmtree(private, ignore_errors=True); private.mkdir()
        shutil_170.move(place / name, private / name)
        panel.clear_all(); settle()
        quiet_154(drop, [f'private/{name}' if each == name else f'open/{each}' for each in ROCKET])
        choose(panel.surface_units, 'inches'); choose(panel.coordinate_units, 'inches'); settle()
        first, told_ = result_170(place)
        say(first is not None, f'{name} in a folder of its own: {told_}')
        faults, seen = len(p.problems), []
        with private_170(private):
            try:
                (private / name).open('rb').close()
                print('      THE FOLDER IS STILL OPEN: nothing is tested'); continue
            except PermissionError:
                pass
            for what, act in (('back in the window', activate), ('a check', lambda: (panel.advanced_section.header.setChecked(True), p.pump(), push_170(panel.preview_button))),
                              ('a build', lambda: result_170(place)), ('dropped once more', lambda: (quiet_154(drop, [f'private/{name}']), settle()))):
                try:
                    act()
                    panel.vehicle_parts()
                except Exception as problem:
                    seen.append(f'{what}: {type(problem).__name__} {problem}')
                print(f'      {what}: {line_170()}, build {panel.build_button.isEnabled()}, {bad_170() if not seen else ""}', flush=True)
        new = [each['error'] for each in p.problems[faults:]]
        say(not seen and not new, f'{name}: no error of Python while the folder may not be entered: {seen[:2]} {new[:3]}')
        activate(); activate()
        got, told_ = result_170(place)
        say(same_170(got, first) and not bad_170(), f'{name}: the folder may be entered again: {told_}, {bad_170()}')


def random_170(number):
    rng = np.random.default_rng(int(os.environ.get('SEED', 1)))
    place = rocket_170('random')
    first, told_ = result_170(place)
    say(first is not None, f'at the start: {told_}')
    keep, history_, faults = {}, [], 0
    boxes.clear()
    for step in range(number):
        act = str(rng.choice(['save', 'hold', 'hold', 'free', 'free', 'back', 'back', 'check', 'build', 'row', 'left out']))
        name = str(rng.choice(ROCKET))
        history_.append((act, name))
        if act == 'save' and name not in keep:
            newer(place / name)
        elif act == 'hold' and name not in keep and len(keep) < 3:
            if rng.random() < .5:
                newer(place / name)
            holding = held_170(place / name); holding.__enter__(); keep[name] = holding
        elif act == 'free' and keep:
            name = str(rng.choice(sorted(keep))); keep.pop(name).__exit__(None, None, None)
        elif act == 'back':
            activate()
        elif act == 'check':
            panel.advanced_section.header.setChecked(True); p.pump()
            push_170(panel.preview_button)
        elif act == 'build':
            got, told_ = result_170(place)
            if got is not None and not same_170(got, first):
                faults += 1
                say(False, f'step {step}, after {history_[-4:]}: another field, held {sorted(keep)}: {told_}')
        elif act == 'row':
            click_row(panel.vehicle_parts()[int(rng.integers(len(panel.vehicle_parts())))].key)
        bad = bad_170()
        if bad or boxes:
            faults += 1
            say(False, f'step {step}, after {history_[-4:]}, held {sorted(keep)}: {bad} {boxes}')
            boxes.clear()
        if not keep and act in ('free', 'build', 'check') and rng.random() < .5:
            activate()
            got, told_ = result_170(place)
            if not same_170(got, first):
                faults += 1
                say(False, f'step {step}, after {history_[-6:]}, nothing is held any more: {told_}')
    for holding in keep.values():
        holding.__exit__(None, None, None)
    activate()
    got, told_ = result_170(place)
    say(not faults and same_170(got, first) and not p.problems, f'{number} random steps {({each: [act for act, _ in history_].count(each) for each in sorted({act for act, _ in history_})})}: {faults} faults; in the end {told_}; problems {[each["error"] for each in p.problems][:2]}')


ALL_170 = {'each': each_, 'view': view_, 'adding': adding_, 'asking': asking_, 'instead': instead_, 'returns': returns_, 'unused': unused_, 'around': around_, 'saved': saved_, 'result': result_, 'private': private_, 'random': random_170}
for part_170 in mine_170:
    name_170, _, count_170 = part_170.partition('=')
    began_170 = time.perf_counter()
    print(f'== {part_170}', flush=True)
    with p.step(part_170):
        ALL_170[name_170](*([int(count_170)] if count_170 else []))
    print(f'--- {part_170}: {time.perf_counter() - began_170:.0f} s', flush=True)
for problem in p.problems:
    wrong += 1
    print('PROBLEM', problem['where'], problem['error'], problem['trace'][-900:])
print(f'=== {" ".join(mine_170)}: {wrong} WRONG', flush=True)
window._confirm_python_script_close = lambda *_: True
panel._recipe_dirty = False
leave(bool(wrong))
