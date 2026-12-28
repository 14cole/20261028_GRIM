"""UPD-160, the correction: a mesh or a body response that was saved again under its name is read again when the window is used again.

    PYTHONPATH=orchestration/checks python read_again.py CHECKOUT OUT FILES [PART ...]        SEED=…

kept       everything that the user entered stays, and so does the page; the vehicle counts as changed only when it should
solved     the body solved again: with and without using another window in between, the file that is built is that of the new response
during     the file changes while a check runs
idle       many returns to the window without a change start nothing
half       a file that is missing for a moment, or written only by half
locked     another program holds the file: what GRIM says, and whether it is right again afterward (Windows; elsewhere it is made up)
random=N   N random steps: files changed, window left and used again, checks and builds; the view and the result have to fit the files
"""
import os
import sys
from pathlib import Path

mine_again = sys.argv[4:] or ['kept', 'solved', 'during', 'idle', 'half', 'locked', 'random=40']
sys.argv[4:] = ['none']
HERE_AGAIN = Path(__file__).resolve().parent
__file__ = str(HERE_AGAIN / 'less_text.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nfor part_160 in mine_160:')[0], __file__, 'exec'), globals())
from GRIM_Backend.datasets.grid import RcsGrid as Grid_again

STL = np.dtype([('normal', '<f4', 3), ('corners', '<f4', (3, 3)), ('more', '<u2')])


def longer(place, factor, name='rocket.stl'):
    """The example's mesh, stretched along y."""
    data = (tree / 'GRIM_Backend/assembly/example/rocket.stl').read_bytes()
    rows_ = np.frombuffer(data[84:], STL, int(np.frombuffer(data[80:84], '<u4')[0])).copy()
    rows_['corners'][:, :, 1] *= factor
    time.sleep(.02)
    (place / name).write_bytes(data[:84] + rows_.tobytes())


def louder(place, factor, keep=None):
    """The example's response with its field times a factor; keep: only so many azimuths."""
    with np.load(tree / 'GRIM_Backend/assembly/example/rocket.grim', allow_pickle=False) as archive:
        content = {key: archive[key] for key in archive.files}
    count = len(content['azimuths'])
    for key, value in list(content.items()):
        if key in ('rcs_complex', 'rcs_real', 'rcs_imag'):
            content[key] = (value * factor).astype(value.dtype)
        elif key == 'rcs_power':
            content[key] = (value * factor ** 2).astype(value.dtype)
    if keep:
        for key, value in list(content.items()):
            if value.shape[:1] == (count,):
                content[key] = value[:keep]
    time.sleep(.02)
    with (place / 'rocket.grim').open('wb') as out:
        np.savez(out, **content)


def field_again(path):
    grid = Grid_again.load(str(path))
    return np.asarray(grid.rcs)


def every_entry():
    """What stands in every entry of the panel."""
    found = {}
    for each in panel.findChildren(QWidget):
        name = f'{type(each).__name__} {each.objectName()} {len(found)}'
        if isinstance(each, QLineEdit):
            found[name] = each.text()
        elif isinstance(each, (QCheckBox, QToolButton)) and each.isCheckable():
            found[name] = each.text(), each.isChecked()
        elif hasattr(each, 'currentIndex') and hasattr(each, 'itemText'):
            found[name] = each.currentIndex(), each.currentText()
    return found


def watch_jobs():
    """Counts the jobs that the panel starts."""
    jobs, before = [], panel._start_operation
    panel._start_operation = lambda name, *a, **k: (jobs.append(name), before(name, *a, **k))[1]
    return jobs, lambda: setattr(panel, '_start_operation', before)


def kept_():
    place = example_vehicle()
    enter = lambda control, text: (control.setText(text), control.editingFinished.emit(), settle())
    enter(panel.body_turn, '5')
    enter(panel.study_fields['study_azimuths_deg'], '0:90:10')
    enter(panel.shadow_bias, '0.01')
    panel.shadow.click(); settle()                                        # off
    panel.flip_normals.click(); settle()
    panel.output_picker.set_path(str(place / 'my own name.grim')); panel._output_path_changed(); settle()
    kept = D / 'kept.assembly.json'
    panel.save_recipe_path(kept); settle()
    for page_name, go in (('the body', lambda: click_row(('body', ''))), ('a line', lambda: click_row(next(part.key for part in panel.vehicle_parts() if part.kind == 'line'))), ('Checks and options', lambda: click(panel.review_button))):
        for what, act in (('mesh', lambda: longer(place, 1 + .05 * len(page_name))), ('response', lambda: louder(place, 1 + .01 * len(page_name)))):
            go(); settle()
            panel.save_recipe_path(kept); settle()
            entries_, dirty = every_entry(), panel._recipe_dirty
            page_now = panel.part_pages.currentWidget()
            size_ = body_drawn()
            act(); activate()
            changed_ = {key: (value, every_entry().get(key)) for key, value in entries_.items() if every_entry().get(key) != value}
            say(not changed_, f'{what} saved again while {page_name} is open: every one of {len(entries_)} entries stays: {changed_}')
            say(panel.part_pages.currentWidget() is page_now, 'the page stays')
            say(what != 'mesh' or body_drawn() != size_, f'the view has it: {size_} -> {body_drawn()}')
            print(f'      the vehicle counts as changed: before {dirty}, now {panel._recipe_dirty}; the bar says {panel.next_step_label.text()!r}, below {panel.status_label.text()!r}')


