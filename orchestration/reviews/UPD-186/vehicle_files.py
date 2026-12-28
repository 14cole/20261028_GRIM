"""UPD-186: the file of the vehicle in the Assembly tab: a build saves it, File with Recent, Save as, and files that were moved.

    PYTHONPATH=orchestration/checks python vehicle_files.py CHECKOUT OUT FILES [PART ...]        SEED=… AT_MOST=… PICTURES=folder

FILES is the folder with the rocket (rocket.grim, rocket.stl, inlet.grim, latch.grim, latches.csv, joint.grim, joint.csv).

walk       the example rocket as a person puts it together, builds, changes, saves and opens it: what the tab says, and which files there are
random=N   N random steps (parts on and off, another result, Build, Save, Save as, New, Open, Recent, a dropped vehicle), each compared with
           what a person expects of the title, the parts, the result, every file, every saved vehicle, the questions, and the Recent menu
failures   the vehicle can't be written, at Save, Save as and after a build: held files, a folder that is gone, a full disk
forbidden  a vehicle whose files are in a folder that this user may not enter: Find files…
large      a folder with more files than can be looked through in the time that GRIM takes for it, and a whole drive
other      Find files… finds another file of the same name
rings      a gap all the way around the body with moved files, and two files of one name
sources    a CSV of the user's own is gone, or the points that were saved with the vehicle
offline    recent vehicles on a drive that is not connected: does the File menu wait for it?
view       a vehicle whose files are missing is opened after another one: what the 3-D view shows
names      vehicles with odd names in the title, the menu, the files and the results
drafts     more vehicles were left without saving than Recent shows; GRIM is closed
sizes      the message with Find files… and the menu in narrow windows and all themes
kept       nothing is lost without a word: a half-typed number, Discard before a vehicle that can't be opened, a server that is not there now
cases      single cases: study.json beside study.assembly.json, a removed part, saving while files are missing, closing with changes
click      the File menu with the mouse and with the keyboard
bare       the box "Bare metal: correct slanted looks" in the window that adds a line
old        a vehicle that the version before saved (OLD=folder with one), or one that is made to look like it
script     the saved vehicle without the window: validate, run, --json
"""
import os
import random
import re
import sys
from pathlib import Path

mine_186 = sys.argv[4:] or ['walk']
sys.argv[4:] = ['none']
HERE_186 = Path(__file__).resolve().parent
__file__ = str(HERE_186.parent / 'UPD-170' / 'held_files.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nALL_170 = ')[0], __file__, 'exec'), globals())
if os.environ.get('PLACE'):         # the vehicles lie elsewhere, such as on a network drive with a letter, or behind a link: resolve() gives them another name
    D = Path(os.environ['PLACE'])
    D.mkdir(parents=True, exist_ok=True)
    print(f'the vehicles are in {D}, which is {D.resolve()}')
import json as json_186
import shutil as shutil_186
from PySide6.QtWidgets import QCheckBox, QMessageBox as Box_186, QPushButton
from GRIM_Backend.assembly.recipe import read_feature_assembly_recipe as read_186
from probe_kit import in_front

pictures_186 = Path(os.environ['PICTURES']) if os.environ.get('PICTURES') else None
asked_186, answers_186 = [], []


def answer_186(kind):
    def ask(parent=None, title='', text='', buttons=None, *rest, **more):
        chosen = answers_186.pop(0) if answers_186 else 'Yes'
        asked_186.append((kind, title, text, chosen))
        return getattr(Box_186.StandardButton, chosen)
    return staticmethod(ask)


def picture_186(name, widget=None):
    if pictures_186:
        pictures_186.mkdir(parents=True, exist_ok=True)
        p.pump()
        (widget or window).grab().save(str(pictures_186 / f'{name}.png'))


def there_186(place):
    """The files in a folder and the folders of it, by their names."""
    return sorted(str(path.relative_to(place)).replace(os.sep, '/') for path in Path(place).rglob('*') if path.is_file() and path.suffix != '.lock')


def recent_186():
    panel.file_button.menu().aboutToShow.emit()
    return [(each.text().replace('&&', '&'), each.toolTip()) for each in panel.recent_menu.actions()]


def told_186():
    return dict(title=panel.vehicle_title.text(), bar=panel.next_step_label.text(), below=panel.status_label.text(), output=Path(panel.output_picker.path()).name,
                find=not panel.find_files_button.isHidden())


def build_186(*answers):
    asked_186.clear(); answers_186[:] = answers
    if panel.build_button.isEnabled():
        panel.build_button.click(); wait_160()
        return True
    return False


def menu_186(action, *files, answers=()):
    """An entry of the File menu, with the files that its windows get."""
    asked_186.clear(); answers_186[:] = answers
    p.files.extend(str(each) if each else None for each in files)
    action.trigger(); settle(); wait_160()
    p.files.clear()


def box_of(name):
    row = next(row for row, part in enumerate(panel.vehicle_parts()) if part.name == name)
    return panel.parts_table.item(row, 0)


def check_part(name, on):
    box_of(name).setCheckState(Qt.CheckState.Checked if on else Qt.CheckState.Unchecked); settle(); wait_160()


def walk_186():
    place = example_vehicle('first')
    print('   ', [action.text() for action in panel.file_button.menu().actions()], 'Recent', recent_186(), panel.recent_menu.menuAction().isEnabled())
    print('    put together:', told_186()); picture_186('1_new')
    print('    pressed', build_186(), asked_186, told_186(), there_186(place)); picture_186('2_built')
    check_part('seam', False)
    print('    without the seam:', told_186())
    print('    pressed', build_186(), asked_186, told_186(), there_186(place))
    menu_186(panel.save_vehicle_as_action, place / 'with_seam')
    check_part('seam', True)
    print('    saved as:', told_186(), there_186(place))
    menu_186(panel.new_vehicle_action, answers=['Save'])
    print('    New:', asked_186, told_186(), recent_186()); picture_186('3_recent', panel.recent_menu)
    menu_186(panel.recent_menu.actions()[-1])
    print('    the last of Recent:', told_186(), [(part.name, part.used) for part in panel.vehicle_parts()], recent_186())


def moved_186(folder, where):
    """A vehicle whose files are then moved into another folder."""
    place = rocket_170(folder)
    vehicle = panel.save_recipe_path(place / 'rocket ship.assembly.json')
    where = place / where
    where.mkdir(parents=True, exist_ok=True)
    for name in ROCKET:
        shutil_186.move(place / name, where / name)
    return place, vehicle, where


def forbidden_186():
    """As on a PC with several users: the vehicle comes from a colleague, and its files are in a folder of theirs."""
    (D / 'colleague/private').mkdir(parents=True)
    place = rocket_170('colleague/private/data')
    vehicle = panel.save_recipe_path(D / 'from a colleague.assembly.json')
    mine = D / 'my copy'
    mine.mkdir()
    for name in ROCKET:
        shutil_186.copy(place / name, mine / name)
    panel.clear_all(); settle()
    closed = D / 'colleague' / 'private'
    with private_170(closed):
        try:
            closed.joinpath('data').is_dir()
            print('    this user may enter it: nothing is tested here')
        except PermissionError as error:
            print(f'    {type(error).__name__}: this user may not enter it')
        panel.load_recipe_path(vehicle); settle(); wait_160()
        print('    opened:', told_186(), len(panel.files_to_find()), 'files to find')
        problems = len(p.problems)
        p.files.append(str(mine))
        panel.find_files_button.click(); settle(); wait_160()
        asked = not p.files
        p.files.clear()
        new = [each.get('error') for each in p.problems[problems:]]
        del p.problems[problems:]
        say(asked and not new, f'Find files… asks for the folder: {asked}; errors: {[str(each)[-300:] for each in new]}')
        say(told_186()['bar'].startswith('Ready') and not panel.files_to_find(), f'and finds them all: {told_186()}')
    panel._recipe_dirty = False


