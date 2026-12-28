"""UPD-144: a part of the Assembly tab mirrored across x, y or z, on the rocket, in the real window.

    PYTHONPATH=orchestration/checks python mirror_axis.py CHECKOUT OUT FILES PICTURES [PART ...]        START="Windows Classic" starts GRIM in that theme

FILES is a folder that UPD-123/rocket_files.py has written.

looks     the row with its buttons on the page and in both windows, in every theme: nothing is cut, and pictures of it
random=N  N random actions (SEED), against a model of my own: which axis each part has, what is drawn, what the page and a new window say,
          vehicles saved and opened, parts left out, removed and added
turned    the same rocket drawn along y and along x: mirrored across x there and across y here, both give the same field
headless  a vehicle that is mirrored across y and z, built by the window and from the command line
older     vehicles saved by a version with one check mark; not from UPD-159 on, which opens the present version only
"""
import os
import sys
from pathlib import Path

HERE_144 = Path(__file__).resolve().parent
mine_144 = sys.argv[5:] or ['looks', 'random=60', 'turned', 'headless']
sys.argv[5:] = ['none']
__file__ = str(HERE_144.parent / 'UPD-142' / 'eyes.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\n\nfor part in mine_:')[0], __file__, 'exec'), globals())
import json
import subprocess
from PySide6.QtWidgets import QRadioButton, QScrollArea
from GRIM_Backend.assembly.mirror_choice import MirrorChoice

AXES = ('x', 'y', 'z')


def page(kind):
    return panel.vehicle_feature_controls[kind]['mirror']


def says(choice):
    """What a row of buttons shows: (axis or False, the axis whose button is on, whether the axes can be clicked)."""
    on = [axis for axis, button in choice.axes.items() if button.isChecked()]
    return choice.axis(), on[0] if len(on) == 1 else on, {button.isEnabled() for button in choice.axes.values()}


def whole(choice, name):
    """Nothing of the row is cut off."""
    faults = []
    for button in (choice.box, *choice.axes.values()):
        seen = button.visibleRegion().boundingRect()
        need = button.sizeHint()
        if seen.width() < min(button.width(), need.width()) or seen.height() < min(button.height(), need.height()) or button.width() < need.width():
            faults.append(f'{button.text()}: {seen.width()} x {seen.height()} seen of {button.width()} x {button.height()}, it needs {need.width()} x {need.height()}')
    say(not faults, f'{name}: {"the row is whole" if not faults else faults}')


def row_picture(choice, name):
    around, page_ = choice.window(), choice.parentWidget()
    place, left = choice.mapTo(around, choice.rect().topLeft()), page_.mapTo(around, page_.rect().topLeft())
    grab = around.grab()
    ratio = grab.devicePixelRatio()
    from PySide6.QtCore import QRect
    grab.copy(QRect(*(int(each * ratio) for each in (left.x(), max(0, place.y() - 40), page_.width(), choice.height() + 80)))).save(str(pictures / f'{name}.png'))


def into_view(choice):
    """Scroll as a user would: the page of the part, and the panel around it."""
    around = choice.parentWidget()
    while around is not None:
        if isinstance(around, QScrollArea):
            around.ensureWidgetVisible(choice)
            settle()
        around = around.parentWidget()


