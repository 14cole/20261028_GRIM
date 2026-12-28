"""UPD-176 and the next one: response files that are damaged in several ways, in the window of GRIM.

    PYTHONPATH=orchestration/checks python damaged_in_window.py CHECKOUT OUT FILES [PART ...]        AT_MOST=…

FILES is a folder that UPD-123/rocket_files.py has written.

vehicle    each response of a saved vehicle replaced by a damaged one: the return to the window, its page, a check, a build;
           and all is right again once the file is
dropped    a damaged file dropped on an empty vehicle and on one that has a body
results    the built files, and the files that the vehicle was built from, damaged while the Results page is used
gaps       a round body with a gap around it, made from two solutions of GHOST, and a line whose response GRIM makes from two
           2-D files: the same with each of these files
dialogs    the windows for a new line and a new 3-D part, with a damaged file for each response and "Without the gap"
The page may not say that a file "was not found" that is there, nor show the words of Python, NumPy or zipfile.
"""
import os
import struct
import sys
from pathlib import Path

mine_177 = sys.argv[4:] or ['vehicle', 'dropped', 'results', 'gaps', 'dialogs']
sys.argv[4:] = ['none']
HERE_177 = Path(__file__).resolve().parent
__file__ = str(HERE_177.parent / 'UPD-175' / 'back_again.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nALL_175 = ')[0], __file__, 'exec'), globals())
import io as io_177
import random as random_177
import zipfile as zipfile_177

RAW = ('[Errno', '[WinError', 'pickle', 'magic number', 'Bad CRC', 'Error -', 'zip file version', 'compression method', 'not a zip file', 'codec', 'in the archive', 'ZipInfo',
       'encrypt', 'runcated', 'header', 'was not found', 'not found', 'No such file', 'Traceback')


def in_directory(content, offset, value):
    """One number in the first entry of the directory at the end of a zip file."""
    content = bytearray(content)
    at = content.index(b'PK\x01\x02')
    struct.pack_into('<H', content, at + offset, value)
    return bytes(content)


def another_zip():
    kept = io_177.BytesIO()
    with zipfile_177.ZipFile(kept, 'w') as archive:
        archive.writestr('readme.txt', 'nothing')
    return kept.getvalue()


