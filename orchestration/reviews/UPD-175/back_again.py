"""UPD-175: files of a vehicle that go missing and are there again, in the Assembly tab.

    PYTHONPATH=orchestration/checks python back_again.py CHECKOUT OUT FILES [PART ...]        SEED=… AT_MOST=…

FILES is the folder with the rocket (rocket.grim, rocket.stl, inlet.grim, latch.grim, latches.csv, joint.grim, joint.csv).

each       each file of a saved vehicle renamed, its folder renamed, or deleted and copied back: what GRIM says while it is gone,
           that nothing is read again meanwhile, and that one return to the window is enough once it is back
private    the same with a folder that this user may no longer enter, and later may again
           (on Linux as root only without two rights: capsh --drop=cap_dac_override,cap_dac_read_search -- -c '…')
opened     a saved vehicle that is opened while each of its files, or all of them, are gone
around     the two files of a gap all the way around, and the body
changed    unsaved changes stay while a file is gone and when it is back; another file chosen meanwhile stays
often      how often the disk is asked at a return to the window, and how long that takes on a slow drive (told, compared with before)
random=N   N random steps; in the end every file is back, and the build is that of the start
"""
import os
import sys
from pathlib import Path

mine_175 = sys.argv[4:] or ['each', 'opened', 'around', 'changed', 'often', 'random=60']
sys.argv[4:] = ['none']
HERE_175 = Path(__file__).resolve().parent
__file__ = str(HERE_175.parent / 'UPD-170' / 'held_files.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nALL_170 = ')[0], __file__, 'exec'), globals())
import contextlib
import re as re_175
import shutil as shutil_175

NEW_175 = hasattr(panel, 'files_changed')
bad_all, summary_175 = bad_170, set()
from GRIM_Backend.assembly.model import response_summary as response_summary_175
PLAIN_175 = response_summary_175(str(D / 'no such file.grim')).endswith('was not found.')          # since UPD-176


def bad_170():
    """Raw or wrong texts. Before UPD-176 two of them show Python's own words and are only told: the summary of a response that is
    gone, and the line above Save as when the view is drawn anew while a placement CSV of the vehicle itself is gone."""
    found = bad_all()
    if PLAIN_175:
        return found
    gone = [each for each in found if each.startswith(('Response summary unavailable: [Errno 2]', 'Response summary unavailable: [WinError 2]', 'Response summary unavailable: [WinError 3]'))
            or re_175.search(r'vehicle_(line|point)_\w+\.csv: cannot read', each)]
    summary_175.update(re_175.sub(r'^.*vehicle_(line|point)_\w+', r'vehicle_\1_…', each.split("'")[0]).strip()[:90] for each in gone)
    return [each for each in found if each not in gone]


print('files that are back are noticed' + (', and missing ones are named in plain words' if PLAIN_175 else '') if NEW_175 else 'the version before')


def files_175():
    """The files that the vehicle needs, as GRIM lists them: the body's, the responses, and its own placement CSVs."""
    values = panel.model.values
    names = [values.base_grim, values.surface_mesh, *values.point_datasets.values(), *values.line_datasets.values(), *(piece['response'] for piece in values.pieces),
             values.point_locations_csv, values.line_locations_csv]
    found = []
    for name in names:
        if name and (path := Path(name) if Path(name).is_absolute() else Path(values.base_dir or '.') / name) not in found:
            found.append(path)
    return found


def saved_175(folder):
    """The rocket as a saved vehicle, its field, and what the tab says and shows then."""
    place = rocket_170(folder)
    panel.save_recipe_path(str(place / 'my rocket.assembly.json')); settle(); wait_160()
    first, told_ = result_170(place)
    panel.save_recipe_path(str(place / 'my rocket.assembly.json')); settle(); activate()
    say(first is not None and not panel._recipe_dirty, f'a saved vehicle: {told_}, {[part.label for part in panel.vehicle_parts()]}')
    return place, first


def view_175():
    """What the 3-D view shows: every group with its number of points."""
    model = space.scene_model
    return {key: len(model.group(key).geometry.faces) if hasattr(model.group(key).geometry, 'faces') else model.group(key).source_count for key in sorted(model.group_ids)}


def ready_175():
    return panel.next_step_label.text().startswith(('Ready to build', 'Done')) and panel.build_button.isEnabled()


def fine_175(first, place, seen, dirty=False):
    """Everything is as it was, after the file is back and one return to the window."""
    now_ = dict(ready=ready_175(), view=view_175() == seen, saved=panel._recipe_dirty is dirty, words=not bad_170(), parts=not any(part.problem for part in panel.vehicle_parts()))
    line_ = line_170()
    got, told_ = result_170(place)
    now_['build'] = same_170(got, first)
    if not dirty:
        panel.save_recipe_path(str(place / 'my rocket.assembly.json')); settle(); wait_160()
    return [key for key, right in now_.items() if not right], line_