def looks_():
    vehicle()
    for theme in os.environ.get('ONLY_THEMES', ','.join(THEMES)).split(','):
        window._apply_application_palette(theme, persist=False)
        short = theme.replace(' ', '_')
        for kind, name in (('point', 'latch'), ('line', 'joint')):
            panel.show_part(*named(name))
            settle()
            choice = page(kind)
            into_view(choice)
            whole(choice, f'{theme}, {name}, off')
            row_picture(choice, f'{short} {name} off')
            choice.box.click()
            settle()
            choice.axes['y'].click()
            settle()
            whole(choice, f'{theme}, {name}, on')
            row_picture(choice, f'{short} {name} y')
            choice.axes['z'].setFocus(Qt.FocusReason.TabFocusReason)
            p.pump()
            row_picture(choice, f'{short} {name} focus on z')
            choice.box.click()
            settle()
    for theme in THEMES:
        window._apply_application_palette(theme, persist=False)
        for kind, dialog_name in (('piece', 'SolidDialog'), ('line', 'LineDialog')):
            def answer(dialog):
                dialog.show()
                if kind == 'piece':                                 # A 3-D part has no copies to mirror before it has a CSV.
                    say(not dialog.mirror.isVisible(), f'{theme}: no mirror for a part that stays where it was solved')
                    dialog.csv.set_path(str(p.work / 'latches.csv'))
                    dialog.csv.editing_finished.emit()
                p.pump()
                whole(dialog.mirror, f'{theme}, window of a new {kind}, off')
                dialog.mirror.box.click()
                p.pump()
                whole(dialog.mirror, f'{theme}, window of a new {kind}, on')
                dialog.grab().save(str(pictures / f'{theme.replace(" ", "_")} window {kind}.png'))
                return 0

            p.on_dialog[dialog_name] = answer
            panel.add_part_actions[kind].trigger()
            settle()
    window._apply_application_palette('Dark', persist=False)
    panel.show_part(*named('latch'))
    page('point').box.click()
    settle()
    window.grab().save(str(pictures / 'whole window.png'))
    # The narrowest window.
    for size in ((window.minimumSizeHint().width(), window.minimumSizeHint().height()), (1000, 600), (1920, 1040)):
        window.resize(*size)
        settle()
        into_view(page('point'))
        whole(page('point'), f'window {window.width()} x {window.height()}')
        window.grab().save(str(pictures / f'window {size[0]}.png'))
    window.resize(1500, 900)
    settle()


def place_of(rows, axis):
    """What should be drawn: the places, and the mirror image of each that has no partner in the list."""
    rows = np.asarray(rows, float)
    if not axis:
        return rows
    images = rows * np.where(np.array(AXES) == axis, -1., 1.)
    lonely = [image for image in images if np.abs(rows - image).max(axis=1).min() > 1e-6]
    return np.concatenate([rows, lonely]) if lonely else rows


def drawn_places(name):
    return space.scene_model.group(f'feature-assembly/points/{name}').geometry


def as_set(places):
    return sorted(map(tuple, np.round(np.asarray(places, float), 6).tolist()))