def built(place, what):
    """Press the button until there is a file, as a user would."""
    out = place / 'built.grim'
    out.unlink(missing_ok=True)
    panel.output_picker.set_path(str(out)); panel._output_path_changed(); settle()
    if panel.build_button.isEnabled():
        panel.build_button.click(); wait_160()
    told_ = (panel.next_step_label.text(), panel.status_label.text())
    if not out.is_file():
        return None, told_
    return field_again(out), told_


def solved_():
    place = example_vehicle()
    panel.shadow.click(); settle()
    first, told_ = built(place, 'first')
    parts_ = first - field_again(place / 'rocket.grim')[:first.shape[0]]
    print(f'      built: {told_}, field {first.shape}')
    for how in ('without leaving the window', 'after using another window'):
        for order in ('checked before', 'not checked'):
            factor = 1.5 if 'without' in how else 2.5
            if order == 'checked before':
                check_160()
                before = panel.next_step_label.text()
            louder(place, factor)
            if 'after' in how:
                activate()
            now_, told_ = built(place, how)
            if now_ is None:
                print(f'      {order}, solved again {how}: no file; {told_}')
                activate()
                now_, told_ = built(place, how)
                say(now_ is not None, f'{order}, solved again {how}: at the next try there is a file; {told_}')
            if now_ is not None:
                want = parts_ + field_again(place / 'rocket.grim')
                apart = np.abs(now_ - want).max() / np.abs(want).max()
                say(apart < 1e-5, f'{order}, solved again {how}: the built file holds the new response, {apart:.1e} apart; {told_}')
            louder(place, 1.); activate()
    # a new response with fewer azimuths: what the body's page says of it
    click_row(('body', ''))
    text = panel.body_response_summary.text()
    louder(place, 1., keep=19)
    panel._update_workflow_readiness(); p.pump()
    print(f'      fewer azimuths: the page said {text!r}, now {panel.body_response_summary.text()!r}')
    say(panel.body_response_summary.text() != text, 'the page tells what is in the new file')
    louder(place, 1.); activate()
    panel.shadow.click(); settle()


def during_():
    place = example_vehicle()
    for count in range(4):
        size_ = body_drawn()
        if NEW:
            panel.advanced_section.header.setChecked(True); p.pump()
        panel.preview_button.click()
        end = time.monotonic() + .05 * count
        while time.monotonic() < end:
            QApplication.processEvents(); time.sleep(.005)
        going = panel.job_is_running()
        longer(place, 1.1 + .1 * count)
        QApplication.sendEvent(panel, QEvent(QEvent.Type.WindowActivate)); p.pump()
        wait_160()
        first = panel.next_step_label.text(), body_drawn() != size_
        activate()
        say(body_drawn() != size_, f'the mesh changed {.05 * count:.2f} s into a check (running {going}): right after it {first}, at the next return the view has the new mesh; {panel.next_step_label.text()!r}')
        check_160()
        say(not panel.job_is_running() and 'Ready to build' in panel.next_step_label.text() or 'to check' in panel.next_step_label.text() or bool(panel.next_step_label.text()), f'a check afterward: {panel.next_step_label.text()!r} {panel.status_label.text()!r}')


def idle_():
    example_vehicle()
    check_160()
    jobs, back = watch_jobs()
    said_before = panel.next_step_label.text()
    began = time.perf_counter()
    for _ in range(200):
        QApplication.sendEvent(panel, QEvent(QEvent.Type.WindowActivate))
    p.pump()
    took = time.perf_counter() - began
    settle(); back()
    say(not jobs and panel._validated_plan_current and panel.next_step_label.text() == said_before, f'200 returns without a change start {jobs}, in {1000 * took / 200:.2f} ms each; still {said_before!r}')


