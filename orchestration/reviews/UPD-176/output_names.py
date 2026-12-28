"""UPD-176: builds in the Assembly tab after the name of the output was confirmed, changed and changed back.

    PYTHONPATH=orchestration/checks python output_names.py CHECKOUT OUT FILES [PART ...]        SEED=… AT_MOST=…

FILES is a folder that UPD-123/rocket_files.py has written.

random=N   N random steps: another output name (with Browse, or typed), the same name in other forms, Check placements, a part
           checked or unchecked, another program that writes or deletes the output, Cancel during a build, "No" to the question,
           the vehicle saved and opened again, and builds. After each build with "Yes" the file has to be new at the first click
           and hold the parts that are checked, as a build from a script does. The script counts how often GRIM checks
           the placements, and compares it with what is needed. A refusal is right only when another program changed the output
           after the last check.
empty      Build with an empty output name: what GRIM says
"""
import os
import random
import sys
from pathlib import Path

mine_176 = sys.argv[4:] or ['empty', 'random=60']
sys.argv[4:] = ['none']
HERE_176 = Path(__file__).resolve().parent
__file__ = str(HERE_176.parent / 'UPD-170' / 'held_files.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nALL_170 = ')[0], __file__, 'exec'), globals())
import shutil as shutil_176
from PySide6.QtWidgets import QLineEdit, QPushButton                                # noqa: E402

field_176 = panel.output_picker.findChildren(QLineEdit)[0]
browse_176 = next(each for each in panel.output_picker.findChildren(QPushButton) if each.isVisibleTo(panel.output_picker))
model_176, checks_176 = type(panel.model), []                 # each new vehicle has a model of its own
prepare_176 = model_176.prepare_preview
model_176.prepare_preview = lambda *given, **more: checks_176.append(1) or prepare_176(*given, **more)
answers_176, asked_176 = [], []


def question_176(parent, title, text, *given, **more):
    asked_176.append((title, text))
    return QMessageBox.StandardButton.Yes if not answers_176 or answers_176.pop(0) else QMessageBox.StandardButton.No


def name_176(text, how):
    """The output's name as a user gives it."""
    if how == 'Browse':
        p.files.append(text); browse_176.click()
    else:
        field_176.setFocus(); field_176.selectAll()
        QTest.keyClicks(field_176, text) if how == 'keys' else field_176.setText(text)
        QTest.keyClick(field_176, Qt.Key.Key_Return)
    settle()


def target_176():
    """The file that the present name stands for, and the file of the parts beside it."""
    text = panel.output_picker.path()
    path = Path(text) if Path(text).is_absolute() else Path(panel.model.values.base_dir or os.getcwd()) / text
    path = path if str(path).lower().endswith('.grim') else Path(str(path) + '.grim')
    path = Path(os.path.realpath(path))
    return path, path.with_name(path.stem.removesuffix('_vehicle') + '_parts.grim')       # x.grim and x_vehicle.grim share x_parts.grim


def stamp_176(path):
    try:
        found = path.stat()
    except OSError:
        return None
    return found.st_mtime_ns, found.st_size, found.st_ino


def key_176(path):
    return os.path.normcase(str(path))


def reference_176(place, off):
    """The parts that are checked, built from a script of its own: the field."""
    import copy
    from GRIM_Backend.assembly.headless import run_recipe
    from GRIM_Backend.assembly.recipe import write_feature_assembly_recipe
    recipe = place / 'for the script.assembly.json'
    if hasattr(panel, 'recipe_values_with_vehicle_placements'):
        values, named = copy.deepcopy(panel.recipe_values_with_vehicle_placements(recipe)), dict(name='reference', variant='of the script')
    else:                                       # since UPD-186 a vehicle has no name but that of its file
        panel._pull_values()
        values, named = copy.deepcopy(panel.model.values), {}
    values.output_grim = str(place / 'reference.grim')
    write_feature_assembly_recipe(values, recipe, **named)
    run_recipe(str(recipe), acknowledge_warnings=True)
    return field_again(place / 'reference.grim')