@contextlib.contextmanager
def gone_175(path, how):
    path = Path(path)
    if how == 'renamed':
        away = path.with_name(path.name + '.away'); path.rename(away)
        yield
        away.rename(path)
    elif how == 'the folder renamed':
        away = path.parent.with_name(path.parent.name + ' away'); path.parent.rename(away)
        yield
        away.rename(path.parent)
    else:
        kept = path.read_bytes(); path.unlink()
        yield
        time.sleep(.02); path.write_bytes(kept)


def missing_175(path, first, place, seen, holding, what):
    faults, told_ = len(p.problems), ''
    boxes.clear()
    with holding:
        activate()
        line_, problems_ = line_170(), {part.label: part.problem for part in panel.vehicle_parts() if part.problem}
        dirty, bad = panel._recipe_dirty, bad_170()
        jobs, back = watch_jobs()
        for _ in range(5):
            activate()
        back()
        built_ = result_170(place) if panel.build_button.isEnabled() else (None, 'Build is grayed out')
        named = ' left' in str(built_[1]) or ' left' in line_[0]            # what is missing is told by Build, or before
        bad += bad_170()
        if panel._recipe_dirty and not dirty:
            panel._set_recipe_dirty(False) if 'value' in panel._set_recipe_dirty.__code__.co_varnames else setattr(panel, '_recipe_dirty', False)
    activate(); settle(); wait_160()
    off, now_ = fine_175(first, place, seen)
    new = [each['error'] for each in p.problems[faults:]]
    say(not off and not bad and not new and not boxes and not dirty and (named or built_[0] is not None) and not jobs,
        f'{what}: while it is gone {line_}, {len(jobs)} jobs in 5 returns {sorted(set(map(str, jobs)))[:2]}, a build {built_[1] if built_[0] is None else "is done from what was read"}; back: {now_}'
        + (f'; not as before: {off}' if off else '') + (f'; bad {bad}' if bad else '') + (f'; errors {new[:2]}' if new else '') + (f'; boxes {boxes}' if boxes else '') + ('; counts as changed' if dirty else ''))


def each_175():
    place, first = saved_175('gone')
    seen = view_175()
    for path in files_175():
        for how in ('renamed', 'deleted and copied back'):
            missing_175(path, first, place, seen, gone_175(path, how), f'{path.name} {how}')
    missing_175(place / 'rocket.grim', first, place, seen, gone_175(place / 'rocket.grim', 'the folder renamed'), 'the whole folder renamed')


def private_175():
    for name in [each for each in ROCKET if not each.endswith('.csv')]:
        private = D / 'private'
        shutil_175.rmtree(private, ignore_errors=True); private.mkdir()
        place = D / 'free'; place.mkdir(exist_ok=True)
        for each in ROCKET:
            shutil_175.copy(files_170 / each, (private if each == name else place) / each)
        panel._recipe_dirty = False; panel.clear_all(); settle()
        quiet_154(drop, [f'{"private" if each == name else "free"}/{each}' for each in ROCKET])
        choose(panel.surface_units, 'inches'); choose(panel.coordinate_units, 'inches'); settle()
        panel.save_recipe_path(str(place / 'my rocket.assembly.json')); settle(); wait_160()
        first, _ = result_170(place)
        panel.save_recipe_path(str(place / 'my rocket.assembly.json')); settle(); activate()
        missing_175(private / name, first, place, view_175(), private_170(private), f'{name} in a folder without rights')
    # the vehicle itself, with its own placement CSVs, in such a folder
    private = D / 'private'
    shutil_175.rmtree(private, ignore_errors=True); private.mkdir()
    place, first = saved_175('beside')
    panel.save_recipe_path(str(private / 'my rocket.assembly.json')); settle(); wait_160()
    print('      in the folder without rights:', sorted(each.name for each in private.iterdir()), '; the vehicle needs', [str(path.relative_to(D)) if D in path.parents else path.name for path in files_175()])
    faults = len(p.problems)
    with private_170(private):
        for what, act in (('back in the window', activate), ('a check', check_160), ('a build', lambda: result_170(place))):
            act(); print(f'      {what}: {line_170()}, {bad_170()}')
    activate(); settle()
    for _ in range(3):
        if ready_175():
            break
        print(f'      back: {line_170()}, the button {panel.next_step_action.text()!r} {not panel.next_step_action.isHidden()}')
        if not panel.next_step_action.isHidden():
            panel.next_step_action.click(); settle(); wait_160()
    got, told_ = result_170(place)
    say(same_170(got, first) and not p.problems[faults:], f'the vehicle and its own placement CSVs in a folder without rights: {told_}, {[each["error"] for each in p.problems[faults:]][:2]}')