def random_axis(number):
    seed = int(os.environ.get('SEED', 1))
    rng = np.random.default_rng(seed)
    # Places of all kinds: on a plane, with a partner across an axis, and alone.
    layouts = {'fours': [(2., 3., 3.), (-2., 3., 3.), (2., 3., -3.), (-2., 3., -3.)], 'plane': [(0., 5., 3.9), (1., 5., 3.8)], 'alone': [(1., -6., 3.7)],
               'ends': [(1., 8., 3.7), (1., -8., 3.7)]}
    for name, rows in layouts.items():
        (p.work / f'{name}.csv').write_text('x,y,z\n' + ''.join(f'{x},{y},{z}\n' for x, y, z in rows))
    vehicle()
    for key in [each for each in keys() if each[0] in ('point', 'line', 'piece')]:
        panel.show_part(*key)
        panel.remove_part_button.click()
        settle()
    first = []
    p.on_dialog['SolidDialog'] = lambda dialog: (first.append(says(dialog.mirror)), 0)[1]
    panel.add_part_actions['piece'].trigger()
    settle()
    state, last, wrong, done = {}, first[0][1], 0, []       # x at first; after the parts before, the axis that was used last
    out = set()

    def proposed():
        used = [state[name] for kind in ('point', 'line') for name in order if name in state and name not in out and kinds_of[name] == kind and state[name]]
        return used[-1] if used else last

    order, kinds_of = [], {}

    def in_front(button):
        """Whether the button has the focus. Without it Qt leaves the arrow keys alone."""
        for attempt in range(50):
            if QApplication.focusWidget() is button:
                return True
            if attempt == 1:
                print(f'  the window is not in front: {QApplication.activeWindow()}', flush=True)
            window.activateWindow()
            button.setFocus()
            p.pump()
            time.sleep(.02)
        return False

    def check_page(name):
        kind = kinds_of[name]
        want = state[name], state[name] or proposed(), {bool(state[name])}
        found = says(page(kind))
        return [] if found == want else [f'the page of {name} shows {found}, expected {want}']

    for step in range(number):
        kind = str(rng.choice(['add', 'add', 'box', 'box', 'axis', 'axis', 'axis', 'use', 'remove', 'open', 'choose', 'theme', 'key', 'window']))
        faults = []
        if kind == 'add':
            free = [name for name in (*layouts, 'weld') if name not in state]
            if not free:
                continue
            name = str(rng.choice(free))
            axis = [False, *AXES][int(rng.integers(4))]
            seen = []

            def answer(dialog):
                dialog.pickers['response'].set_path(str(p.work / ('joint.grim' if name == 'weld' else 'latch.grim')))
                dialog.pickers['response'].editing_finished.emit()
                dialog.csv.set_path(str(p.work / ('joint.csv' if name == 'weld' else f'{name}.csv')))
                dialog.csv.editing_finished.emit()
                dialog.name_edit.setText(name)
                seen.append(says(dialog.mirror))
                if axis:
                    dialog.mirror.box.click()
                    dialog.mirror.axes[axis].click()
                dialog.accept()
                return dialog.result()

            wanted = False, proposed(), {False}
            p.on_dialog['LineDialog' if name == 'weld' else 'SolidDialog'] = answer
            panel.add_part_actions['line' if name == 'weld' else 'piece'].trigger()
            settle()
            if seen != [wanted]:
                faults.append(f'the window of {name} starts with {seen}, expected {wanted}')
            state[name] = axis
            kinds_of[name] = 'line' if name == 'weld' else 'point'
            order.append(name)
            last = axis or last
        elif not state:
            continue
        else:
            name = str(rng.choice(sorted(state)))
            key = kinds_of[name], name
            if kind == 'open':
                path = p.work / f'mirror{seed}.assembly.json'
                panel.save_recipe_path(path)
                saved = json.loads(path.read_text())['values']
                settings = {**saved['point_response_settings'], **saved['line_response_settings']}
                found = {each: settings.get(each, {}).get('mirror', False) for each in state}
                if found != state:
                    faults.append(f'saved are {found}')
                if rng.random() < .5:
                    panel._load_recipe_file(str(path))
                    settle()
                    order = [name for word in ('point', 'line') for name in getattr(panel.model.values, f'{word}_datasets')]
            elif kind == 'theme':
                window._apply_application_palette(str(rng.choice(THEMES)), persist=False)
            elif kind == 'use':
                use(key, name in out)
                out ^= {name}
            elif kind == 'remove':
                if rng.random() < .5:
                    continue
                panel.show_part(*key)
                panel.remove_part_button.click()
                settle()
                state.pop(name)
                out.discard(name)
                order.remove(name)
            else:
                panel.show_part(*key)
                settle()
                faults += check_page(name)
                choice = page(key[0])
                if kind == 'box':
                    before = proposed()
                    choice.box.click()
                    state[name] = False if state[name] else before
                    last = state[name] or last
                elif kind == 'axis':
                    axis = str(rng.choice(AXES))
                    choice.axes[axis].click()                       # does nothing while the box is not checked
                    if state[name]:
                        state[name] = last = axis
                elif kind == 'key' and state[name]:                 # The arrow keys go through the axes.
                    button = choice.axes[state[name]]
                    if os.environ.get('AWAY'):                      # Another window is in front, as it can happen on a slow machine.
                        QApplication.setActiveWindow(None)
                        button.setFocus()
                        print('  in front:', QApplication.activeWindow(), 'focus:', QApplication.focusWidget(), flush=True)
                    elif not in_front(button):
                        print(f'  step {step}: no focus for the button; in front is {QApplication.activeWindow()}, the focus is at {QApplication.focusWidget()}', flush=True)
                        continue
                    QTest.keyClick(button, Qt.Key.Key_Right)
                    state[name] = last = AXES[min(AXES.index(state[name]) + 1, 2)]      # The last one stays.
                elif kind == 'window':                              # A window that is closed again changes nothing.
                    def leave_it(dialog):
                        dialog.mirror.box.click()
                        dialog.mirror.axes['z'].click()
                        return 0

                    p.on_dialog['SolidDialog'] = leave_it
                    panel.add_part_actions['piece'].trigger()
                settle()
                faults += check_page(name)
        settle()
        done.append(kind)
        settings = {**panel.model.values.point_response_settings, **panel.model.values.line_response_settings}
        found = {each: settings.get(each, {}).get('mirror', False) for each in state}
        if found != state:
            faults.append(f'the vehicle has {found}, expected {state}')
        for each in state:
            if kinds_of[each] == 'point' and each not in out:
                want = place_of(layouts[each], state[each])
                if as_set(drawn_places(each) / .0254) != as_set(want):
                    faults.append(f'drawn for {each}: {as_set(drawn_places(each) / .0254)}, expected {as_set(want)}')
                count = next(part.placed for part in panel.vehicle_parts() if part.key == ('point', each))
                if count != f'{len(want)} cop{"y" if len(want) == 1 else "ies"}' and count != f'{len(want)} point{"" if len(want) == 1 else "s"}':
                    faults.append(f'the list says {count!r} for {each}, expected {len(want)}')
        wrong += bool(faults)
        if faults:
            say(False, f'step {step}, {kind} {name}: {faults}'[:900])
        if wrong > 4:
            break
    say(not wrong, f'random use, seed {seed}: {len(done)} steps, {wrong} with a fault; at the end {state}, left out {sorted(out)}')