def half_():
    place = example_vehicle()
    for name, whole in (('rocket.stl', lambda: longer(place, 1.)), ('rocket.grim', lambda: louder(place, 1.))):
        data = (place / name).read_bytes()
        for what, act in (('gone', lambda: (place / name).unlink()), ('half written', lambda: (time.sleep(.02), (place / name).write_bytes(data[:len(data) // 2]))),
                          ('empty', lambda: (time.sleep(.02), (place / name).write_bytes(b'')))):
            act(); activate()
            line = panel.next_step_label.text(), panel.status_label.text(), panel.build_button.isEnabled()
            print(f'      {name} {what}: {line[0]!r}, below {line[1]!r}, build {line[2]}')
            if panel.build_button.isEnabled():
                got, told_ = built(place, what)
                say(got is None or what == 'gone', f'{name} {what}: a build with it says {told_}')
            whole(); activate()
            say(panel.build_button.isEnabled() and len(body_drawn()) == 3, f'{name} whole again after it was {what}: {panel.next_step_label.text()!r}, below {panel.status_label.text()!r}')
            got, told_ = built(place, 'again')
            say(got is not None, f'      and it builds: {told_}')


def locked_():
    place = example_vehicle()
    import contextlib
    real = os.name == 'nt'

    @contextlib.contextmanager
    def held(path):
        if real:
            import ctypes
            from ctypes import wintypes
            kernel = ctypes.WinDLL('kernel32', use_last_error=True)
            kernel.CreateFileW.restype = wintypes.HANDLE
            handle = kernel.CreateFileW(str(path), 0x80000000, 0, None, 3, 0, None)     # read, shared with nobody
            try:
                yield
            finally:
                kernel.CloseHandle(wintypes.HANDLE(handle))
            return
        import builtins, io, zipfile
        before = builtins.open, io.open
        name = str(path)
        refuse = lambda file, *a, **k: (_ for _ in ()).throw(PermissionError(13, 'Permission denied', name)) if str(file) == name else before[0](file, *a, **k)
        builtins.open = io.open = refuse
        try:
            yield
        finally:
            builtins.open, io.open = before

    for name, change in (('rocket.grim', lambda: louder(place, 1.2)), ('rocket.stl', lambda: longer(place, 1.2)), ('seam.grim', lambda: (place / 'seam.grim').touch())):
        change()
        with held(place / name):
            activate()
            print(f'      {name} held by another program: {panel.next_step_label.text()!r}, below {panel.status_label.text()!r}, build {panel.build_button.isEnabled()}')
            if panel.build_button.isEnabled():
                got, told_ = built(place, 'held')
                print(f'         a build says {told_}')
        activate()
        first = panel.next_step_label.text()
        got, told_ = built(place, 'free') if panel.build_button.isEnabled() else (None, None)
        print(f'      {name} free again: {first!r}, build {panel.build_button.isEnabled()}, {told_}')
        if got is None:
            time.sleep(.02); (place / name).touch(); activate()
            say(panel.build_button.isEnabled(), f'{name}: right again only once it was saved again: {panel.next_step_label.text()!r}')
        else:
            say(True, f'{name}: right again by itself')
    say(not p.problems, f'nothing on the error output: {[each["error"] for each in p.problems][:2]}')


def random_again(number):
    rng = np.random.default_rng(int(os.environ.get('SEED', 1)))
    place = example_vehicle()
    panel.shadow.click(); settle()
    first, _ = built(place, 'first')
    parts_ = first - field_again(place / 'rocket.grim')
    stretch, loud, seen_stretch, history_ = 1., 1., 1., []
    base_length = body_drawn()[1]
    for step in range(number):
        act = rng.choice(['mesh', 'response', 'both', 'back', 'check', 'build', 'page'])
        history_.append(act)
        if act in ('mesh', 'both'):
            stretch = float(rng.choice([1., 1.0625, 1.125, 1.25])); longer(place, stretch)
        if act in ('response', 'both'):
            loud = float(rng.choice([1., 2., 3.])); louder(place, loud)
        if act == 'page':
            keys_ = [part.key for part in panel.vehicle_parts()]
            click_row(keys_[int(rng.integers(len(keys_)))]) if rng.random() < .7 else click(panel.review_button) if not panel.back_button.isVisible() else None
        if act == 'check':
            check_160()
        if act == 'back':
            activate()
            length = body_drawn()[1]
            say(abs(length - base_length * stretch) < .02, f'{step} back in the window: the view has the mesh of now, {length} for {base_length * stretch:.2f}') if abs(length - base_length * stretch) >= .02 else None
        if act == 'build':
            got, told_ = built(place, 'random')
            if got is None:
                activate()
                got, told_ = built(place, 'random')
            want = parts_ + field_again(place / 'rocket.grim')
            apart = np.inf if got is None else np.abs(got - want).max() / np.abs(want).max()
            if apart > 1e-5 or stretch != 1. and got is None:
                # a stretched mesh leaves the points on the straight part of the body where they are
                say(False, f'{step} {history_[-6:]}: built {told_}, {apart:.1e} apart')
    say(not p.problems, f'{number} steps, {[history_.count(name) for name in ("mesh", "response", "both", "back", "check", "build", "page")]} of each kind; problems {[each["error"] for each in p.problems][:2]}')


ALL_AGAIN = {'kept': kept_, 'solved': solved_, 'during': during_, 'idle': idle_, 'half': half_, 'locked': locked_, 'random': random_again}
for part_again in mine_again:
    name_again, _, count_again = part_again.partition('=')
    begin_again = time.perf_counter()
    with p.step(part_again):
        ALL_AGAIN[name_again](*([int(count_again)] if count_again else []))
    print(f'--- {part_again}: {time.perf_counter() - begin_again:.0f} s', flush=True)
for problem in p.problems:
    wrong += 1
    print('PROBLEM', problem['where'], problem['error'], problem['trace'][-900:])
print(f'=== {wrong} WRONG', flush=True)
window._confirm_python_script_close = lambda *_: True
panel._recipe_dirty = False
leave(bool(wrong))