def opened_175():
    place, first = saved_175('opened')
    kept, seen, needs = place / 'my rocket.assembly.json', view_175(), files_175()
    labels = [(part.kind, part.label, Path(str(part.response)).name, part.placed) for part in panel.vehicle_parts()]
    for number, paths in enumerate([*([path] for path in needs), needs]):
        what = paths[0].name if len(paths) == 1 else 'all files'
        faults = len(p.problems)
        for path in paths:
            path.rename(path.with_name(path.name + '.away'))
        panel._recipe_dirty = False; panel.clear_all(); settle()
        panel.load_recipe_path(str(kept)); settle(); wait_160(); activate()
        line_, bad = line_170(), bad_170()
        now_ = [(part.kind, part.label, Path(str(part.response)).name, part.placed) for part in panel.vehicle_parts()]
        dirty = panel._recipe_dirty
        for path in paths:
            path.with_name(path.name + '.away').rename(path)
        activate(); settle(); wait_160()
        back_ = [(part.kind, part.label, Path(str(part.response)).name, part.placed) for part in panel.vehicle_parts()]
        off, last = fine_175(first, place, seen)
        new = [each['error'] for each in p.problems[faults:]]
        say(not off and not bad and not new and not dirty and back_ == labels,
            f'opened while {what} {"is" if len(paths) == 1 else "are"} gone: {line_}, {len(now_)} of {len(labels)} parts; back: {last}' + (f'; not as before: {off}' if off else '')
            + (f'; parts {back_}, not {labels}' if back_ != labels else '') + (f'; bad {bad}' if bad else '') + (f'; errors {new[:2]}' if new else '') + ('; counts as changed' if dirty else ''))


def around_175():
    from GRIM_Backend.tests.test_assembly_features import RingGaps
    from GRIM_Backend.tests import test_assembly_grim as tests_170
    make = RingGaps('round')
    place = make.dir = D / 'ring'
    place.mkdir(exist_ok=True)
    make.round('tube.grim', RingGaps.TUBE)
    make.round('notched.grim', [*RingGaps.TUBE[:2], *RingGaps.GAP, *RingGaps.TUBE[2:]], .02)
    shutil_175.copy(place / 'tube.grim', place / 'body.grim')
    panel._recipe_dirty = False; panel.clear_all(); settle()
    panel.base_picker.set_path(str(place / 'body.grim')); panel._base_path_changed(); settle()
    quiet_154(drop, ['ring/tube.grim', 'ring/notched.grim']); settle()
    panel.save_recipe_path(str(place / 'my rocket.assembly.json')); settle(); wait_160()
    first, told_ = result_170(place)
    panel.save_recipe_path(str(place / 'my rocket.assembly.json')); settle(); activate()
    say(first is not None, f'a gap all the way around: {told_}')
    for name in ('tube.grim', 'notched.grim', 'body.grim'):
        for how in ('renamed', 'deleted and copied back'):
            missing_175(place / name, first, place, view_175(), gone_175(place / name, how), f'{name} {how}')


def changed_175():
    place, first = saved_175('changed')
    click_row(('body', '')); panel.shadow.click(); settle(); wait_160()
    entries_ = every_entry()
    with gone_175(place / 'latch.grim', 'renamed'):
        activate(); while_ = every_entry(), panel._recipe_dirty
    activate(); settle(); wait_160()
    after = every_entry(), panel._recipe_dirty
    differ = {key: (value, after[0].get(key)) for key, value in entries_.items() if after[0].get(key) != value}
    say(while_[1] and after[1] and not differ, f'an unsaved change stays: it counts as changed {while_[1]}, {after[1]}; entries that differ {differ}')
    panel.shadow.click(); settle(); wait_160()
    # another response chosen while the old one is gone
    shutil_175.copy(place / 'latch.grim', place / 'other.grim')
    with gone_175(place / 'latch.grim', 'renamed'):
        activate()
        name = next(part.name for part in panel.vehicle_parts() if part.kind == 'point')
        click_row(('point', name)); settle()
        panel.vehicle_feature_controls['point']['response'].set_path(str(place / 'other.grim'))
        sender = panel.vehicle_feature_controls['point']['response']
        sender.edit.editingFinished.emit() if hasattr(sender, 'edit') else None
        settle(); wait_160()
        now_ = panel.model.values.point_datasets.get(name)
        print(f'      another file chosen meanwhile: {now_}, {line_170()}')
    activate(); settle(); wait_160()
    say(Path(str(panel.model.values.point_datasets.get(name))).name == Path(str(now_)).name and ready_175(), f'and it stays when the old one is back: {panel.model.values.point_datasets.get(name)}, {line_170()}')


