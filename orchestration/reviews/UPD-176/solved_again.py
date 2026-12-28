"""UPD-176: the response of a part, or of the body, is solved again and saved under its name while GRIM is open.

    PYTHONPATH=orchestration/checks python solved_again.py CHECKOUT OUT FILES [PART ...]        SEED=… AT_MOST=…

FILES is a folder that UPD-123/rocket_files.py has written.

each       each file saved again: GRIM left and used again, not left, and after a check. The next build has to hold the new response
           at the first click, as a build from a script does; and the first one once the file is as it was
moments    each file saved again while a check or a build runs: what is saved holds the old or the new response, never some of both
around     the two solutions of a gap around a round body
random=N   N random steps: files saved again, the window left and used again, checks, builds, parts checked and unchecked, output names
"""
import os
import sys
from pathlib import Path

mine_179 = sys.argv[4:] or ['each', 'moments', 'around', 'random=60']
sys.argv[4:] = ['none']
__file__ = str(Path(__file__).resolve().parent / 'output_names.py')
text_179 = Path(__file__).read_text(encoding='utf-8')
exec(compile(text_179.split('\nNEW_176 = ')[0], __file__, 'exec'), globals())
from GRIM_Backend.assembly.values import reading as notices_179                       # the third commit; without it this ends here   # noqa: E402

FILES_179 = {'rocket.grim': 'body', 'inlet.grim': 'piece', 'latch.grim': 'point', 'joint.grim': 'line'}