def turned_():
    """The rocket along x is the rocket along y after a turn by -90 degrees about z."""
    from GRIM_Backend.datasets.grid import RcsGrid
    raw = np.frombuffer((p.work / 'rocket.stl').read_bytes()[84:], dtype=np.dtype([('v', '<f4', (4, 3)), ('a', '<u2')])).copy()
    points = raw['v'].astype(float)
    raw['v'] = np.stack([points[..., 1], -points[..., 0], points[..., 2]], axis=-1).astype('<f4')
    head_ = (p.work / 'rocket.stl').read_bytes()[:84]
    (p.work / 'along_x.stl').write_bytes(head_ + raw.tobytes())
    grid = RcsGrid.load(str(p.work / 'rocket.grim'))
    print('the body has azimuths', grid.azimuths[:3], '...', grid.azimuths[-1], 'elevations', grid.elevations, 'channels', grid.polarizations, flush=True)
    grid.shift_azimuth(-90.).save(str(p.work / 'along_x.grim'))
    side = [(3.2, 11., 2.3, 20.), (2.0, 6., 3.4, 75.), (3.8, -4., -1.0, 140.)]
    line = [(2.4, 14., 3.1), (3.5, 9., 1.8), (3.0, 3., 2.5)]
    write = lambda name, rows: (p.work / name).write_text(rows)
    write('side_y.csv', 'x,y,z,angle\n' + ''.join(f'{x},{y},{z},{a}\n' for x, y, z, a in side))
    write('side_x.csv', 'x,y,z,angle\n' + ''.join(f'{y},{-x},{z},{a - 90}\n' for x, y, z, a in side))
    write('line_y.csv', 'x,y,z\n' + ''.join(f'{x},{y},{z}\n' for x, y, z in line))
    write('line_x.csv', 'x,y,z\n' + ''.join(f'{y},{-x},{z}\n' for x, y, z in line))

    def built(body, mesh, name, axis):
        panel.clear_all()
        settle()
        browse(panel.base_picker, body)
        if Path(panel.surface_picker.path()).name != mesh:
            browse(panel.surface_picker, mesh)
        choose(panel.surface_units, 'inches')
        choose(panel.coordinate_units, 'inches')
        for kind, response in (('piece', 'latch.grim'), ('line', 'joint.grim')):
            def answer(dialog):
                dialog.pickers['response'].set_path(str(p.work / response))
                dialog.pickers['response'].editing_finished.emit()
                dialog.csv.set_path(str(p.work / f'{"side" if kind == "piece" else "line"}_{name}.csv'))
                dialog.csv.editing_finished.emit()
                dialog.onto_surface.setChecked(True)
                if axis:
                    dialog.mirror.box.click()
                    dialog.mirror.axes[axis].click()
                dialog.accept()
                if dialog.problem.text():
                    print('the window says', dialog.problem.text(), flush=True)
                return dialog.result()

            p.on_dialog['SolidDialog' if kind == 'piece' else 'LineDialog'] = answer
            panel.add_part_actions[kind].trigger()
            settle()
        say(panel.next_step_label.text().startswith('Ready'), f'{body}, {axis or "one side"}: {[part.placed for part in panel.vehicle_parts()]}, {panel.next_step_label.text()[:200]}')
        build(f'{name}_{axis or "one"}.grim')
        done = RcsGrid.load(str(p.work / f'{name}_{axis or "one"}.grim'))
        order_ = np.argsort(np.round(np.mod(done.azimuths, 360.), 6))
        return np.mod(done.azimuths, 360.)[order_], done.elevations, done.rcs[order_]

    results = {(name, axis): built(body, mesh, name, axis) for name, body, mesh, axes in (('y', 'rocket.grim', 'rocket.stl', (None, 'x', 'z')), ('x', 'along_x.grim', 'along_x.stl', (None, 'y', 'z')))
               for axis in axes}
    grid_y = results['y', None]
    peak = np.abs(results['y', 'x'][2] - grid_y[2]).max()
    say(peak > 0, f'the mirror images add up to {peak:.3g}, beside a vehicle with up to {np.abs(grid_y[2]).max():.3g}')
    for one, other in ((('y', None), ('x', None)), (('y', 'x'), ('x', 'y')), (('y', 'z'), ('x', 'z'))):
        az, el, first = results[one]
        az2, el2, second = results[other]
        index = {round(float(a), 5) % 360.: i for i, a in enumerate(az2)}
        pairs = [(i, index[round(float(a - 90.) % 360., 5) % 360.]) for i, a in enumerate(az) if round(float(a - 90.) % 360., 5) % 360. in index]
        i, j = np.array(pairs).T
        apart = np.abs(first[i] - second[j]).max() / peak
        say(len(pairs) > .9 * len(az) and apart < 2e-4, f'along {one[0]} mirrored across {one[1]}, and along {other[0]} across {other[1]}: {len(pairs)} azimuths, {apart:.1e} of the mirror images apart')
    # The images themselves are the mirrored field of the originals.
    for name, axis in (('y', 'x'), ('y', 'z'), ('x', 'y'), ('x', 'z')):
        az, el, one = results[name, None]
        body = RcsGrid.load(str(p.work / ('rocket.grim' if name == 'y' else 'along_x.grim')))
        order_ = np.argsort(np.round(np.mod(body.azimuths, 360.), 6))
        added = one - body.rcs[order_]
        images = results[name, axis][2] - one
        ways = {'x': lambda a, e: (180. - a, e), 'y': lambda a, e: (-a, e), 'z': lambda a, e: (a, -e)}[axis]
        look_of = {(round(float(a), 5) % 360., round(float(e), 5)): (i, j) for i, a in enumerate(az) for j, e in enumerate(el)}
        channels = [str(channel) for channel in body.polarizations]
        sign = np.array([1. if channel in ('VV', 'HH') else -1. for channel in channels])
        errors, count_ = [], 0
        for (a, e), (i, j) in look_of.items():
            a2, e2 = ways(a, e)
            other = look_of.get((round(float(a2) % 360., 5) % 360., round(float(e2) + 0., 5)))
            if other is not None:
                errors.append(np.abs(images[i, j] - added[other] * sign).max())
                count_ += 1
        say(count_ > 0 and max(errors) / peak < 2e-3, f'along {name}, across {axis}: at {count_} looks the images give the mirrored field of the originals, {max(errors) / peak:.1e} apart' if count_ else f'along {name}, across {axis}: no pair of looks')