def other_vehicle_176(output):
    """Since UPD-186 a build saves the vehicle too, and asks before it replaces the file of another one: that file, if there is one."""
    if not hasattr(panel, '_vehicle_of'):
        return []
    own, recorded = panel._recipe_path, panel._recorded_output
    file = output.with_name(output.stem + '.assembly.json')
    if own is not None and (not recorded or key_176(Path(os.path.realpath(recorded))) == key_176(output) or key_176(Path(os.path.realpath(own))) == key_176(file)):
        return []
    return [file] if file.exists() else []


def random_176(number):
    seed = int(os.environ.get('SEED', '1'))
    draw = random.Random(seed)
    print(f'== {number} random steps, seed {seed}')
    place = rocket_170(f'names {seed}')
    (place / 'sub').mkdir(exist_ok=True)
    forms = ['study.grim', 'other.grim', 'study_parts.grim', 'third', 'sub/study.grim']
    foreign = (place / 'joint.grim').read_bytes()
    from PySide6.QtWidgets import QMessageBox as box_
    kept_question = box_.question
    box_.question = staticmethod(question_176)
    references, faults, told, counts = {}, [], [], dict(builds=0, checks=0, refused=0, questions=0, canceled=0)
    # What GRIM knows: whether the plan is checked, for which file and in which state of it, and what it was built to.
    plan = dict(checked=False, path=None, guard=None, built=None)
    keys = [part.key for part in panel.vehicle_parts() if part.kind != 'body']
    off = set()

    def state(path):
        return tuple(map(stamp_176, path))

    def build(answer=True, stop=False):
        path = target_176()
        needed = not (plan['checked'] and not (plan['built'] and key_176(path[0]) == key_176(plan['built'])))
        there = [each for each in path if each.exists()] + other_vehicle_176(path[0])
        before = state(path)
        allowed = not needed and plan['path'] and key_176(plan['path']) == key_176(path[0]) and plan['guard'] != before
        checks_176.clear(); asked_176.clear(); answers_176[:] = [answer]
        panel.build_button.click()
        if stop:
            p.pump(lambda: panel._active_kind == 'build' or not panel.job_is_running(), 60, 'the build')
            if panel._active_kind == 'build':
                panel.cancel_operation_button.click()
        wait_160()
        line = line_170()
        counts['builds'] += 1; counts['checks'] += len(checks_176); counts['questions'] += len(asked_176)
        wrong_ = []
        if NEW_176 and len(checks_176) != needed:
            wrong_.append(f'{len(checks_176)} checks, needed {int(needed)}')
        if needed and checks_176:
            plan.update(checked=True, path=path[0], guard=before, built=None)
        if bool(there) != any(title == 'Replace the saved result?' for title, _ in asked_176) or len(asked_176) > 1:
            wrong_.append(f'{len(there)} files there, asked {asked_176}')
        after = state(path)
        if not answer and there:
            if after != before:
                wrong_.append('written though the answer was No')
        elif stop and after == before:
            if 'ancel' in line[1] and not (allowed and 'requested' in line[1]):
                counts['canceled'] += 1
            else:                                   # refused before Cancel came, or in the same moment
                counts['refused'] += 1; plan['checked'] = False
                if not allowed:
                    wrong_.append(f'neither canceled nor written: {line}')
        elif after[0] == before[0]:
            counts['refused'] += 1
            if not allowed:
                wrong_.append(f'nothing was written: {line}')
            plan['checked'] = False
        else:
            wanted = tuple(sorted(map(str, off)))
            if wanted not in references:
                references[wanted] = reference_176(place, off)
            if not same_170(field_again(path[0]), references[wanted]):
                wrong_.append(f'not the parts that are checked, {wanted} off')
            if os.path.normcase(f'Done. Saved {path[0].name}') not in os.path.normcase(line[0]) or line[1]:     # Windows: named as it was typed
                wrong_.append(f'says {line}')
            plan.update(checked=True, path=path[0], guard=None, built=path[0])
        if any(bad_170()):
            wrong_.append(f'raw words {bad_170()}')
        return wrong_

    for step in range(number):
        action = draw.choices(['name', 'same', 'check', 'part', 'foreign', 'build', 'no', 'cancel', 'open'], [6, 3, 2, 1, 2, 9, 1, 1, .5])[0]
        faults_ = []
        if action == 'name':
            form = draw.choice(forms)
            how = draw.choice(['Browse', 'typed'])
            text = str(place / form)
            if how == 'Browse' and not text.endswith('.grim'):
                how = 'typed'
            name_176(text, how); told.append(f'{form} {how}')
        elif action == 'same':
            now_ = target_176()[0]
            form = draw.choice(['again', 'Browse', 'without its ending', 'by a detour', 'other letters'])
            text = {'again': str(now_), 'Browse': str(now_), 'without its ending': str(now_)[:-5], 'by a detour': str(now_.parent / 'sub' / '..' / now_.name) if now_.parent == place else str(now_),
                    'other letters': str(now_.with_name(now_.name.upper())) if os.name == 'nt' else str(now_)}[form]
            name_176(text, 'Browse' if form == 'Browse' else 'typed'); told.append(f'the same, {form}')
        elif action == 'check':
            checks_176.clear(); before = state(target_176())
            check_160(); told.append('check')
            plan.update(checked=True, path=target_176()[0], guard=before, built=None)
            if len(checks_176) != 1 or not any(word in line_170()[0] for word in ('Ready', 'checked', 'Done. Saved')):     # a saved result stays named
                faults_.append(f'check: {len(checks_176)}, {line_170()}')
        elif action == 'part':
            key = draw.choice(keys)
            off ^= {key}
            row = next(row for row in range(panel.parts_table.rowCount()) if panel.vehicle_parts()[row].key == key)
            box = panel.parts_table.item(row, 0)
            box.setCheckState(Qt.CheckState.Unchecked if key in off else Qt.CheckState.Checked); settle(); wait_160()
            plan['checked'] = False; told.append(f'{key} {"off" if key in off else "on"}')
        elif action == 'foreign':
            path = draw.choice(target_176())
            if path.exists() and draw.random() < .5:
                path.unlink(); told.append(f'{path.name} deleted')
            else:
                time.sleep(.02); path.write_bytes(foreign); told.append(f'{path.name} written by another program')
        elif action == 'open':
            recipe = place / 'kept.assembly.json'
            panel.save_recipe_path(str(recipe)); settle(); wait_160()
            panel._recipe_dirty = False
            panel.load_recipe_path(str(recipe)); settle(); wait_160()
            plan['checked'] = False; told.append('saved and opened again')
        else:
            told.append(dict(build='build', no='build, No', cancel='build, Cancel')[action])
            faults_ += build(answer=action != 'no', stop=action == 'cancel')
        if os.environ.get('SAY'):
            print(f'   {step} {told[-1]}: {line_170()}, {counts}', flush=True)
        new = [each for each in p.problems]
        p.problems.clear()
        faults_ += [f"error {each.get('where')} {str(each.get('error'))[:200]}" for each in new]
        for fault in faults_:
            faults.append(fault); print(f'      step {step}: {" | ".join(told[-6:])}: {fault}', flush=True)
    panel._recipe_dirty = False
    box_.question = kept_question
    say(not faults, f'{number} steps: {counts}, {len(references)} sets of parts, {len(faults)} faults')


def empty_176():
    print('== an empty output name')
    place = rocket_170('empty name')
    for text in ('', '   '):
        checks_176.clear()
        panel.output_picker.set_path(text); panel._output_path_changed(); settle()
        line_ = line_170()
        pressed = panel.build_button.isEnabled()
        if pressed:
            panel.build_button.click(); wait_160()
        print(f'   {text!r}: Build {"can be pressed" if pressed else "is grayed out"}, before {line_}, after {line_170()}, {len(checks_176)} checks')
        say(not list(place.glob('*.grim.grim')) and not (place / '.grim').exists() and not bad_170(), '   nothing was written, no raw words')
    panel._recipe_dirty = False


NEW_176 = hasattr(panel, '_built_output')
print('the same output name again builds at once' if NEW_176 else 'the version before')
for part_176 in mine_176:
    name_, _, number_ = part_176.partition('=')
    random_176(int(number_)) if name_ == 'random' else empty_176()
for problem in p.problems:
    print('PROBLEM', problem.get('where'), str(problem.get('error'))[:300])
print(f'=== {wrong} WRONG', flush=True)
window._confirm_python_script_close = lambda *_: True
panel._recipe_dirty = False
leave(int(bool(wrong)))