def changed_inside(content, seed):
    draw, content = random_177.Random(seed), bytearray(content)
    for _ in range(40):
        content[draw.randrange(len(content) // 5, len(content) * 4 // 5)] = draw.randrange(256)
    return bytes(content)


def tried(what, function, *given):
    """An error that gets out of the page's own code, as GRIM would only write it to its console."""
    try:
        return function(*given), []
    except Exception as exc:
        return None, [f'{what}: {type(exc).__name__}: {str(exc)[:120]}']


KINDS = {
    'cut off': lambda c: c[:len(c) // 2],
    'bytes lost at the start': lambda c: c[1000:],
    'bytes lost in the middle': lambda c: c[:len(c) // 3] + c[len(c) // 3 + 3000:],
    'the first bytes changed': lambda c: b'XX' + c[2:],
    'zeros inside': lambda c: c[:len(c) // 3] + bytes(400) + c[len(c) // 3 + 400:],
    'a version that zipfile does not know': lambda c: in_directory(c, 6, 99),
    'a compression that zipfile does not know': lambda c: in_directory(c, 10, 99),
    **{f'40 bytes changed inside, {n}': (lambda c, n=n: changed_inside(c, n)) for n in range(1, 7)},
    'some text': lambda c: b'azimuth,rcs\n0,1\n',
    'another zip file': lambda c: another_zip(),
    'empty': lambda c: b'',
}


def raw_177(*more):
    """Each text with words that are not GRIM's own, or that are not true."""
    found = [*everything_170(), *(' '.join(str(each).split()) for each in more)]
    return sorted({each[:230] for each in found if any(word in each for word in RAW)})


def right_again_177(first, place, seen):
    """What is not as it was, once the file is right again and GRIM was left and entered once. The line above Save as keeps the last
    message until the next step, so its words are read after the build."""
    now_ = dict(ready=ready_175(), groups=view_175().keys() == seen.keys(), parts=not any(part.problem for part in panel.vehicle_parts()))
    line_ = line_170()
    got, _told = result_170(place)
    now_.update(build=same_170(got, first), words=not raw_177() and not bad_170(), view=view_175() == seen)       # a round body is drawn finer once it is checked
    return [key for key, right in now_.items() if not right], line_


def vehicle_():
    place, first = saved_175('changed files')
    each_kind_177(place, first, {'rocket.grim': 'body', 'latch.grim': 'point', 'joint.grim': 'line', 'inlet.grim': 'piece'})


def each_kind_177(place, first, keys):
    """Each of these files damaged in every way, in a saved vehicle that was built once."""
    seen = view_175()
    for name, kind in keys.items():
        path = place / name
        whole_, stamp_ = path.read_bytes(), path.stat().st_mtime_ns
        for how, change in KINDS.items():
            boxes.clear(); faults = len(p.problems)
            path.write_bytes(change(whole_))
            escaped = tried('at the return', lambda: (activate(), settle(), wait_160()))[1]
            key = next((part.key for part in panel.vehicle_parts() if part.kind == kind), None)
            escaped += tried('its page', lambda: (click_row(key), settle()))[1]
            found, line_ = raw_177(repr(boxes)), line_170()
            escaped += tried('at the check', check_160)[1]
            found += raw_177(repr(boxes)); line_2 = line_170()
            made_, more = tried('at the build', result_170, place) if panel.build_button.isEnabled() else ((None, 'Build is grayed out'), [])
            escaped += more
            found += raw_177(repr(boxes)) + ([f'built from a damaged file: {made_[1]}'] if made_ and made_[0] is not None and not same_170(made_[0], first) else [])
            escaped += [str(each['error'])[:150] for each in p.problems[faults:]]
            path.write_bytes(whole_)
            back_, more = tried('afterward', lambda: (activate(), settle(), wait_160()))
            escaped += more
            del p.problems[faults:]
            again_, more = tried('afterward', lambda: right_again_177(first, place, seen))
            escaped += more
            off, now_ = again_ or (['nothing could be asked'], '')
            say(not found and not off and not escaped, f'{name}, {how}: {line_[0][:70]!r} {line_[1][:120]!r}; checked {line_2[0][:60]!r} {line_2[1][:150]!r}' + (f'; BAD {sorted(set(found))}' if found else '')
                + (f'; ERRORS {sorted(set(escaped))}' if escaped else '') + (f'; afterward not as before: {off} {now_}' if off else ''))
            panel._recipe_dirty = False


def dropped_():
    whole_ = (files_170 / 'rocket.grim').read_bytes()
    for on in ('an empty vehicle', 'a vehicle with a body'):
        for how, change in KINDS.items():
            folder = f'dropped {on[:7]} {how[:20]}'.replace(' ', '_')
            place = D / folder; place.mkdir(exist_ok=True)
            panel.clear_all(); settle()
            for name in ('rocket.grim', 'rocket.stl'):
                shutil_170.copy(files_170 / name, place / name)
            if on != 'an empty vehicle':
                quiet_154(drop, [f'{folder}/rocket.grim', f'{folder}/rocket.stl']); settle(); wait_160()
            (place / 'given.grim').write_bytes(change(whole_))
            boxes.clear(); questions.clear(); p.dialogs.clear()
            quiet_154(drop, [f'{folder}/given.grim']); settle(); wait_160()
            said_ = [str(each) for each in (*questions, *p.dialogs)] + ([repr(boxes)] if boxes else [])
            found = raw_177(*said_)
            say(not found, f'on {on}, {how}: {line_170()[1][:170]!r}, asked {[each[:150] for each in said_]}, parts {[part.label for part in panel.vehicle_parts()]}' + (f'; BAD {found}' if found else ''))
            panel._recipe_dirty = False
    panel.clear_all(); settle()


def results_():
    place, first = saved_175('results')
    results = space.response_comparison
    out = place / 'whole.grim'
    panel.output_picker.set_path(str(out)); panel._output_path_changed(); settle()
    push_170(panel.build_button)

    def done_():
        p.pump(lambda: results._thread is None and results._pending is None, 60, 'the Results page'); settle()

    done_(); turn, rows_ = 0, results.table.rowCount()
    for name in ('whole.grim', 'whole_parts.grim', 'rocket.grim', 'latch.grim'):
        path = place / name
        whole_, stamp_ = path.read_bytes(), path.stat().st_mtime_ns
        for how, change in {'gone': None, 'its folder gone': None, **KINDS}.items():
            faults = len(p.problems)
            away = place.with_name(place.name + ' away')
            path.unlink() if how == 'gone' else place.rename(away) if change is None else path.write_bytes(change(whole_))
            results._known.clear(); turn += 1
            lists = [each for each in (results.frequency, results.elevation, results.polarization) if each.count() > 1]
            list_ = lists[turn % len(lists)]; list_.setCurrentIndex((list_.currentIndex() + 1) % list_.count())
            done_()
            told_ = results.status.text()
            found = raw_177(told_)
            new = [each['error'] for each in p.problems[faults:]]
            named = name in told_ or not told_ and results.table.rowCount() == rows_          # nothing had to be read again
            if how == 'its folder gone':
                away.rename(place)
                found, named = [each for each in raw_177(told_) if 'was not found' not in each], str(place) in told_
            elif how == 'gone':
                found = [each for each in raw_177(told_) if f'{name} was not found.' not in each]
            path.write_bytes(whole_); os.utime(path, ns=(stamp_, stamp_))
            say(not found and named and not new, f'{name}, {how}: {told_[:230]!r}' + (f'; BAD {found}' if found else '') + ('' if named else '; the file is not named') + (f'; errors {new[:2]}' if new else ''))
    panel._recipe_dirty = False


def round_177(folder):
    """A round body with a gap around it, and a line on it whose 2-D response comes from two files."""
    from GRIM_Backend.tests.test_assembly_features import RingGaps
    place = D / folder; place.mkdir()
    make = RingGaps('round'); make.dir = place
    tube, notched = RingGaps.TUBE, [*RingGaps.TUBE[:2], *RingGaps.GAP, *RingGaps.TUBE[2:]]
    ghz = float(np.load(files_170 / 'joint.grim', allow_pickle=False)['frequencies'][0])
    for name, outline, gap in (('tube.grim', tube, 0.), ('without.grim', tube, 0.), ('notched.grim', notched, .02)):
        make.round(name, outline, gap, frequency=ghz)
    flat(f'{folder}/skin.grim', 0.), flat(f'{folder}/skin_with_gap.grim', 1.)
    side(f'{folder}/door.csv', 3.93701, (5., 0., -10.))
    return place


def gaps_():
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
    panel.add_line(dict(points_csv=str(place / 'door.csv'), response=str(place / 'skin_with_gap.grim'), without_gap=str(place / 'skin.grim'), name='door', mirror='', flip_drawing=False,
                        onto_surface=False)); settle(); wait_160()
    print('  ', [(part.kind, part.label, Path(part.source).name) for part in panel.vehicle_parts()], line_170())
    panel.save_recipe_path(str(place / 'round.assembly.json')); settle(); wait_160()
    first, told_ = result_170(place)
    say(first is not None, f'a saved vehicle with a gap around it: {told_}')
    difference = next(Path(part.source).name for part in panel.vehicle_parts() if part.kind == 'line')
    each_kind_177(place, first, {'tube.grim': 'body', 'notched.grim': 'ring', 'without.grim': 'ring', difference: 'line'})


def dialogs_():
    place = round_177('windows')
    for name in ('rocket.grim', 'rocket.stl', 'latch.grim', 'latches.csv', 'joint.grim', 'joint.csv', 'inlet.grim'):
        shutil_170.copy(files_170 / name, place / name)
    asked = {'LineDialog': (('line', 'response', 'joint.grim', dict(csv='joint.csv')), ('line', 'response', 'skin_with_gap.grim', dict(csv='joint.csv', without_gap='skin.grim')),
                            ('line', 'without_gap', 'skin.grim', dict(csv='joint.csv', response='skin_with_gap.grim'))),
             'SolidDialog': (('piece', 'response', 'latch.grim', dict(csv='latches.csv')), ('piece', 'response', 'inlet.grim', {}), ('piece', 'response', 'notched.grim', dict(without_gap='without.grim')),
                             ('piece', 'without_gap', 'without.grim', dict(response='notched.grim')))}
    for title, cases in asked.items():
        for action, which, name, others in cases:
            path = place / name; whole_ = path.read_bytes()
            for how, change in KINDS.items():
                faults = len(p.problems)
                panel.clear_all(); settle()
                body = 'windows/tube.grim' if 'hout' in name or 'notched' in name else 'windows/rocket.grim'
                browse(panel.base_picker, body)
                if 'rocket' in body:
                    browse(panel.surface_picker, 'windows/rocket.stl')
                settle(); wait_160()
                before, found, told_ = [part.key for part in panel.vehicle_parts()], [], []
                path.write_bytes(change(whole_))

                def answer(dialog):
                    if others.get('csv'):
                        dialog.csv.set_path(str(place / others['csv'])); dialog.csv.editing_finished.emit(); settle()
                    for key in ('response', 'without_gap'):
                        given_ = path if key == which else place / others[key] if key in others else None
                        if given_ is not None:
                            dialog.pickers[key].set_path(str(given_)); dialog.pickers[key].editing_finished.emit(); settle()
                    told_.append(' / '.join(each.text() for each in (dialog.check, dialog.problem) if not each.isHidden() and each.text()))
                    dialog.accept(); settle()
                    told_.append('' if dialog.problem.isHidden() else dialog.problem.text())
                    return dialog.result()

                p.on_dialog[title] = answer
                boxes.clear(); p.dialogs.clear()
                escaped = tried('in the window', lambda: (panel.add_part_actions[action].trigger(), settle(), wait_160()))[1]
                added = [part.label for part in panel.vehicle_parts() if part.key not in before]
                line_ = line_170()
                if added:                           # what is inside may be read only at the check
                    escaped += tried('at the check', check_160)[1]
                    line_ = (*line_, *line_170())
                found += raw_177(*told_, repr(boxes), *map(str, p.dialogs), *line_)
                named = any(name in each for each in (*told_, *line_, repr(boxes))) or any(name in str(part.problem) for part in panel.vehicle_parts())
                escaped += [str(each['error'])[:150] for each in p.problems[faults:]]; del p.problems[faults:]
                path.write_bytes(whole_)
                say(not found and not escaped and named, f'{title}, {which}, {name}, {how}: {[each[:200] for each in told_ if each]}, added {added}, {[each[:110] for each in line_]}' + (f'; BAD {found}' if found else '')
                    + ('' if named else '; the file is not named') + (f'; ERRORS {sorted(set(escaped))}' if escaped else ''))
                panel._recipe_dirty = False
    panel.clear_all(); settle()


for part_177 in mine_177:
    print('==', part_177, flush=True)
    globals()[part_177 + '_']()
for problem in p.problems:
    print('PROBLEM', problem.get('where'), str(problem.get('error'))[:300])
print(f'=== {wrong} WRONG', flush=True)
window._confirm_python_script_close = lambda *_: True
panel._recipe_dirty = False
leave(int(bool(wrong)))