def headless_():
    vehicle()
    for name, axis in (('latch', 'z'), ('seam', 'x'), ('joint', 'x')):
        panel.show_part(*named(name))
        settle()
        page(named(name)[0]).box.click()
        page(named(name)[0]).axes[axis].click()
        settle()
    first = build('by_window.grim')
    path = p.work / 'by_command.assembly.json'
    panel.save_recipe_path(path)
    text = path.read_text()
    (p.work / 'by_command.assembly.json').write_text(text.replace('by_window.grim', 'by_command.grim'))
    done = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'GRIM_Backend.assembly.headless', 'run', str(path)], cwd=p.tree, capture_output=True, text=True, encoding='utf-8')
    say(done.returncode == 0, f'the command line builds it: {done.stdout[-200:]!r} {done.stderr[-300:]!r}')
    from GRIM_Backend.datasets.grid import RcsGrid
    made = [name for name in ('by_command.grim',) if (p.work / name).exists()]
    if made:
        second = RcsGrid.load(str(p.work / made[0])).rcs / np.sqrt(4. * np.pi)              # as build() gives it
        say(np.array_equal(np.asarray(first), np.asarray(second)), f'both fields are the same, {np.abs(np.asarray(first) - np.asarray(second)).max():.1e} apart')
    else:
        print('new files', sorted(each.name for each in p.work.glob('*.grim')), flush=True)


