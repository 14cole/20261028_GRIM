"""UPD-176: files of another kind, or with another ending, wherever the Assembly tab asks for a response.

    PYTHONPATH=orchestration/checks python other_files.py CHECKOUT OUT FILES [PART ...]        AT_MOST=…

FILES is a folder that UPD-123/rocket_files.py has written. The file dialogs also offer "All files", so a table, a mesh or a
copy with another ending can be chosen by mistake.

pages      in a saved vehicle that was built once: as the response of the body, of a part in place, of one at points and of a
           line; a check; then the right file again, and all has to be as before
rings      the same for a round body with a gap around it
empty      as the body of an empty vehicle
windows    in the windows for a new line and a new 3-D part, as the response and as "Without the gap"
dropped    on an empty vehicle and on one that has a body
No error may leave the page's own code, and the text has to name the file in GRIM's words. A part at points or along a line says
"find the missing response file for ..." of such a file, as it did before; that is counted as right.
"""
import sys
from pathlib import Path

mine_178 = sys.argv[4:] or ['pages', 'rings', 'empty', 'windows', 'dropped']
sys.argv[4:] = ['none']
__file__ = str(Path(__file__).resolve().parent / 'damaged_in_window.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nfor part_177 in mine_177:')[0], __file__, 'exec'), globals())