def often_175():
    place, first = saved_175('often')
    real, asked = os.stat, []

    def watched_stat(path, *more, **given):
        if isinstance(path, (str, os.PathLike)) and str(D) in str(path):
            asked.append(Path(str(path)).name)
            time.sleep(delay[0])
        return real(path, *more, **given)
    delay = [0.]
    os.stat = watched_stat
    try:
        for late in (0., .05):
            delay[0] = late
            asked.clear(); began = time.perf_counter()
            QApplication.sendEvent(window, QEvent(QEvent.WindowActivate)); p.pump()
            took = time.perf_counter() - began
            print(f'      a return to the window with every file there, {1000 * late:.0f} ms for each question to the drive: {len(asked)} questions, {took:.2f} s, {({name: asked.count(name) for name in sorted(set(asked))})}')
        with gone_175(place / 'latch.grim', 'renamed'):
            activate()
            asked.clear(); began = time.perf_counter()
            QApplication.sendEvent(window, QEvent(QEvent.WindowActivate)); p.pump()
            print(f'      while one is gone: {len(asked)} questions, {time.perf_counter() - began:.2f} s')
    finally:
        os.stat = real


def random_175(number):
    rng = np.random.default_rng(int(os.environ.get('SEED', 1)))
    place, first = saved_175('chance')
    seen, away, history_, faults = view_175(), {}, [], 0
    needs = files_175()
    boxes.clear(); errors = len(p.problems)
    for step in range(number):
        act = str(rng.choice(['gone', 'gone', 'back', 'back', 'window', 'window', 'check', 'build', 'row', 'open', 'save', 'again'], p=[.12, .1, .12, .12, .14, .12, .06, .06, .06, .04, .03, .03]))
        path = needs[int(rng.integers(len(needs)))]
        history_.append(act)
        if act == 'gone' and path not in away and len(away) < 4:
            away[path] = path.with_name(path.name + '.away'); path.rename(away[path])
        elif act == 'back' and away:
            path = sorted(away)[int(rng.integers(len(away)))]
            away.pop(path).rename(path)
        elif act == 'window':
            activate()
        elif act == 'check':
            panel.advanced_section.header.setChecked(True); p.pump(); push_170(panel.preview_button)
        elif act == 'build':
            got, told_ = result_170(place)
            if got is not None and not same_170(got, first):
                faults += 1; say(False, f'step {step}, after {history_[-5:]}: another field, gone {[each.name for each in away]}: {told_}')
        elif act == 'row':
            click_row(panel.vehicle_parts()[int(rng.integers(len(panel.vehicle_parts())))].key)
        elif act == 'open':
            panel._recipe_dirty = False; panel.load_recipe_path(str(place / 'my rocket.assembly.json')); settle(); wait_160()
        elif act == 'again' and path not in away and path.suffix != '.csv':
            newer(path)
        elif act == 'save' and not away:
            panel.save_recipe_path(str(place / 'my rocket.assembly.json')); settle(); wait_160()
        bad = bad_170()
        if bad or boxes or p.problems[errors:]:
            faults += 1
            say(False, f'step {step}, after {history_[-5:]}: {bad} {boxes} {[each["error"] for each in p.problems[errors:]][:2]}, gone {[each.name for each in away]}')
            boxes.clear(); errors = len(p.problems)
    for path, name in away.items():
        name.rename(path)
    activate(); settle(); wait_160()
    for _ in range(3):              # a placement CSV of the vehicle that was away is read again with one click
        if ready_175() or panel.next_step_action.isHidden():
            break
        print(f'      at the end: {line_170()}, {panel.next_step_action.text()!r} pressed')
        panel.next_step_action.click(); settle(); wait_160()
    got, told_ = result_170(place)
    say(same_170(got, first) and view_175() == seen and not faults, f'{number} random steps {({each: history_.count(each) for each in sorted(set(history_))})}; every file is back: {told_}, the view {view_175() == seen}')


ALL_175 = dict(each=each_175, private=private_175, opened=opened_175, around=around_175, changed=changed_175, often=often_175, random=random_175)
window._confirm_python_script_close = lambda *_: True
for part_175 in mine_175:
    name_175, _, number_175 = part_175.partition('=')
    if name_175 not in ALL_175:
        continue
    print(f'--- {part_175}')
    begun_175 = time.perf_counter()
    with p.step(part_175):
        ALL_175[name_175](*([int(number_175)] if number_175 else []))
    print(f'--- {part_175}: {time.perf_counter() - begun_175:.0f} s')
panel._recipe_dirty = False
if summary_175:
    print('told only, as before:', sorted(summary_175))
if p.problems:
    print('PROBLEMS', [(each['where'], each['error'][:200], each['trace'][-500:]) for each in p.problems][:4])
print(f'=== {" ".join(mine_175)}: {wrong} WRONG')
leave(bool(wrong))