def large_186(count=60000):
    """More files than GRIM looks through; the wanted ones are in the last folder of them."""
    from GRIM_Backend.assembly import recipe as module
    place, vehicle, where = moved_186('large', 'archive/zz')
    for number in range(count // 1000):
        folder = place / 'archive' / f'{number:03d}'
        folder.mkdir()
        for each in range(1000):
            (folder / f'{each}.txt').touch()
    panel.load_recipe_path(vehicle); settle(); wait_160()
    slower = module.time.monotonic
    started = slower()
    try:                                        # as if this drive took a second for each folder
        class Clock:
            seconds = 0.
            @classmethod
            def monotonic(cls):
                cls.seconds += 1.
                return cls.seconds
        module.time = Clock
        panel.find_files(place / 'archive'); settle(); wait_160()
    finally:
        module.time = time
    print(f'    a search that was not finished: {told_186()}')
    say(panel.files_to_find() == [] or 'None of the missing files is in' not in panel.status_label.text(), 'nothing is said that GRIM does not know')
    started = time.time()
    panel.load_recipe_path(vehicle); settle(); wait_160()
    panel.find_files(place / 'archive'); settle(); wait_160()
    print(f'    {count:,} files, looked through in {time.time() - started:.1f} s: {told_186()}')
    say(not panel.files_to_find(), 'found')
    empty = place / 'empty'
    empty.mkdir()
    panel.load_recipe_path(vehicle); settle(); wait_160()
    root = Path(place.anchor)
    walk, module.os.walk = module.os.walk, lambda folder, *more, **also: iter([(str(folder), [], ['nothing.txt'])])
    try:
        panel.find_files(root); settle(); wait_160()
    finally:
        module.os.walk = walk
    print(f'    a whole drive, {root}: {told_186()}')
    say(not panel.status_label.text().endswith('in .'), 'the drive is named')


def random_186(number):
    """What a person expects of the vehicle, its files, its results and the File menu, kept beside GRIM's own state."""
    seed = int(os.environ.get('SEED', '1'))
    draw = random.Random(seed)
    print(f'    {number} random steps, seed {seed}')
    place = rocket_170(f'random {seed}')
    (place / 'results').mkdir()
    names = [part.name for part in panel.vehicle_parts() if part.kind != 'body']
    data = set(there_186(place))
    outputs = [place / 'a.grim', place / 'b.grim', place / 'results' / 'c.grim', place / 'rocket_vehicle.grim']
    files = [place / 'a', place / 'b', place / 'c d', place / 'results' / 'a', place / 'rocket', place / 'v1.2']
    real_ = lambda path: os.path.normcase(os.path.realpath(path))       # a drive with a letter has another name, too
    same = lambda one, other: one is not None and other is not None and real_(one) == real_(other)
    form = dict(on=frozenset(names), output=place / 'rocket_vehicle.grim', file=None, recorded=None, dirty=True, draft=None)
    vehicles, results, seen, drafts = {}, {}, [], []        # by path: (parts, result); by path: parts; latest first
    fields, faults, counts, told = {}, [], {}, []
    vehicle_of = lambda output: output.with_name(output.stem + '.assembly.json')
    parts_of = lambda output: output.with_name(output.stem.removesuffix('_vehicle') + '_parts.grim')
    named = lambda path: path.name.removesuffix('.assembly.json')

    def field(on):
        """These parts, built by a script from the file of a vehicle that has them."""
        if on not in fields:
            from GRIM_Backend.assembly.headless import run_recipe
            from GRIM_Backend.assembly.recipe import write_feature_assembly_recipe
            from dataclasses import replace
            values = next(read_186(path).values for path, (parts, _output) in vehicles.items() if parts == on)
            apart = D / f'script {seed}'
            apart.mkdir(exist_ok=True)
            run_recipe(str(write_feature_assembly_recipe(replace(values, output_grim=str(apart / 'reference.grim')), apart / 'reference.assembly.json')), acknowledge_warnings=True)
            fields[on] = field_again(apart / 'reference.grim')
        return fields[on]

    def remember(path):
        seen[:] = [path, *(each for each in seen if not same(each, path))]

    def save(path):
        """What saving does with the state that is kept here."""
        vehicles[path] = form['on'], form['output']
        if form['draft'] in drafts:
            drafts.remove(form['draft'])
        form.update(file=path, recorded=form['output'], dirty=False, draft=None)
        remember(path)

    def leave_it(answer):
        """What happens to the vehicle on the form before another one comes: whether that may come, and what is asked."""
        if form['file'] is None:
            if form['dirty']:
                if form['draft'] in drafts:
                    drafts.remove(form['draft'])
                form['draft'] = object()
                drafts.insert(0, form['draft'])
                kept[form['draft']] = form['on'], form['output']
                form['dirty'] = False
            return True, 0
        if not form['dirty']:
            return True, 0
        if answer == 'Save':
            save(form['file'])
        return answer != 'Cancel', 1

    kept = {}

    def fresh():
        form.update(on=None, output=None, file=None, recorded=None, dirty=False, draft=None)

    def opened(path):
        parts, output = vehicles[path]
        form.update(on=parts, output=output, file=path, recorded=output, dirty=False, draft=None)
        remember(path)

    def compare():
        """The window and the folders against what is kept here."""
        found = []
        title = 'New vehicle' if form['file'] is None else f"Vehicle: {named(form['file'])}" + (' (not saved)' if form['dirty'] else '')
        if panel.vehicle_title.text() != title:
            found.append(f'the title is {panel.vehicle_title.text()!r}, not {title!r}')
        if form['on'] is not None:
            on = frozenset(part.name for part in panel.vehicle_parts() if part.kind != 'body' and part.used)
            if on != form['on']:
                found.append(f'on are {sorted(on)}, not {sorted(form["on"])}')
            if not same(Path(panel.output_picker.path()), form['output']):
                found.append(f"the result is {panel.output_picker.path()}, not {form['output']}")
        elif len(panel.vehicle_parts()) != 1 or panel.output_picker.path():
            found.append(f'not empty: {panel.vehicle_parts()}')
        wanted = set(data)
        for path, (parts, output) in vehicles.items():
            wanted |= {str(path.with_name(named(path) + end).relative_to(place)).replace(os.sep, '/') for end in ('.assembly.json', '.assembly.points.csv', '.assembly.lines.csv')}
            try:
                values = read_186(path).values
            except (OSError, ValueError) as error:
                found.append(f'{path.name} can not be read: {error}'); continue
            off = {*values.excluded_ids} if hasattr(values, 'excluded_ids') else None
            if not same(Path(values.output_grim), output):
                found.append(f'{path.name} has the result {values.output_grim}, not {output}')
            now = signature(values)
            if now != parts:
                found.append(f'{path.name} has {sorted(now)}, not {sorted(parts)}')
            for kind, end in (('point', 'points'), ('line', 'lines')):
                own = Path(getattr(values, f'{kind}_locations_csv'))
                if own.name != f'{named(path)}.assembly.{end}.csv' or not same(own.parent, path.parent):
                    found.append(f'{path.name} takes its {end} from {own}')
        for path, parts in results.items():
            wanted.add(str(path.relative_to(place)).replace(os.sep, '/'))
        there = set(there_186(place))
        if there != wanted:
            found.append(f'files too many {sorted(there - wanted)}, missing {sorted(wanted - there)}')
        shown = [text for text, _tip in recent_186()]
        current = form['file']
        listed = [each for each in seen if not same(each, current)]
        saved_names = [named(each) for each in seen]
        texts_ = [named(each) + (f'  ({each.parent.name})' if saved_names.count(named(each)) > 1 else '') for each in seen[:8] if not same(each, current)]
        saved_shown = [text for text in shown if ', not saved (' not in text]
        if saved_shown != texts_[:len(saved_shown)] or len(shown) < min(8, len(texts_)):
            found.append(f'Recent has {shown}, not {texts_}')
        unsaved = [each for each in drafts if each is not form['draft']]
        if len(shown) - len(saved_shown) != len(unsaved) and len(shown) < 8:
            found.append(f'Recent has {shown}, but {len(unsaved)} were left without saving')
        return found

    def signature(values):
        """The names of the parts that a saved vehicle uses."""
        used = set()
        for name in names:
            kind = next(part.kind for part in parts_seen if part.name == name)
            if kind == 'piece':
                used |= {each['name'] for each in values.pieces if each['name'] == name and each.get('enabled', True)}
            else:
                used |= {name for _ in [0] if not left_out(values, kind, name)}
        return frozenset(used)

    def left_out(values, kind, name):
        """Whether every place of a part is left out."""
        import csv
        with open(getattr(values, f'{kind}_locations_csv'), encoding='utf-8-sig', newline='') as file:
            rows_ = list(csv.DictReader(file))
        key = 'feature_id' if kind == 'line' else 'placement_id'
        key = key if key in rows_[0] else next(each for each in rows_[0] if each.endswith('_id') and each != 'dataset_id')
        places = {row[key] for row in rows_ if row['dataset_id'] == name}
        out = {str(each) for each in getattr(values, 'excluded_point_placement_ids' if kind == 'point' else 'excluded_line_ids')}
        return bool(places) and places <= out

    parts_seen = [part for part in panel.vehicle_parts() if part.kind != 'body']
    print('    parts:', [(part.kind, part.name) for part in parts_seen])

    def step(action):
        found = []
        if action == 'part' and form['on'] is not None:
            name = draw.choice(names)
            form['on'] = form['on'] ^ {name}
            check_part(name, name in form['on']); form['dirty'] = True
            told.append(f'{name} {"on" if name in form["on"] else "off"}')
        elif action == 'output' and form['on'] is not None:
            output = draw.choice([each for each in outputs if not same(each, form['output'])])
            told.append(f'result {output.relative_to(place)}')
            panel.output_picker.set_path(str(output)); panel._output_path_changed(); settle()
            form.update(output=output, dirty=True)
        elif action in ('build', 'build No', 'build Cancel') and form['on'] is not None:
            output = form['output']
            own = form['file'] is not None and (form['recorded'] is None or same(output, form['recorded']))
            vehicle = form['file'] if own else vehicle_of(output)
            asks = [each.name for each in (output, parts_of(output)) if each in results] + ([vehicle.name] if vehicle in vehicles and not same(vehicle, form['file']) else [])
            told.append(f"{action} into {output.relative_to(place)}, vehicle {vehicle.relative_to(place)}")
            answer = 'No' if action == 'build No' else 'Yes'
            before = {each: stamp(each) for each in (output, parts_of(output), vehicle)}
            asked_186.clear(); answers_186[:] = [answer]
            pressed = panel.build_button.isEnabled()
            panel.build_button.click()
            if action == 'build Cancel':
                p.pump(lambda: panel._active_kind == 'build' or not panel.job_is_running(), 60, 'the build')
                if panel._active_kind == 'build':
                    panel.cancel_operation_button.click()
            wait_160()
            listed = re.findall(r'\u2022 (.*)', asked_186[0][2]) if asked_186 else []
            if not pressed:
                found.append(f'Build can not be pressed: {told_186()}')
            if listed != asks:
                found.append(f'asked about {listed}, not {asks}')
            if asks and answer == 'No':
                if any(stamp(each) != before[each] for each in before):
                    found.append('written though the answer was No')
            elif action == 'build Cancel' and stamp(output) == before[output]:
                if stamp(vehicle) != before[vehicle]:
                    found.append('canceled, but the vehicle was saved')
                counts['canceled'] = counts.get('canceled', 0) + 1
            else:
                results[output] = form['on']
                if parts_of(output).exists():
                    results[parts_of(output)] = form['on']
                save(vehicle)
                if not same_170(field_again(output), field(form['on'])):
                    found.append(f'{output.name} is not what a script builds from the same vehicle')
        elif action == 'save':
            told.append('Save')
            if form['file'] is None:
                target = draw.choice(files)
                return save_as(target, panel.save_vehicle_action)
            menu_186(panel.save_vehicle_action)
            save(form['file'])
        elif action == 'save as':
            return save_as(draw.choice(files), panel.save_vehicle_as_action)
        elif action in ('new', 'open', 'recent', 'drop'):
            answer = draw.choice(['Save', 'Discard', 'Cancel'])
            there = [each for each in vehicles if not same(each, form['file'])]
            entries = recent_186()
            if action == 'new':
                told.append(f'New ({answer})')
                goes, asks = leave_it(answer)
                menu_186(panel.new_vehicle_action, answers=[answer])
                if goes:
                    fresh()
            elif action == 'recent' and entries:
                at = draw.randrange(len(entries))
                text, tip = entries[at]
                told.append(f'Recent {text} ({answer})')
                goes, asks = leave_it(answer)
                unsaved = ', not saved (' in text
                if unsaved:
                    rank = sum(', not saved (' in each for each, _ in entries[:at])
                    others = [each for each in drafts if each is not form['draft']]
                    # the one that is left now came later than those in the list
                    chosen = others[rank]
                menu_186(panel.recent_menu.actions()[at], answers=[answer])
                if goes and unsaved:
                    parts, output = kept[chosen]
                    form.update(on=parts, output=output, file=None, recorded=output, dirty=False, draft=chosen)
                elif goes:
                    opened(next(each for each in vehicles if str(each) == tip or same(each, tip)))
            elif action in ('open', 'drop') and there:
                chosen = draw.choice(there)
                told.append(f'{action} {chosen.relative_to(place)} ({answer})')
                goes, asks = leave_it(answer)
                if action == 'open':
                    menu_186(panel.open_vehicle_action, chosen, answers=[answer])
                else:
                    asked_186.clear(); answers_186[:] = [answer]
                    quiet_154(drop, [str(chosen.relative_to(D)).replace(os.sep, '/')]); settle(); wait_160()
                if goes:
                    opened(chosen)
            else:
                return None
            if len(asked_186) != asks:
                found.append(f'asked {asked_186}, but {asks} questions are needed')
        elif action == 'rocket' and form['on'] is None:
            told.append('the rocket is put together again')
            quiet_154(drop, [f'{place.relative_to(D)}/{name}' for name in ROCKET]); settle(); wait_160()
            form.update(on=frozenset(names), output=place / 'rocket_vehicle.grim', dirty=True)
        else:
            return None
        return found

    def save_as(target, action):
        """**Save as…**, or **Save** of a vehicle that has no file."""
        found = []
        path = target.with_name(target.name + '.assembly.json')
        with_ending = draw.random() < .6
        exists = path in vehicles
        answer = draw.choice(['Yes', 'No'])
        told.append(f'Save as {target.relative_to(place)}{"" if with_ending else " without its ending"} ({answer})')
        asks = int(exists and not with_ending)                      # otherwise the file window itself has asked
        before = form['output']
        if not (asks and answer == 'No') and form['on'] is not None:
            proposal = form['file'] is None and same(before, place / 'rocket_vehicle.grim')
            follows = form['file'] is not None and not same(form['file'], path) and same(before, form['recorded'])
            if proposal or follows:
                beside = form['file'] is None or same(before.parent, form['file'].parent)
                folder = path.parent if beside else before.parent
                name = target.name + '.grim'
                form['output'] = folder / (name if str((folder / name).relative_to(place)).replace(os.sep, '/') not in data else target.name + '_vehicle.grim')
        elif not (asks and answer == 'No'):
            return None                                             # an empty vehicle is not saved here
        menu_186(action, path if with_ending else target, answers=[answer])
        if len(asked_186) != asks:
            found.append(f'asked {asked_186}, but {asks} questions are needed')
        if not (asks and answer == 'No'):
            save(path)
        return found

    def stamp(path):
        try:
            return path.stat().st_mtime_ns, path.stat().st_size
        except OSError:
            return None

    kinds = ['part', 'output', 'build', 'build No', 'build Cancel', 'save', 'save as', 'new', 'open', 'recent', 'drop', 'rocket']
    done = 0
    while done < number and len(faults) < 6:
        action = draw.choices(kinds, [6, 3, 6, 1, 1, 3, 3, 2, 2, 3, 1, 9])[0]
        time.sleep(.012)                                            # so that one time is later than the other
        found = step(action)
        if found is None:
            continue
        done += 1
        counts[action] = counts.get(action, 0) + 1
        errors = [f"error {each.get('where')} {str(each.get('error'))[-300:]}" for each in p.problems]
        p.problems.clear()
        if os.environ.get('SAY'):
            print(f'    {done} {told[-1]}: {told_186()}', flush=True)
        for fault in [*found, *errors, *compare()]:
            faults.append(fault)
            print(f'      step {done}: {" | ".join(told[-6:])}: {fault}', flush=True)
        if any(faults):
            break
    say(not faults, f'{done} steps: {counts}, {len(vehicles)} vehicles, {len(results)} files of results, {len(drafts)} left without saving, {len(fields)} sets of parts')
    panel._recipe_dirty = False


def contents_186(place):
    return {name: (place / name).read_bytes() for name in there_186(place)}


def other_186():
    """Find files… goes by the name. Another file of that name has other content: is it told, as on opening the vehicle?"""
    place, vehicle, where = moved_186('other', 'moved')
    louder(where, 2.)                                                      # solved again, or another rocket.grim
    panel.load_recipe_path(vehicle); settle(); wait_160()
    panel.find_files(where); settle(); wait_160()
    print(f'    found by Find files…: {told_186()}')
    here = told_186()
    for name in ROCKET:
        shutil_186.copy(where / name, place / name)
    panel._recipe_dirty = False
    panel.load_recipe_path(vehicle); settle(); wait_160()
    print(f'    the same files, back in their place, on opening: {told_186()}')
    say(('rocket.grim changed' in here['below']) == ('rocket.grim changed' in told_186()['below']), 'both tell that rocket.grim is another one')


def failures_186():
    """The vehicle can't be written: at Save, at Save as and at the end of a build. Nothing may be half written."""
    place = rocket_170('failures')
    say(build_186() and told_186()['title'] == 'Vehicle: rocket_vehicle', f'built and saved: {told_186()}')
    files = ['rocket_vehicle.assembly.json', 'rocket_vehicle.assembly.points.csv', 'rocket_vehicle.assembly.lines.csv']
    for what in ('Save', 'Save as', 'Build'):
        for name in files:
            check_part('Latch', panel.vehicle_parts()[2].used == 0)
            other = place / 'other.grim'
            before = contents_186(place)
            asked_186.clear(); answers_186.clear()
            with held_170(place / name):
                if what == 'Save':
                    menu_186(panel.save_vehicle_action)
                elif what == 'Save as':
                    menu_186(panel.save_vehicle_as_action, place / files[0])
                else:
                    build_186()
            now, after = told_186(), contents_186(place)
            changed = sorted(each for each in {*before, *after} if before.get(each) != after.get(each))
            allowed = {'rocket_vehicle.grim', 'rocket_parts.grim'} if what == 'Build' else set()
            say(set(changed) <= allowed and name in now['below'] and '(not saved)' in now['title'] and not bad_170(),
                f'{what} while {name} is held: {now["below"]!r}, {now["title"]!r}, changed {changed}, raw words {bad_170()}')
            menu_186(panel.save_vehicle_action)
            say('(not saved)' not in told_186()['title'], f'      and once it is free: {told_186()["below"]!r}')
    # A folder that is gone, and a full disk.
    away = place / 'away'
    away.mkdir()
    menu_186(panel.save_vehicle_as_action, away / 'mine.assembly.json')
    panel.output_picker.set_path(str(place / 'other.grim')); panel._output_path_changed(); settle()
    menu_186(panel.save_vehicle_action)
    shutil_186.rmtree(away)
    check_part('Latch', panel.vehicle_parts()[2].used == 0)
    build_186()
    print(f'    the folder of the vehicle is gone, build: {told_186()}')
    say((place / 'other.grim').is_file() and 'not saved' in told_186()['below'], 'the result is there, and it says that the vehicle was not saved')
    before = contents_186(place)
    import GRIM_Backend.assembly.recipe as module
    kept = module.os.fsync

    def full(*_):
        raise OSError(28, 'No space left on device')
    module.os.fsync = full
    try:
        menu_186(panel.save_vehicle_as_action, place / 'full')
    finally:
        module.os.fsync = kept
    after = contents_186(place)
    say(after == before and 'full' not in told_186()['title'], f'a full disk at Save as: {told_186()}, files {sorted({*after} ^ {*before})}')
    panel._recipe_dirty = False


def offline_186():
    """Recent vehicles on a drive that is not connected: how long do the File menu, Save and Build take?"""
    place = rocket_170('offline')
    panel.save_recipe_path(place / 'here.assembly.json')
    away = r'\\192.0.2.{}\share' if REAL else '/offline/{}'                 # an address that nobody has
    places = [str(Path(away.format(number)) / f'vehicle {number}.assembly.json') for number in range(1, 4)]
    # One that was left without saving, with its files on such a drive.
    left = json_186.loads((place / 'here.assembly.json').read_text(encoding='utf-8'))
    for key in ('base_grim', 'surface_mesh', 'output_grim'):
        left['values'][key] = str(Path(away.format(9)) / Path(left['values'][key]).name)
    left['source_manifest'] = []
    asked, real_ = [], os.path.realpath
    if not REAL:                                    # each question about such a file waits for the drive
        def realpath(path, *rest, **more):
            if str(path).startswith('/offline'):
                asked.append(str(path)); time.sleep(.2)
            return real_(path, *rest, **more)
        os.path.realpath = realpath

    def times(what, do):
        asked.clear()
        started = time.time()
        do()
        took = time.time() - started
        print(f'    {what}: {took:.1f} s' + ('' if REAL else f', {len(asked)} questions to the drive'))
        return took if REAL else len(asked) / 10

    try:
        plain = times('Save, with nothing under Recent', lambda: menu_186(panel.save_vehicle_action))
        panel._recent_file().write_text(json_186.dumps({each: time.time() - at for at, each in enumerate(places)}), encoding='utf-8')
        took = times('the File menu, with three recent vehicles on such drives', recent_186)
        say(took < 1. if REAL else not took, 'the menu does not wait for them')
        say(times('the File menu once more', recent_186) < 1. if REAL else not times('the File menu once more', recent_186), 'nor the second time')
        took = times('Save', lambda: menu_186(panel.save_vehicle_action))
        say(took < plain + 1. if REAL else not took, 'Save does not wait for them')
        panel._recent_file().unlink()
        (panel._draft_path.parent / 'left.assembly.json').write_text(json_186.dumps(left), encoding='utf-8')
        took = times('the File menu, with a vehicle that was not saved and has its files there', recent_186)
        say(took < 1. if REAL else not took, 'the menu does not wait for them')
    finally:
        os.path.realpath = real_
    print('    Recent:', recent_186())
    (panel._draft_path.parent / 'left.assembly.json').unlink()


def groups_186():
    """What the 3-D view draws."""
    found = []
    for name in ('feature-assembly/body', 'feature-assembly/points', 'feature-assembly/lines'):
        try:
            group = space.scene_model.group(name)
        except (KeyError, ValueError, AttributeError):
            continue
        if group is not None and np.size(getattr(group, 'geometry', ())):
            found.append(group)
    return found


def view_186():
    """A vehicle whose files are gone is opened after another one: no shape of that one stays."""
    place = rocket_170('view one')
    first = body_drawn()
    one = panel.save_recipe_path(place / 'one.assembly.json')
    gone, vehicle, where = moved_186('view two', 'gone')
    panel.load_recipe_path(one); settle(); wait_160()
    say(body_drawn() == first, f'the first one is drawn: {body_drawn()}')
    panel.load_recipe_path(vehicle); settle(); wait_160()
    left = [each.path if hasattr(each, 'path') else each.name for each in groups_186()]
    print(f'    {told_186()}; in the view: {space.scene_canvas.feedback_text!r}, groups {left}')
    picture_186('view_missing')
    say(not left and 'rocket.grim was not found' in space.scene_canvas.feedback_text, 'nothing of the first one is left, and the view says why')
    panel.find_files(where); settle(); wait_160()
    say(body_drawn() == first, f'found again, it is drawn: {body_drawn()}, {told_186()}')
    panel._recipe_dirty = False


def sizes_186():
    """The message with Find files… in windows of several widths and all themes, and the open File menu. For the eye, and measured."""
    from PySide6.QtWidgets import QAbstractButton as Button
    place, vehicle, where = moved_186('sizes', 'gone')
    panel.load_recipe_path(vehicle); settle(); wait_160()
    kept = window.size()
    for theme in ('Dark', 'Colorful', 'Neutral Dark', 'Windows Classic'):
        window._apply_application_palette(theme, persist=False); p.pump()
        for wide, high in ((1024, 700), (1280, 800), (1900, 1000)):
            window.resize(wide, high); p.pump(); settle()
            bad = []
            for each in (panel.find_files_button, panel.next_step_action, panel.file_button, panel.build_button, panel.next_step_label):
                if not each.isVisibleTo(panel):
                    bad.append((each.text(), 'hidden')); continue
                short = each.width() < each.sizeHint().width() - 1 if isinstance(each, Button) else each.heightForWidth(each.width()) > each.height() + 1
                if short or not panel.rect().contains(each.geometry().translated(each.parentWidget().mapTo(panel, QPoint(0, 0)))):
                    bad.append((each.text(), each.geometry().getRect(), each.sizeHint().toTuple()))
            say(not bad, f'{theme}, {wide} x {high}: the message, Find files…, Show me, File and Build are whole: {bad}')
            picture_186(f'sizes_{theme}_{wide}'.replace(' ', '_'))
        menu = panel.file_button.menu()
        menu.popup(panel.file_button.mapToGlobal(QPoint(0, panel.file_button.height()))); p.pump()
        picture_186(f'menu_{theme}'.replace(' ', '_'), menu)
        menu.hide(); p.pump()
    window._apply_application_palette('Dark', persist=False)
    window.resize(kept); p.pump()


def names_186():
    """Names of vehicles with signs that menus, titles, or paths could take for something else."""
    place = rocket_170('names')
    names = ['R&D ship', 'save && exit', '100% <b>bold', "it's {here} [2] (3)", 'v1.2.3', 'Café 部品 Δ', 'two  blanks', 'rocket.assembly', 'x' * 120]
    if REAL:
        names[2] = '100% bold'                                    # < and > are not allowed there
    for name in names:
        target = place / f'{name}.assembly.json'
        menu_186(panel.save_vehicle_as_action, target)
        good = [target.is_file(), panel.vehicle_title.text() == f'Vehicle: {name}', Path(panel.output_picker.path()).name == f'{name}.grim',
                Path(read_186(target).values.point_locations_csv).name == f'{name}.assembly.points.csv']
        built_ = build_186() and (place / f'{name}.grim').is_file() and not asked_186
        menu_186(panel.new_vehicle_action)
        listed = [text for text, _tip in recent_186()]
        good.append(bool(listed) and listed[0] == name)
        menu_186(panel.recent_menu.actions()[0])
        good.append(panel.vehicle_title.text() == f'Vehicle: {name}' and told_186()['bar'] == 'Ready to build.')
        if name.startswith('x'):
            print(f'    {told_186()["bar"][:200]!r}, {told_186()["below"][:200]!r}')
        say(all(good) and built_, f'{name[:40]!r}: file, title, result, points, listed, opened again {good}, built {built_}, {asked_186}')
    long = window.minimumSizeHint().width()
    menu_186(panel.new_vehicle_action); usual = window.minimumSizeHint().width()
    say(long <= usual + 4, f'the window can still be as narrow as {long} px with a name of 120 letters, and {usual} px without; the menu is {panel.recent_menu.sizeHint().width()} px wide')
    picture_186('names'); panel.recent_menu.menuAction()
    recent_186(); picture_186('names_menu', panel.recent_menu)


def drafts_186():
    """Vehicles that were left without saving."""
    place = rocket_170('drafts')
    folder = panel._draft_path.parent
    unsaved = lambda: [text for text, _tip in recent_186() if ', not saved (' in text]
    before = len(unsaved())
    panel.skin_tol.lineEdit().setText('0.0x') if hasattr(panel.skin_tol, 'lineEdit') else None
    panel.body_turn.setText('half'); settle()                       # a half-typed form
    menu_186(panel.new_vehicle_action)
    print(f'    left with a turn that is no number: {told_186()}, Recent {unsaved()}')
    for number in range(11):
        quiet_154(drop, [f'drafts/{name}' for name in ROCKET]); settle(); wait_160()
        if number % 2:
            check_part('Latch', False)
        time.sleep(.02)
        menu_186(panel.new_vehicle_action)
    entries = unsaved()
    print(f'    11 more were left: Recent has {len(entries)}: {entries[:3]} …, files {len(list(folder.glob("*.assembly.json")))}')
    say(len(entries) >= 8 and not p.problems, 'the latest are listed')
    menu_186(panel.recent_menu.actions()[1])
    say(told_186()['title'] == 'New vehicle' and told_186()['bar'] == 'Ready to build.', f'one of them is opened: {told_186()}')
    files = len(list(folder.glob('*.assembly.json')))
    build_186()
    say(told_186()['title'] == 'Vehicle: rocket_vehicle' and len(list(folder.glob('*.assembly.json'))) == files - 1, f'built: {told_186()}, {files} -> {len(list(folder.glob("*.assembly.json")))} unsaved files')
    # The window is closed with work that was never saved: nothing is asked, and it is under Recent in the next window.
    menu_186(panel.new_vehicle_action)
    quiet_154(drop, [f'drafts/{name}' for name in ROCKET]); settle(); wait_160()
    asked_186.clear()
    say(panel.request_close() and not asked_186, f'closing asks nothing: {asked_186}')
    say(len(list(folder.glob('*.assembly.json'))) == files, 'and it is kept')
    panel._recipe_dirty = False


def rings_186():
    """A gap all the way around the body, whose two files were moved, and whose names are also those of other files."""
    from GRIM_Backend.tests.test_assembly_features import RingGaps
    make = RingGaps('round')
    place = make.dir = D / 'rings'
    place.mkdir(exist_ok=True)
    make.round('tube.grim', RingGaps.TUBE)
    make.round('notched.grim', [*RingGaps.TUBE[:2], *RingGaps.GAP, *RingGaps.TUBE[2:]], .02)
    shutil_186.copy(place / 'tube.grim', place / 'body.grim')
    panel.clear_all(); settle()
    panel.base_picker.set_path(str(place / 'body.grim')); panel._base_path_changed(); settle()
    quiet_154(drop, ['rings/tube.grim', 'rings/notched.grim']); settle()
    first, told_ = result_170(place, 'first.grim')
    say(first is not None and told_186()['title'] == 'Vehicle: first', f'built: {told_}, {there_186(place)}')
    for name in ('tube.grim', 'notched.grim', 'body.grim'):
        for folder in ('x/one', 'y/two') if name == 'tube.grim' else ('x/one',):
            (place / folder).mkdir(parents=True, exist_ok=True)
            shutil_186.copy(place / name, place / folder / name)
        (place / name).unlink()
    panel.load_recipe_path(place / 'first.assembly.json'); settle(); wait_160()
    print(f'    opened: {told_186()}, {[(part.name, part.problem) for part in panel.vehicle_parts()]}')
    panel.find_files(place); settle(); wait_160()
    say('Several files are named tube.grim' in told_186()['below'] and [Path(each).name for each in panel.files_to_find()] == ['tube.grim'], f'two of one name: {told_186()}')
    panel.find_files(place / 'x'); settle(); wait_160()
    second, told_ = result_170(place, 'second.grim')
    say(same_170(first, second), f'found: {told_}; the same result')


def sources_186():
    """The user's own CSV of a part is gone, though its points are saved with the vehicle."""
    place = rocket_170('sources')
    first, _told = result_170(place, 'first.grim')
    vehicle = panel._recipe_path
    for name in ('latches.csv', 'joint.csv'):
        (place / name).unlink()
    panel.load_recipe_path(vehicle); settle(); wait_160()
    print(f'    opened: {told_186()}')
    click_row(next(part.key for part in panel.vehicle_parts() if part.kind == 'line')); settle()
    print('    the page of the line:', [text for text in texts(panel.part_pages.currentWidget()) if 'csv' in text or 'found' in text])
    second, told_ = result_170(place, 'second.grim')
    say(same_170(first, second) and not told_186()['find'], f'built without them: {told_}')
    # Its points were moved away: named, found again, or chosen anew.
    (place / 'elsewhere').mkdir()
    shutil_186.move(place / 'second.assembly.points.csv', place / 'elsewhere')
    panel.load_recipe_path(place / 'second.assembly.json'); settle(); wait_160()
    said = told_186()
    panel.find_files(place / 'elsewhere'); settle(); wait_160()
    third, told_ = result_170(place, 'third.grim')
    say('second.assembly.points.csv was not found' in said['bar'] and said['find'] and same_170(first, third), f'the points themselves: {said}, then {told_}')


def old_186():
    """A vehicle that the version before saved in the tab: opened, built, saved again. OLD=folder with it, or one is made from a new one."""
    place = D / 'old'
    if os.environ.get('OLD'):
        shutil_186.copytree(os.environ['OLD'], place)
    else:
        rocket_170('old')
        say(result_170(place, 'from the version before.grim')[0] is not None, 'built')
        panel.output_picker.set_path(str(place / 'study.grim')); panel._output_path_changed(); settle()
        saved = panel.save_recipe_path(place / 'study.assembly.json')
        text = json_186.loads(saved.read_text(encoding='utf-8'))
        for kind, word in (('point', 'points'), ('line', 'lines')):
            os.replace(place / f'study.assembly.{word}.csv', place / f'study_{kind}_ab12cd34.csv')
            text['values'][f'{kind}_locations_csv'] = f'study_{kind}_ab12cd34.csv'
        text.update(name='Vehicle feature assembly', variant='Baseline')
        saved.write_text(json_186.dumps(text), encoding='utf-8')
    before = there_186(place)
    panel.clear_all(); settle()
    quiet_154(drop, ['old/study.assembly.json']); settle(); wait_160()
    say(told_186()['title'] == 'Vehicle: study' and told_186()['bar'] == 'Ready to build.' and not told_186()['below'], f'opened: {told_186()}')
    say(build_186() and same_170(field_again(place / 'study.grim'), field_again(place / 'from the version before.grim')), f'the same result: {told_186()}')
    print('    new files:', sorted(set(there_186(place)) - set(before)))
    from GRIM_Backend.assembly.headless import run_recipe
    values = read_186(place / 'study.assembly.json').values
    say([Path(values.point_locations_csv).name, Path(values.line_locations_csv).name] == ['study.assembly.points.csv', 'study.assembly.lines.csv'], 'its points and lines have the new names')
    os.remove(place / 'study.grim')
    run_recipe(str(place / 'study.assembly.json'), acknowledge_warnings=True)
    say(same_170(field_again(place / 'study.grim'), field_again(place / 'from the version before.grim')), 'and a script builds the same')


def script_186():
    """The saved vehicle without the window: validate, run, --json; another program's words when something is wrong."""
    place = rocket_170('script')
    first, _told = result_170(place, 'rocket ship.grim')
    vehicle = panel._recipe_path
    python = [sys.executable, '-W', 'ignore', '-m', 'GRIM_Backend.assembly.headless']
    environment = {**os.environ, 'PYTHONPATH': os.pathsep.join([str(tree), str(tree / 'tools/GHOST')])}
    def call(*words):
        out = place / 'said.txt'
        with open(out, 'w', encoding='utf-8') as file:
            code = subprocess_170.run([*python, *map(str, words)], stdout=file, stderr=subprocess_170.STDOUT, env=environment, cwd=str(D), timeout=200).returncode
        text = out.read_text(encoding='utf-8', errors='replace'); out.unlink()
        return code, text
    code, text = call('--quiet', 'validate', vehicle)
    print('    validate:', code, ' / '.join(text.split('\n')[:6])[:400])
    say(code == 0 and 'recipe' not in text.lower(), 'checked, and nothing says recipe')
    (place / 'rocket ship.grim').unlink()
    code, text = call('--quiet', '--json', 'run', vehicle, '--acknowledge-warnings') if '--json' in ' '.join(call('--help')[1].split()) else call('--quiet', 'run', vehicle, '--acknowledge-warnings')
    print('    run:', code, ' '.join(text.split())[:300])
    say(code == 0 and same_170(field_again(place / 'rocket ship.grim'), first), 'the same result')
    # The other settings of a line, as the guide has them: vehicle.values holds them.
    (place / 'own.py').write_text(
        'from GRIM_Backend.assembly.headless import Vehicle\n'
        'made = Vehicle("rocket.grim", "rocket.stl")\nmade.add_line("joint.grim", "joint.csv")\n'
        'made.values.line_response_settings["joint"]["grazing_taper_deg"] = 10.0\nmade.save("own.assembly.json")\nprint("saved")\n', encoding='utf-8')
    got = subprocess_170.run([sys.executable, '-W', 'ignore', str(place / 'own.py')], capture_output=True, text=True, env=environment, cwd=str(place), timeout=200)
    kept = json_186.loads((place / 'own.assembly.json').read_text(encoding='utf-8'))['values']['line_response_settings'] if (place / 'own.assembly.json').exists() else None
    say(got.returncode == 0 and kept and kept['joint']['grazing_taper_deg'] == 10., f'the fade of a line, set in a script: {kept} {got.stderr.strip()[-120:]}')
    os.rename(place / 'joint.grim', place / 'joint2.grim')
    code, text = call('--quiet', 'validate', vehicle)
    print('    without joint.grim:', code, ' '.join(text.split())[:300])
    say(code != 0 and 'joint.grim' in text and 'Traceback' not in text, 'the file is named')


def bare_186():
    """The box "Bare metal: correct slanted looks" in the window that adds a line, and the same one on the page of the line."""
    place = example_vehicle('bare')
    results = {}
    def on_page():
        click_row(next(part.key for part in panel.vehicle_parts() if part.kind == 'line')); settle()
        return next(each for each in panel.findChildren(QCheckBox) if each.text().startswith('Bare metal') and each.isVisibleTo(panel))
    results['page off'], _ = result_170(place, 'page_off.grim')
    on_page().setChecked(True); settle(); wait_160()
    results['page on'], _ = result_170(place, 'page_on.grim')
    for on in (True, False):
        click_row(next(part.key for part in panel.vehicle_parts() if part.kind == 'line')); settle()
        next(each for each in panel.findChildren(QPushButton) if each.text() == 'Remove' and each.isVisibleTo(panel)).click(); settle(); wait_160()
        seen = {}
        def fill(dialog):
            dialog.csv.set_path(str(place / 'seam.csv')); dialog.csv.editing_finished.emit()
            seen.update(first=dialog.bare_metal.isChecked(), response=Path(dialog.pickers['response'].path()).name, tip=dialog.bare_metal.toolTip())
            dialog.bare_metal.setChecked(on)
            picture_186(f'bare_{on}', dialog)
            dialog.accept()
            return dialog.result()
        p.on_dialog['LineDialog'] = fill
        panel._add_line(); settle(); wait_160()
        key = 'window on' if on else 'window off'
        say(seen['first'] is False and on_page().isChecked() is on, f'the box is unchecked at first, then {on}; the page of the line has it {on_page().isChecked()}; {seen}')
        results[key], told_ = result_170(place, key.replace(' ', '_') + '.grim')
    say(same_170(results['page on'], results['window on']) and same_170(results['page off'], results['window off'])
        and not same_170(results['page on'], results['page off']), 'the same results from the window and from the page, and the box changes them')
    panel._recipe_dirty = False


def click_186():
    """The File menu with the mouse: a click on File, on Recent, and on the first vehicle there; and with the keyboard."""
    from PySide6.QtCore import QTimer
    place = rocket_170('click')
    menu_186(panel.save_vehicle_as_action, place / 'one.assembly.json')
    menu_186(panel.save_vehicle_as_action, place / 'two.assembly.json')
    if REAL:
        in_front(window)
    seen = {}

    def on_recent():
        menu = panel.file_button.menu()
        seen['open'] = menu.isVisible()
        seen['entries'] = [(each.text(), each.isEnabled()) for each in menu.actions() if not each.isSeparator()]
        QTest.mouseMove(menu, menu.actionGeometry(panel.recent_menu.menuAction()).center())
        QTest.mouseClick(menu, Qt.LeftButton, Qt.NoModifier, menu.actionGeometry(panel.recent_menu.menuAction()).center())
        QTimer.singleShot(500, on_first)

    def on_first():
        seen['recent'] = [each.text() for each in panel.recent_menu.actions()], panel.recent_menu.isVisible()
        if pictures_186:
            pictures_186.mkdir(parents=True, exist_ok=True)
            (panel.recent_menu if panel.recent_menu.isVisible() else panel.file_button.menu()).grab().save(str(pictures_186 / 'clicked.png'))
        first = panel.recent_menu.actions()[0]
        QTest.mouseClick(panel.recent_menu, Qt.LeftButton, Qt.NoModifier, panel.recent_menu.actionGeometry(first).center())
        QTimer.singleShot(300, close)

    def close():                                                    # nothing may stay open, whatever happened
        for menu in (panel.recent_menu, panel.file_button.menu()):
            if menu.isVisible():
                seen.setdefault('stayed', []).append(menu.title()); menu.close()

    QTimer.singleShot(500, on_recent)
    QTest.mouseClick(panel.file_button, Qt.LeftButton)
    p.pump(lambda: panel.vehicle_title.text() == 'Vehicle: one', 10, 'the vehicle that was clicked')
    settle(); wait_160()
    say(seen.get('open') and seen.get('recent') == (['one'], True) and 'stayed' not in seen and told_186()['title'] == 'Vehicle: one', f'with the mouse: {seen}, {told_186()}')

    def by_keys():
        menu = QApplication.activePopupWidget()
        seen['keys'] = menu is panel.file_button.menu()
        for key in (Qt.Key_Down, Qt.Key_Down, Qt.Key_Down, Qt.Key_Down, Qt.Key_Return):         # New, Open, Recent, Save
            QTest.keyClick(menu, key)
            seen.setdefault('at', []).append(menu.activeAction().text() if menu.activeAction() else '')
        QTimer.singleShot(300, close)

    check_part('Latch', False)
    before = told_186()['title']
    panel.file_button.setFocus()
    QTimer.singleShot(500, by_keys)
    QTest.keyClick(panel.file_button, Qt.Key_Space)
    p.pump(lambda: panel.vehicle_title.text() == 'Vehicle: one', 10, 'the menu by the keyboard')
    p.pump(lambda: not panel.file_button.menu().isVisible(), 2, 'the end of the menu')
    settle(); wait_160()
    say(before == 'Vehicle: one (not saved)' and seen.get('keys') and told_186()['title'] == 'Vehicle: one', f'with the keyboard, Save: {before!r}, then {told_186()}, {seen.get("keys")}, {seen.get("at")}')
    say(not [part for part in panel.vehicle_parts() if part.name == 'Latch' and part.used], 'and it is saved as it is on the form')


def cases_186():
    """Single cases: study.json beside study.assembly.json, a removed part, saving while files are missing, closing with changes."""
    place = rocket_170('cases')
    menu_186(panel.save_vehicle_as_action, place / 'study.assembly.json')
    first, _ = result_170(place, 'first.grim')
    panel.load_recipe_path(place / 'study.assembly.json'); settle(); wait_160()
    lines = (place / 'latches.csv').read_text(encoding='utf-8').splitlines()
    (place / 'two latches.csv').write_text('\n'.join(lines[:3]) + '\n', encoding='utf-8')
    name = next(part.name for part in panel.vehicle_parts() if part.kind == 'point')
    panel.use_points('point', name, str(place / 'two latches.csv')); settle(); wait_160()
    menu_186(panel.save_vehicle_as_action, place / 'study.json')
    print(f'    saved as study.json: {told_186()}, files {[each for each in there_186(place) if each.startswith("study")]}')
    panel.load_recipe_path(place / 'study.assembly.json'); settle(); wait_160()
    count = next(part.placed for part in panel.vehicle_parts() if part.kind == 'point')
    said = told_186()
    second, _ = result_170(place, 'second.grim')
    say(same_170(first, second), f'study.assembly.json still has its own points: {count}, on opening {said}')
    # A part is removed, and the vehicle is saved.
    panel.load_recipe_path(place / 'first.assembly.json'); settle(); wait_160()
    panel.remove_vehicle_feature('point', name); settle(); wait_160()
    menu_186(panel.save_vehicle_action)
    print(f'    without its latches: {told_186()}, files {[each for each in there_186(place) if each.startswith("first")]}')
    panel.load_recipe_path(place / 'first.assembly.json'); settle(); wait_160()
    say([part.kind for part in panel.vehicle_parts()].count('point') == 0 and told_186()['bar'] == 'Ready to build.', f'opened again: {[part.name for part in panel.vehicle_parts()]}')
    # Files are missing: the vehicle can still be changed and saved, and nothing is lost of it.
    gone, vehicle, where = moved_186('cases gone', 'elsewhere')
    panel.load_recipe_path(vehicle); settle(); wait_160()
    check_part('Inlet', False)
    menu_186(panel.save_vehicle_action)
    said = told_186()
    for each in ROCKET:
        shutil_186.move(where / each, gone / each)
    panel.load_recipe_path(vehicle); settle(); wait_160()
    say(said['title'] == 'Vehicle: rocket ship' and told_186()['bar'] == 'Ready to build.' and [part.name for part in panel.vehicle_parts() if part.kind != 'body' and part.used] == ['Latch', 'joint'],
        f'saved while its files were missing: {said}; once they are back: {told_186()}')
    # GRIM is closed with changes.
    for answer, closes, on in (('Cancel', False, True), ('Discard', True, False), ('Save', True, True)):
        panel._recipe_dirty = False
        panel.load_recipe_path(vehicle); settle(); wait_160()
        check_part('Inlet', True)
        asked_186.clear(); answers_186[:] = [answer]
        closed = panel.request_close(); settle(); wait_160()
        asked = list(asked_186)
        panel._recipe_dirty = False
        panel.load_recipe_path(vehicle); settle(); wait_160()
        now = 'Inlet' in [part.name for part in panel.vehicle_parts() if part.kind != 'body' and part.used]
        say(closed is closes and len(asked) == 1 and now is (answer == 'Save'), f'closed with changes, {answer}: closes {closed}, the inlet is in the file {now}, asked {asked[0][2]!r}')
    panel._recipe_dirty = False


def kept_186():
    """No work of the user is lost without a word: a number that is typed by halves, Discard before a vehicle that can't be opened, a server that is not there now."""
    used = lambda: [part.name for part in panel.vehicle_parts() if part.kind != 'body' and part.used]
    place = rocket_170('kept')
    broken = place / 'broken.assembly.json'
    broken.write_text('{', encoding='utf-8')
    check_part('Latch', False)
    before = len(recent_186())
    panel.body_turn.setText('half'); settle()
    menu_186(panel.new_vehicle_action)
    listed = [text for text, _tip in recent_186()]
    if len(listed) > before:
        menu_186(panel.recent_menu.actions()[0])
    say(used() == ['Inlet', 'joint'], f'New with a half-typed turn: under Recent {listed}, opened from there {used()}, said {told_186()["below"]!r}')
    if not used():
        place = rocket_170('kept again'); check_part('Latch', False)
    panel.body_turn.setText(''); settle()
    menu_186(panel.save_vehicle_as_action, place / 'mine.assembly.json')
    check_part('Inlet', False)
    menu_186(panel.open_vehicle_action, broken, answers=['Discard'])
    say(told_186()['title'] == 'Vehicle: mine (not saved)' and used() == ['joint'], f'Discard, and then a vehicle that is damaged: {told_186()}, {used()}')
    asked_186.clear(); answers_186[:] = ['Cancel']
    closed = panel.request_close()
    say(not closed and len(asked_186) == 1, f'then GRIM is closed: closes {closed}, asked {[each[2] for each in asked_186]}')
    panel._recipe_dirty = False
    # A vehicle that was deleted leaves the list; one on a server that is not there now does not.
    gone = place / 'gone.assembly.json'
    gone.write_text('{}', encoding='utf-8')
    away = Path(r'\\192.0.2.7\share\on a server.assembly.json') if REAL else None
    gone.unlink()
    now = time.time()
    panel._recent_file().write_text(json_186.dumps({str(gone): now + 5, **({str(away): now + 4} if REAL else {})}), encoding='utf-8')
    for number, (path, stays) in enumerate([(gone, False)] + ([(away, True)] if REAL else [])):
        recent_186()
        entry = next((each for each in panel.recent_menu.actions() if each.text().startswith(path.name.split('.')[0])), None)
        started = time.time()
        menu_186(entry)
        listed = [text for text, _tip in recent_186()]
        say(any(text.startswith(path.name.split('.')[0]) for text in listed) is stays, f'{path.name}: {told_186()["below"]!r} after {time.time() - started:.1f} s, Recent {listed}')
    panel._recipe_dirty = False


ALL_186 = dict(kept=kept_186, cases=cases_186, click=click_186, bare=bare_186, rings=rings_186, sources=sources_186, old=old_186, script=script_186, walk=walk_186, forbidden=forbidden_186, large=large_186, random=random_186, other=other_186, failures=failures_186, offline=offline_186, view=view_186,
               sizes=sizes_186, names=names_186, drafts=drafts_186)
Box_186.question, Box_186.warning = answer_186('question'), answer_186('warning')
for part_186 in mine_186:
    name_, _, number_ = part_186.partition('=')
    print(f'== {part_186}', flush=True)
    ALL_186[name_](*([int(number_)] if number_ else []))
for problem in p.problems:
    print('PROBLEM', problem.get('where'), str(problem.get('error'))[:900])
print(f'=== {wrong} WRONG', flush=True)
window._confirm_python_script_close = lambda *_: True
panel._recipe_dirty = False
leave(int(bool(wrong)))