def others_178(place, whole):
    """Files that are no responses, and copies of a response with another ending."""
    numbers = io_177.BytesIO(); np.savez(numbers, a=np.arange(3.))
    made = {'table.csv': (files_170 / 'joint.csv').read_bytes(), 'mesh.stl': (files_170 / 'rocket.stl').read_bytes(), 'words.txt': b'nothing to see\n', 'nothing.txt': b'',
            'numbers.npz': numbers.getvalue(), 'more.zip': another_zip(), 'my.json': b'{"a": 1}', 'half.bak': whole[:len(whole) // 2], 'inside.bak': changed_inside(whole, 5),
            'HALF.GRIM': whole[:len(whole) // 2], 'WHOLE.GRIM': whole, 'whole.bak': whole, 'whole': whole}
    for name, content in made.items():
        (place / name).write_bytes(content)
    (place / 'folder.grim').mkdir(exist_ok=True)
    return [*made, 'folder.grim']


OLDER_178 = ('find the missing response file for', 'its response file was not found')      # said of a part whose file has another ending; as before


def named_178(name, *texts):
    """Whether a text names the file, or says that its ending is wrong. A whole response may be taken."""
    return name.lower().startswith('whole') or any(name in str(each) or 'must use the .grim extension' in str(each) or any(old in str(each) for old in OLDER_178) for each in texts)


def raw_178(name, *more):
    """Raw words, but a folder may be said to be missing: GRIM looks for a file."""
    return [each for each in raw_177(*more) if not (name == 'folder.grim' and 'folder.grim' in each and 'not found' in each) and not any(old in each for old in OLDER_178)]


def enter_178(picker, path):
    """The file typed or chosen: both end like this."""
    picker.set_path(str(path)); picker.editing_finished.emit(); settle(); wait_160()


def errors_178(faults):
    new = [str(each['error'])[:150] for each in p.problems[faults:]]
    del p.problems[faults:]
    return new


def pages_(place=None, first=None, pickers=None):
    if place is None:
        place, first = saved_175('other files')
    pickers = pickers or {'body': ('rocket.grim', lambda: panel.base_picker), 'piece': ('inlet.grim', lambda: panel.piece_page.picker),
                          'point': ('latch.grim', lambda: panel.vehicle_feature_controls['point']['response']), 'line': ('joint.grim', lambda: panel.vehicle_feature_controls['line']['response'])}
    seen = view_175()
    for kind, (right_, picker) in pickers.items():
        for name in others_178(place, (place / right_).read_bytes()):
            boxes.clear(); p.dialogs.clear(); faults = len(p.problems)
            key = next(part.key for part in panel.vehicle_parts() if part.kind == kind)
            click_row(key); settle()
            escaped = tried('chosen', enter_178, picker(), place / name)[1]
            line_, found = line_170(), raw_178(name, repr(boxes), *p.dialogs)
            now_ = [part for part in panel.vehicle_parts() if part.kind == kind]
            problems = [part.problem for part in now_ if part.problem]
            escaped += tried('at the check', check_160)[1]
            line_2 = line_170(); found += raw_178(name, repr(boxes), *p.dialogs)
            named = named_178(name, *line_, *line_2, *problems, repr(boxes))
            escaped += errors_178(faults)
            click_row(now_[0].key if now_ else key)
            back_ = tried('the right file again', enter_178, picker(), place / right_)[1]
            again_, more = tried('afterward', lambda: right_again_177(first, place, seen))
            off, after_ = again_ or (['nothing could be asked'], '')
            back_ += more + errors_178(faults)
            say(not found and named and not escaped and not back_ and not off, f'{kind}, {name}: {line_[0][:110]!r} {line_[1][:110]!r}; checked {line_2[0][:60]!r} {line_2[1][:130]!r}' + (f'; BAD {sorted(set(found))}' if found else '')
                + ('' if named else '; the file is not named') + (f'; ERRORS {sorted(set(escaped))}' if escaped else '') + (f'; the right file again: {sorted(set(back_))}' if back_ else '')
                + (f'; afterward not as before: {off} {after_}' if off else ''))
            panel._recipe_dirty = False


def rings_():
    place = round_177('round body')
    panel.clear_all(); settle()
    browse(panel.base_picker, 'round body/tube.grim'); settle(); wait_160()

    def answer(dialog):
        for name, file in ('response', 'notched.grim'), ('without_gap', 'without.grim'):
            dialog.pickers[name].set_path(str(place / file)); dialog.pickers[name].editing_finished.emit()
        dialog.name_edit.setText('Joint'); dialog.accept()
        return dialog.result()

    p.on_dialog['SolidDialog'] = answer
    panel.add_part_actions['piece'].trigger(); settle(); wait_160()
    panel.save_recipe_path(str(place / 'round.assembly.json')); settle(); wait_160()
    first, told_ = result_170(place)
    say(first is not None, f'a saved vehicle with a gap around it: {told_}')
    pages_(place, first, {'body': ('tube.grim', lambda: panel.base_picker)})
    pages_(place, first, {'ring': ('notched.grim', lambda: panel.ring_page.pickers['with_gap'])})
    pages_(place, first, {'ring': ('without.grim', lambda: panel.ring_page.pickers['without_gap'])})


def empty_():
    place = D / 'first file'; place.mkdir()
    for name in ('rocket.grim', 'rocket.stl'):
        shutil_170.copy(files_170 / name, place / name)
    for name in others_178(place, (place / 'rocket.grim').read_bytes()):
        panel.clear_all(); settle(); boxes.clear(); p.dialogs.clear(); faults = len(p.problems)
        escaped = tried('chosen', enter_178, panel.base_picker, place / name)[1]
        line_, found = line_170(), raw_178(name, repr(boxes), *p.dialogs)
        summary_ = panel.body_response_summary.text()
        named = named_178(name, *line_, summary_, *(part.problem for part in panel.vehicle_parts()))
        escaped += errors_178(faults)
        enter_178(panel.surface_picker, place / 'rocket.stl')
        back_ = tried('the right file', enter_178, panel.base_picker, place / 'rocket.grim')[1] + errors_178(faults)
        ready_ = panel.build_button.isEnabled() and not raw_177()
        say(not found and named and not escaped and not back_ and ready_, f'the first file is {name}: {line_[0][:130]!r} {line_[1][:130]!r}, on its page {summary_[:100]!r}' + (f'; BAD {sorted(set(found))}' if found else '')
            + ('' if named else '; the file is not named') + (f'; ERRORS {sorted(set(escaped))}' if escaped else '') + (f'; the right file then: {sorted(set(back_))}' if back_ else '') + ('' if ready_ else f'; and then it is not ready: {line_170()}'))
        panel._recipe_dirty = False
    panel.clear_all(); settle()


def windows_():
    place = round_177('windows')
    for name in ('rocket.grim', 'rocket.stl', 'latch.grim', 'latches.csv', 'joint.grim', 'joint.csv', 'inlet.grim'):
        shutil_170.copy(files_170 / name, place / name)
    cases = (('LineDialog', 'line', 'response', 'joint.grim', dict(csv='joint.csv')), ('LineDialog', 'line', 'without_gap', 'skin.grim', dict(csv='joint.csv', response='skin_with_gap.grim')),
             ('SolidDialog', 'piece', 'response', 'latch.grim', dict(csv='latches.csv')), ('SolidDialog', 'piece', 'response', 'inlet.grim', {}),
             ('SolidDialog', 'piece', 'without_gap', 'without.grim', dict(response='notched.grim')))
    for title, action, which, right_, others in cases:
        for name in others_178(place, (place / right_).read_bytes()):
            panel.clear_all(); settle()
            browse(panel.base_picker, 'windows/tube.grim' if right_ == 'without.grim' else 'windows/rocket.grim')
            if right_ != 'without.grim':
                browse(panel.surface_picker, 'windows/rocket.stl')
            settle(); wait_160()
            before, told_, faults = [part.key for part in panel.vehicle_parts()], [], len(p.problems)

            def answer(dialog):
                if others.get('csv'):
                    dialog.csv.set_path(str(place / others['csv'])); dialog.csv.editing_finished.emit(); settle()
                for key in ('response', 'without_gap'):
                    given_ = place / name if key == which else place / others[key] if key in others else None
                    if given_ is not None:
                        dialog.pickers[key].set_path(str(given_)); dialog.pickers[key].editing_finished.emit(); settle()
                told_.append(' / '.join(each.text() for each in (dialog.check, dialog.problem) if not each.isHidden() and each.text()))
                dialog.accept(); settle()
                told_.append('' if dialog.problem.isHidden() else dialog.problem.text())
                return dialog.result()

            p.on_dialog[title] = answer
            boxes.clear(); p.dialogs.clear()
            escaped = tried('in the window', lambda: (panel.add_part_actions[action].trigger(), settle(), wait_160()))[1]
            added, line_ = [part.label for part in panel.vehicle_parts() if part.key not in before], line_170()
            if added:
                escaped += tried('at the check', check_160)[1]
                line_ = (*line_, *line_170())
            found = raw_178(name, *told_, repr(boxes), *map(str, p.dialogs), *line_)
            named = named_178(name, *told_, *line_, repr(boxes), *(part.problem for part in panel.vehicle_parts()))
            escaped += errors_178(faults)
            say(not found and not escaped and named, f'{title}, {which}, {name}: {[each[:200] for each in told_ if each]}, added {added}, {[each[:110] for each in line_]}' + (f'; BAD {found}' if found else '')
                + ('' if named else '; the file is not named') + (f'; ERRORS {sorted(set(escaped))}' if escaped else ''))
            panel._recipe_dirty = False
    panel.clear_all(); settle()


def dropped_178():
    for on in ('an empty vehicle', 'a vehicle with a body'):
        folder = f'dropped_{on[:7]}'.replace(' ', '_')
        place = D / folder; place.mkdir(exist_ok=True)
        for name in ('rocket.grim', 'rocket.stl'):
            shutil_170.copy(files_170 / name, place / name)
        for name in others_178(place, (place / 'rocket.grim').read_bytes()):
            panel.clear_all(); settle()
            if on != 'an empty vehicle':
                quiet_154(drop, [f'{folder}/rocket.grim', f'{folder}/rocket.stl']); settle(); wait_160()
            boxes.clear(); questions.clear(); p.dialogs.clear(); faults = len(p.problems)
            escaped = tried('dropped', lambda: (quiet_154(drop, [f'{folder}/{name}']), settle(), wait_160()))[1]
            said_ = [str(each) for each in (*questions, *p.dialogs)] + ([repr(boxes)] if boxes else [])
            found = raw_178(name, *said_); escaped += [each for each in errors_178(faults) if 'TableImportDialog' not in each]     # a table that Plotting asks about
            say(not found and not escaped, f'on {on}, {name}: {line_170()[1][:170]!r}, asked {[each[:150] for each in said_]}, parts {[part.label for part in panel.vehicle_parts()]}' + (f'; BAD {found}' if found else '')
                + (f'; ERRORS {sorted(set(escaped))}' if escaped else ''))
            panel._recipe_dirty = False
    panel.clear_all(); settle()


for part_178 in mine_178:
    print('==', part_178, flush=True)
    {'dropped': dropped_178}.get(part_178, globals().get(part_178 + '_'))()
for problem in p.problems:
    print('PROBLEM', problem.get('where'), str(problem.get('error'))[:300])
print(f'=== {wrong} WRONG', flush=True)
window._confirm_python_script_close = lambda *_: True
panel._recipe_dirty = False
leave(int(bool(wrong)))