def older_():
    vehicle()
    for name in 'latch', 'seam':
        panel.show_part(*named(name))
        settle()
        page(named(name)[0]).box.click()
        settle()
    field_ = build('across_x.grim')
    path = p.work / 'across_x.assembly.json'
    panel.save_recipe_path(path)
    text = path.read_text()
    say(text.count('"mirror": "x"') == 2, 'saved with the axis')
    old = p.work / 'older.assembly.json'
    old.write_text(text.replace('"mirror": "x"', '"mirror": true'))
    panel.clear_all()
    settle()
    panel._load_recipe_file(str(old))
    settle()
    panel.show_part(*named('latch'))
    say(says(page('point')) == ('x', 'x', {True}), f'a vehicle of a version before opens with {says(page("point"))}')
    say(np.array_equal(build('older.grim'), field_), 'and gives the same field')
    told = []
    panel.build_failed.connect(told.append)
    for word, said in (('"w"', 'mirror must be'), ('1', 'mirror must be'), ('null', 'mirror must be'), ('""', 'mirror must be'), ('["x"]', 'mirror must be')):
        bad_one = p.work / 'bad.assembly.json'
        bad_one.write_text(text.replace('"mirror": "x"', f'"mirror": {word}', 1))
        before = [part.key for part in panel.vehicle_parts()]
        panel._recipe_dirty = False
        told.clear()
        panel._load_recipe_file(str(bad_one))
        settle()
        shown = panel.status_label.text(), window.status.currentMessage()
        say(len(told) == 1 and said in told[0] and any(told[0] in each for each in shown) and [part.key for part in panel.vehicle_parts()] == before,
            f'a vehicle with mirror {word}: told {told}, under the parts {shown[0]!r}, in the status bar {shown[1]!r}, the vehicle before stays'[:600])


for part in mine_144:
    name, _, number = part.partition('=')
    with p.step(part):
        random_axis(int(number)) if name == 'random' else {'looks': looks_, 'turned': turned_, 'headless': headless_, 'older': older_}[name]()
for problem in p.problems:
    say(False, f"{problem['where']}: {problem['error']}\n{problem.get('trace', '')}")
print(bad, 'WRONG', flush=True)
from probe_kit import leave
panel._recipe_dirty = False
leave(0)