def solved_again_179(path, factor, whole):
    """The response with its field times a factor, saved as a solver would."""
    time.sleep(.02)                                 # SLOW=.3: the file is written in two parts, with this many seconds between them
    if factor == 1:
        path.write_bytes(whole); return
    with np.load(io_179.BytesIO(whole), allow_pickle=False) as held:
        content = {key: held[key] for key in held.files}
    for key in content:
        if key in ('rcs_complex', 'rcs_real', 'rcs_imag') or key.startswith('body_model_amp_'):       # the last ones: a round body of GHOST
            content[key] = (content[key] * factor).astype(content[key].dtype)
        elif key == 'rcs_power':
            content[key] = (content[key] * factor ** 2).astype(content[key].dtype)
    slow = float(os.environ.get('SLOW', '0'))
    if slow:                                        # as on a network drive: half of it, and the rest some time later
        kept = io_179.BytesIO(); np.savez(kept, **content); kept = kept.getvalue()
        with path.open('wb') as out:
            out.write(kept[:len(kept) // 2]); out.flush()
            time.sleep(slow); out.write(kept[len(kept) // 2:])
        return
    with path.open('wb') as out:
        np.savez(out, **content)


import io as io_179                                                                    # noqa: E402


def back_179():
    activate(); settle(); wait_160()


def build_179(place, wanted, what, *, fresh=True):
    """A build, by the first click. A second one is only right if the first says why it saved nothing."""
    got, told_ = result_170(place) if fresh else again_179()
    good = same_170(got, wanted)
    say(good and not any(bad_170()), f'{what}: {told_}' + ('' if good else '; NOT THE NEW RESPONSE' if got is not None else '; nothing was saved') + (f'; raw words {bad_170()}' if any(bad_170()) else ''))
    return got


def again_179():
    """The button with the output name as it is."""
    out = target_176()[0]
    before = stamp_176(out)
    push_170(panel.build_button)
    return (field_again(out) if stamp_176(out) != before else None), line_170()


def each_179():
    place, first = saved_179('solved again')
    for name, kind in FILES_179.items():
        path = place / name; whole = path.read_bytes()
        for how in ('left and used again', 'not left', 'after a check', 'after a check, left and used again'):
            boxes.clear()
            modified = panel._recipe_dirty
            if 'check' in how:
                check_160()
            solved_again_179(path, 1.5, whole)
            if 'left and' in how:
                back_179()
                line_ = line_170()
                say('Done. Saved' not in line_[0] and panel.build_button.isEnabled(), f'{name}, {how}: {line_}')
                say(panel._recipe_dirty == modified, f'   the vehicle counts as changed: before {modified}, now {panel._recipe_dirty}')
            new = reference_176(place, set())
            say(not same_170(new, first), '   the new response makes a difference')
            build_179(place, new, f'{name}, {how}, built with a new name')
            solved_again_179(path, .5, whole)
            if 'left and' in how:
                back_179()
            newer_ = reference_176(place, set())
            build_179(place, newer_, f'{name}, {how}, built with the same name', fresh=False)
            solved_again_179(path, 1, whole)
            if 'left and' in how:
                back_179()
            build_179(place, first, f'{name} as it was, {how}')
            say(not boxes, f'   no other message: {boxes!r}')
            panel._recipe_dirty = False


def saved_179(folder):
    """The rocket, saved and built once."""
    place = rocket_170(folder)
    panel.save_recipe_path(str(place / 'my rocket.assembly.json')); settle(); wait_160()
    first, told_ = result_170(place)
    say(first is not None, f'a saved vehicle: {told_}')
    return place, first


def escaped_179(when):
    """Errors that left the page's own code: GRIM writes them to its console."""
    for each in p.problems:
        lines_ = [line.strip()[:120] for line in str(each.get('trace', '')).splitlines() if 'File "' in line and 'GRIM_Backend' in line]
        print(f"      an error in the console, {when}: {str(each.get('error'))[:160]} {' <- '.join(lines_[-4:])}", flush=True)
    del p.problems[:]


def moments_179():
    place, first = saved_179('moments')
    import threading
    for name in FILES_179:
        path = place / name; whole = path.read_bytes()
        for kind in ('preview', 'build'):
            for wait_ in (0., .02, .06, .15, .3):
                wait_ += float(os.environ.get('LATER', '0'))
                boxes.clear(); del p.problems[:]
                old = first
                out = place / f'at the moment {len(made)}.grim'; made.append(out.name)
                panel.output_picker.set_path(str(out)); panel._output_path_changed(); settle()
                if kind == 'build':
                    check_160()
                writer = threading.Timer(wait_, solved_again_179, (path, 1.5, whole))
                writer.start()
                push_170(panel.build_button)
                writer.join(); wait_160()
                line_ = line_170()
                got = field_again(out) if out.is_file() else None
                new = reference_176(place, set())
                held = 'nothing' if got is None else 'the old response' if same_170(got, old) else 'the new one' if same_170(got, new) else 'NEITHER'
                words = bad_170()                   # that the file is damaged is right in the moment in which it is written
                raw = [each for each in words if f'{name} is damaged' not in each]
                say(held != 'NEITHER' and not raw, f'{name} saved again {wait_:.3f} s after a click on Build ({"with" if kind == "build" else "without"} a check before): saved {held}; {line_}' + (f'; words {words}' if words else ''))
                escaped_179('while it was written')
                back_179(); escaped_179('at the return')
                build_179(place, new, '   the next build')
                solved_again_179(path, 1, whole); back_179(); escaped_179('afterward')
                panel._recipe_dirty = False
        build_179(place, first, f'{name} as it was')


def around_179():
    from GRIM_Backend.tests.test_assembly_features import RingGaps
    place = D / 'round body'; place.mkdir()
    make = RingGaps('round'); make.dir = place
    tube, notched = RingGaps.TUBE, [*RingGaps.TUBE[:2], *RingGaps.GAP, *RingGaps.TUBE[2:]]
    for name, outline, gap in (('tube.grim', tube, 0.), ('without.grim', tube, 0.), ('notched.grim', notched, .02)):
        make.round(name, outline, gap)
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
    say(first is not None, f'a round body with a gap around it: {told_}')
    for name in ('notched.grim', 'without.grim', 'tube.grim'):
        path = place / name; whole = path.read_bytes()
        gap = {'notched.grim': .05}.get(name)
        time.sleep(.02)
        if gap:                                     # solved again with a wider gap
            make.round(name, notched, gap)
        else:
            solved_again_179(path, 1.5, whole)
        back_179(); line_ = line_170()
        say('Done. Saved' not in line_[0], f'{name}, left and used again: {line_}, problems {[part.problem for part in panel.vehicle_parts() if part.problem]}')
        if panel.build_button.isEnabled():
            new = reference_176(place, set())
            say(not same_170(new, first), '   the new response makes a difference')
            build_179(place, new, f'{name}, built')
        path.write_bytes(whole); back_179()
        build_179(place, first, f'{name} as it was')
        panel._recipe_dirty = False


def random_179(number):
    seed = int(os.environ.get('SEED', '1'))
    draw = random.Random(seed)
    print(f'== {number} random steps, seed {seed}')
    place, first = saved_179(f'random {seed}')
    whole = {name: (place / name).read_bytes() for name in FILES_179}
    factors, off, references, told, faults = dict.fromkeys(FILES_179, 1), set(), {}, [], []
    counts = dict(builds=0, saved=0, refused=0)
    keys = [part.key for part in panel.vehicle_parts() if part.kind != 'body']
    names = [str(place / f'out {n}.grim') for n in range(3)]

    def reference():
        key = (*factors.values(), tuple(sorted(map(str, off))))
        if key not in references:
            references[key] = reference_176(place, off)
        return references[key]

    for step in range(number):
        action = draw.choices(['solve', 'leave', 'check', 'build', 'part', 'name', 'row'], [4, 2, 1.5, 6, 1, 1.5, 1])[0]
        faults_ = []
        if action == 'solve':
            name = draw.choice(list(FILES_179)); factors[name] = draw.choice([1, 1.5, .5, 2.])
            solved_again_179(place / name, factors[name], whole[name]); told.append(f'{name} x {factors[name]}')
        elif action == 'leave':
            back_179(); told.append('left and used again')
            if any(bad_170()):
                faults_.append(f'raw words {bad_170()}')
        elif action == 'check':
            check_160(); told.append('check')
        elif action == 'part':
            key = draw.choice(keys); off ^= {key}
            unchecked(key, key not in off); wait_160(); told.append(f'{key} {"off" if key in off else "on"}')
        elif action == 'name':
            panel.output_picker.set_path(draw.choice(names)); panel._output_path_changed(); settle(); told.append(f'to {Path(panel.output_picker.path()).name}')
        elif action == 'row':
            click_row(draw.choice([part.key for part in panel.vehicle_parts()])); settle(); told.append('another row')
        else:
            told.append('build'); counts['builds'] += 1
            wanted = reference()
            got, line_ = again_179()
            if got is None:                                     # it may say that a file changed since the check, once
                counts['refused'] += 1; told.append(f'refused: {line_}')
                if any(bad_170()):
                    faults_.append(f'raw words {bad_170()}')
                got, line_ = again_179()
            counts['saved'] += got is not None
            if not same_170(got, wanted):
                faults_.append(f'{"nothing is saved" if got is None else "NOT THE PRESENT RESPONSES"}: {line_}')
        new = list(p.problems); p.problems.clear()
        faults_ += [f"error {each.get('where')} {str(each.get('error'))[:200]}" for each in new]
        for fault in faults_:
            faults.append(fault); print(f'      step {step}: {" | ".join(told[-7:])}: {fault}', flush=True)
    refusals = sorted({each for each in told if each.startswith('refused')})
    say(not faults, f'{number} steps: {counts}, {len(references)} different vehicles, {len(faults)} faults; refusals {refusals}')
    panel._recipe_dirty = False


kept_question_179, QMessageBox.question = QMessageBox.question, staticmethod(question_176)
for part_179 in mine_179:
    name_, _, number_ = part_179.partition('=')
    print('==', part_179, flush=True)
    random_179(int(number_)) if name_ == 'random' else globals()[name_ + '_179']()
for problem in p.problems:
    print('PROBLEM', problem.get('where'), str(problem.get('error'))[:300])
print(f'=== {wrong} WRONG', flush=True)
window._confirm_python_script_close = lambda *_: True
panel._recipe_dirty = False
leave(int(bool(wrong)))
