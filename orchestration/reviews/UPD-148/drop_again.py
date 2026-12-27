"""UPD-148: the files of a part dropped again, on a rocket with every kind of part, through Qt's own drag and drop.

    PYTHONPATH=orchestration/checks python drop_again.py CHECKOUT OUT FILES [PART ...]

FILES is a folder that UPD-123/rocket_files.py has written.

each       a changed CSV with its response: no window, the settings stay, and the built field is that of a vehicle put together anew
pair       lines whose response is the difference of two 2-D files: solved again, one line and two lines that share them
numbered   the same with files whose own names end in a number, such as skin.grim and skin_2.grim
shared     parts that share a CSV or a response, dropped together
saved      a saved vehicle that is opened again, also after its folder was moved
stale      a response that was solved again and is dropped with a CSV that stayed the same, after the vehicle was built
refused    a faulty CSV, a pair that does not fit: the vehicle stays as it was, and GRIM says why
many=N     how long it takes with N lines and 2 N responses
random=N   N random drops of the files of some parts, changed or not, against a model of my own (SEED)
"""
import json
import os
import sys
import time
from pathlib import Path

mine_148 = sys.argv[4:] or ['each', 'pair', 'shared', 'saved', 'stale', 'refused', 'random=60']
HERE_148 = Path(__file__).resolve().parent
__file__ = str(HERE_148.parent / 'UPD-123' / 'drop.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('ALL = [')[0], __file__, 'exec'), globals())
from GRIM_Backend.datasets.grid import RcsGrid

THREE = [('piece', 'Inlet', 'in place', 'inlet.grim')]
base_joint = dict(np.load(D / 'joint.grim', allow_pickle=False))


def with_field(source, target, change_, **other):
    """Save a response with another field and all that it says about itself."""
    kept = dict(np.load(source, allow_pickle=False))
    kept.update(other, rcs_complex=change_(kept['rcs_complex']))
    with open(target, 'wb') as file:
        np.savez(file, **kept)


def flat(name, share):
    """A 2-D response: that of a skin, and ``share`` times what a gap adds to it."""
    def fields_(gap):
        angles = np.radians(base_joint['azimuths'])[:, None, None, None]
        return .2 * np.exp(1j * (.4 + .3 * np.cos(angles))) + share * gap
    with_field(files / 'joint.grim', D / name, fields_, units=np.array(str(base_joint['units']).replace('dBsm', 'dBke')))       # as GHOST saves them


def table(name, rows, columns='x,y,z'):
    (D / name).write_text(columns + '\n' + ''.join(','.join(str(v) for v in row) + '\n' for row in rows))


latch_rows = [line.split(',') for line in (files / 'latches.csv').read_text().split()[1:]]
line_rows_ = [line.split(',') for line in (files / 'joint.csv').read_text().split()[1:]]


def latches(name, count, dy=0.):
    table(name, [(x, round(float(y) + dy, 4), z, a) for x, y, z, a in latch_rows[:count]], 'x,y,z,angle')


def side(name, x, ends):
    table(name, [(x, y, 0.) for y in ends])


def names():
    return {part.key[1]: (part.placed, part.response) for part in panel.vehicle_parts() if part.key[1]}


def settings():
    mapped = {kind: getattr(panel, f'{kind}_mapping').response_settings() for kind in ('point', 'line')}
    return json.loads(json.dumps(mapped, default=str))


def quiet(files, what, wanted):
    """Drop files. No window and no question may come up, and the parts are the wanted ones."""
    before = settings()
    drop(files)
    say(not windows and not questions and names() == wanted and settings() == before, f'{what}: {names()}' + (
        '' if names() == wanted else f' INSTEAD OF {wanted}') + ('' if not windows and not questions else f' WITH {windows} {questions}') + (
        '' if settings() == before else f' OTHER SETTINGS {settings()} instead of {before}'))


def add_it(files, name=None, mirror=None, flip=False):
    """Drop the files of a new part and enter its name and its mirror axis in the window."""
    for kind in ('SolidDialog', 'LineDialog'):
        def answer(dialog, kind=kind):
            windows.append((kind, Path(dialog.csv.path()).name))
            if name and hasattr(dialog, 'name_edit'):
                dialog.name_edit.setText(name)
            if mirror:
                dialog.mirror.box.setChecked(True)
                dialog.mirror.axes[mirror].click()
            if flip and hasattr(dialog, 'flip'):
                dialog.flip.setChecked(True)
            dialog.accept()
            if not dialog.result():
                windows.append(('not added', dialog.problem.text()))
                dialog.reject()
            return dialog.result()
        p.on_dialog[kind] = answer
    drop(files)
    say(len(windows) == 1, f'one window for {files}: {windows}')
    p.on_dialog['SolidDialog'], p.on_dialog['LineDialog'] = take('3-D part'), take('line')


def whole(again=False):
    """The body, latches mirrored across z, and a line mirrored across x whose side is turned."""
    empty()
    add_it(['latch.grim', 'latches.csv'], 'Latch', 'z')
    add_it(['joint.grim', 'joint.csv'], 'joint', 'x', True)


def fresh_files():
    latches('latches.csv', 2)
    side('joint.csv', 3.93701, (27.55906, 3.93701, -27.55906))
    flat('skin.grim', 0.), flat('skin_with_gap.grim', 1.)


def each():
    fresh_files()
    whole()
    print('settings', settings())
    quiet(['latches.csv', 'latch.grim'], 'the same files', dict(names()))
    first = names()
    latches('latches.csv', 3, 2.)
    side('joint.csv', 3.93701, (20., 3.93701, -20.))
    quiet(['latches.csv', 'latch.grim'], 'three latches', {**first, 'Latch': ('6 points', 'latch.grim')})
    quiet(['joint.grim', 'joint.csv'], 'a shorter line', {**first, 'Latch': ('6 points', 'latch.grim')})
    updated = build('updated.grim')
    whole()
    anew = build('anew.grim')
    say(np.array_equal(updated, anew), f'the field of the updated vehicle is that of one put together anew: {np.abs(updated - anew).max():.2g} of {np.abs(anew).max():.2g} off')
    latches('latches.csv', 2), side('joint.csv', 3.93701, (27.55906, 3.93701, -27.55906))
    quiet(['rocket.grim', 'rocket.stl', 'latch.grim', 'latches.csv', 'joint.grim', 'joint.csv'], 'the whole vehicle', {**names(), 'Latch': ('4 points', 'latch.grim')})


def held(name):
    """What the response of a line holds, as a share of the gap."""
    kept = RcsGrid.load(str(panel.line_mapping.path(name) if hasattr(panel.line_mapping, 'path') else [part.source for part in panel.vehicle_parts() if part.key[1] == name][0]))
    joint = RcsGrid.load(str(files / 'joint.grim'))
    return round(float(np.abs(kept.rcs).max() / np.abs(joint.rcs).max()), 3)


def pair():
    fresh_files()
    both = ['skin.grim', 'skin_with_gap.grim']
    side('door.csv', 3.93701, (27., 4., -27.)), side('hatch.csv', -3.93701, (20., 4., -20.))
    empty()
    add_it(['door.csv', *both], 'door')
    say(held('door') == 1, f'the response of the door holds {held("door")} times the gap')
    side('door.csv', 3.93701, (25., 4., -25.))
    quiet(['door.csv', *both], 'the door with both files', names())
    flat('skin_with_gap.grim', 2.)
    drop([both[1], 'door.csv', both[0]])
    say(not windows and list(names()) == ['door'] and held('door') == 2, f'solved again: {names()}, holds {held("door")} times the gap, windows {windows}')
    add_it(['hatch.csv', *both], 'hatch')
    say(held('door') == held('hatch') == 2, f'two lines with the same files: {names()}')
    flat('skin_with_gap.grim', 3.)
    drop(['door.csv', 'hatch.csv', *both])
    say(not windows and held('door') == held('hatch') == 3, f'both lines dropped after the files were solved again: {names()}, hold {held("door")} and {held("hatch")} times the gap, windows {windows}, status {panel.status_label.text()!r}')
    flat('skin_with_gap.grim', 4.)
    drop(['door.csv', 'hatch.csv', *both, 'rocket.grim', 'rocket.stl'])
    say(not windows and held('door') == held('hatch') == 4, f'the whole vehicle dropped after the files were solved again: {names()}, hold {held("door")} and {held("hatch")} times the gap, windows {windows}, status {panel.status_label.text()!r}')


def numbered():
    """The difference of two files is called WITH_minus_WITHOUT.grim, and _2 stands behind it if that name was taken."""
    def two_skins():
        fresh_files()
        for old in D.glob('*_minus_*'):
            old.unlink()
        flat('skin.grim', 0.), flat('skin_2.grim', .5), flat('gap_a.grim', 1.), flat('gap_b.grim', 2.)
        side('door.csv', 3.93701, (27., 4., -27.)), side('hatch.csv', -3.93701, (20., 4., -20.))
        empty()

    everything = ['door.csv', 'gap_a.grim', 'hatch.csv', 'gap_b.grim', 'skin.grim', 'skin_2.grim']
    two_skins()
    add_it(['door.csv', 'gap_a.grim', 'skin.grim'], 'door'), add_it(['hatch.csv', 'gap_b.grim', 'skin_2.grim'], 'hatch')
    say((held('door'), held('hatch')) == (1, 1.5), f'each line with a skin of its own: {names()}, hold {held("door")} and {held("hatch")} times the gap')
    kept = names()
    for order in (everything, everything[::-1]):
        drop(order)
        say(not windows and (held('door'), held('hatch')) == (1, 1.5), f'dropped again as {order}: {names()}, hold {held("door")} and {held("hatch")} times the gap (1 and 1.5 are right), windows {windows}')
    # The door is solved again, so that its second difference has the number 2, too.
    two_skins()
    add_it(['door.csv', 'gap_a.grim', 'skin.grim'], 'door')
    flat('gap_a.grim', 3.)
    drop(['door.csv', 'gap_a.grim', 'skin.grim'])
    say(held('door') == 3, f'the door solved again: {names()}, holds {held("door")} times the gap')
    add_it(['hatch.csv', 'gap_b.grim', 'skin_2.grim'], 'hatch')
    for order in (everything, everything[::-1]):
        drop(order)
        say(not windows and (held('door'), held('hatch')) == (3, 1.5), f'dropped again as {order}: {names()}, hold {held("door")} and {held("hatch")} times the gap (3 and 1.5 are right), windows {windows}')


def shared():
    fresh_files()
    shutil.copy(D / 'latch.grim', D / 'vent.grim')
    empty()
    side('seam.csv', -3.93701, (20., 4., -20.))
    add_it(['joint.csv', 'joint.grim'], 'joint'), add_it(['seam.csv', 'joint.grim'], 'seam')
    kept = names()
    quiet(['joint.csv', 'seam.csv', 'joint.grim'], 'two lines with one response', kept)
    latches('bolts.csv', 2, -7.)
    add_it(['latches.csv', 'latch.grim'], 'Latch'), add_it(['bolts.csv', 'latch.grim'], 'Bolts')
    kept = names()
    quiet(['latches.csv', 'bolts.csv', 'latch.grim'], 'two 3-D parts with one response', kept)
    quiet(['bolts.csv', 'latch.grim'], 'the second of them', kept)
    say(panel._selected_part[1] == 'Bolts', f'the chosen part is {panel._selected_part[1]}')
    quiet(['latches.csv', 'bolts.csv', 'joint.csv', 'seam.csv', 'latch.grim', 'joint.grim', 'rocket.grim', 'rocket.stl'], 'all of the vehicle', kept)
    # Two parts whose points came from one CSV, at different times.
    latches('bolts.csv', 2, 5.)
    add_it(['bolts.csv', 'vent.grim'], 'Vents')
    kept = names()
    latches('bolts.csv', 1, -7.)
    drop(['bolts.csv', 'latch.grim', 'vent.grim'])
    print('one CSV for two parts, dropped with both responses:', kept, '->', names(), 'windows', windows, 'questions', questions, 'status', ' '.join(panel.status_label.text().split()))
    say(set(names()) == set(kept), 'no part was added')


def reopened(path):
    panel._recipe_dirty = False
    panel.clear_all(), settle()
    panel._load_recipe_file(str(path))
    settle()


def saved():
    global D
    fresh_files()
    whole()
    kept, own = names(), settings()
    path = D / 'vehicle.assembly.json'
    panel.save_recipe_path(path), settle()
    text = path.read_text(encoding='utf-8')
    print('names in the saved vehicle:', sorted({word for word in text.replace('\\\\', '/').split('"') if word.endswith(('.csv', '.grim', '.stl'))}))
    reopened(path)
    say(names() == kept, f'opened: {names()}')
    latches('latches.csv', 3, 2.)
    wanted = {**kept, 'Latch': ('6 points', 'latch.grim')}
    quiet(['latches.csv', 'latch.grim'], 'after it was opened', wanted)
    quiet(['joint.csv', 'joint.grim'], 'its line', wanted)
    # The folder is moved with all that is in it.
    here, there = D, D / 'moved'
    shutil.rmtree(there, ignore_errors=True), there.mkdir()
    for name in ('vehicle.assembly.json', 'rocket.grim', 'rocket.stl', 'latch.grim', 'latches.csv', 'joint.grim', 'joint.csv', *(
            other.name for other in here.iterdir() if 'vehicle' in other.name and other.is_file())):
        shutil.copy(here / name, there / name)
    for name in ('latch.grim', 'latches.csv', 'joint.grim', 'joint.csv'):
        (here / name).rename(here / (name + '.away'))
    try:
        reopened(there / 'vehicle.assembly.json')
        print('opened from the other folder:', names(), panel.status_label.text())
        D, before = there, names()
        latches('latches.csv', 1, 2.)
        drop(['latches.csv', 'latch.grim'])
        print('dropped from the other folder:', names(), 'windows', windows, 'questions', questions, 'status', panel.status_label.text())
        say(not windows and names() == {**before, 'Latch': ('2 points', 'latch.grim')}, 'the moved vehicle takes its files from the new folder')
    finally:
        D = here
        for name in ('latch.grim', 'latches.csv', 'joint.grim', 'joint.csv'):
            (here / (name + '.away')).rename(here / name)


def offered():
    return panel.build_button.isEnabled(), ' '.join(panel.next_step_label.text().split()), ' '.join(panel.status_label.text().split())


def stale():
    fresh_files()
    whole()
    first = build('first.grim')
    print('built:', offered())
    shutil.copy(D / 'latch.grim', D / 'latch.kept')
    with_field(D / 'latch.kept', D / 'latch.grim', lambda field_: 2 * field_)
    try:
        quiet(['latches.csv', 'latch.grim'], 'a response that was solved again', names())
        print('dropped:', offered())
        second = build('second.grim')
        whole()
        third = build('third.grim')
        say(np.array_equal(second, third) and not np.array_equal(first, second), f'the new response is used: {np.abs(second - third).max():.2g} off, {np.abs(second - first).max():.2g} other than before, of {np.abs(third).max():.2g}')
    finally:
        shutil.move(str(D / 'latch.kept'), str(D / 'latch.grim'))


def refused():
    fresh_files()
    both = ['skin.grim', 'skin_with_gap.grim']
    whole()
    side('door.csv', -3.93701, (20., 4., -20.))
    add_it(['door.csv', *both], 'door')
    kept, own = names(), settings()

    def stays(files, what, word):
        drop(files)
        status = ' '.join(panel.status_label.text().split())
        say(names() == kept and settings() == own and not windows and not questions and word in status, f'{what}: {names() if names() != kept else "as before"}, windows {windows}, status {status!r}')

    (D / 'latches.csv').write_text('x,y,z,angle\n1,2,three,90\n')
    stays(['latches.csv', 'latch.grim'], 'a word in place of a number', 'latches.csv')
    (D / 'latches.csv').write_text('')
    stays(['latches.csv', 'latch.grim'], 'an empty CSV', 'latches.csv')
    fresh_files()
    side('joint.csv', 3.93701, (20.,))
    stays(['joint.csv', 'joint.grim'], 'a line of one point', 'joint.csv')
    fresh_files()
    payload = dict(np.load(D / 'skin.grim', allow_pickle=False))
    payload['azimuths'] = payload['azimuths'] + .5
    with open(D / 'skin.grim', 'wb') as file:
        np.savez(file, **payload)
    stays(['door.csv', *both], 'two files with other angles', 'solved at different angles')
    fresh_files()
    quiet(['door.csv', *both], 'right again', kept)
    table('joint.csv', [(3.93701, 5., 0., 90.)], 'x,y,z,angle')
    stays(['joint.csv', 'joint.grim'], 'points of a 3-D part for a line', 'joint.csv')
    fresh_files()
    quiet(['joint.csv', 'joint.grim'], 'the line again', kept)


def many(number):
    number = int(number)
    fresh_files()
    empty()
    flat('skin.grim', 0.)
    lines = []
    for at in range(number):
        name = f'gap {at + 1}'
        flat(f'{name}.grim', 1 + at / 10), shutil.copy(D / 'skin.grim', D / f'clean {at + 1}.grim')
        turn = np.radians(10 + 340 * at / number)
        table(f'place {at + 1}.csv', [(round(3.93701 * np.sin(turn), 5), y, round(3.93701 * np.cos(turn), 5)) for y in (20., 0., -20.)])
        lines.append((f'place {at + 1}', name, f'clean {at + 1}'))
        add_it([f'place {at + 1}.csv', f'{name}.grim', f'clean {at + 1}.grim'], name)
    kept, start = names(), time.monotonic()
    quiet([file for place, name, clean in lines for file in (f'{place}.csv', f'{name}.grim', f'{clean}.grim')], f'{number} lines', kept)
    print(f'{number} lines with {2 * number} responses: {time.monotonic() - start:.1f} s')


def random_drops(number):
    rng = np.random.default_rng(int(os.environ.get('SEED', '1')))
    fresh_files()
    both = ['skin.grim', 'skin_with_gap.grim']
    whole()
    side('door.csv', -3.93701, (20., 4., -20.)), side('hatch.csv', -3.93701, (-20.5, -25., -27.)), latches('bolts.csv', 1, -7.)
    add_it(['door.csv', *both], 'door'), add_it(['hatch.csv', *both], 'hatch'), add_it(['bolts.csv', 'latch.grim'], 'Bolts', 'z')
    need = {'Latch': ('latches.csv', ['latch.grim']), 'Bolts': ('bolts.csv', ['latch.grim']), 'joint': ('joint.csv', ['joint.grim']), 'door': ('door.csv', both), 'hatch': ('hatch.csv', both)}
    model, share, own, faults = dict(names()), dict(door=1., hatch=1.), settings(), 0
    on_disk = {name: placed for name, (placed, _response) in model.items()}
    in_file = 1.
    for step in range(number):
        changed = []
        for name in need:
            if rng.random() < .5:
                changed.append(name)
                count = int(rng.integers(1, 5))
                if name == 'Latch':
                    latches('latches.csv', count, 2. * rng.random()); on_disk[name] = f'{2 * count} points'
                elif name == 'Bolts':
                    latches('bolts.csv', count, -7. - rng.random()); on_disk[name] = f'{2 * count} points'
                else:
                    top, low = {'joint': (27., -27.), 'door': (20., -20.), 'hatch': (-20.5, -27.)}[name]
                    side(need[name][0], 3.93701 if name == 'joint' else -3.93701, sorted((round(v, 3) for v in rng.uniform(low, top, count + 1)), reverse=True))
        if rng.random() < .3:
            in_file = float(rng.integers(1, 9))
            flat('skin_with_gap.grim', in_file)
        some = [name for name in need if rng.random() < .5] or ['Latch']
        chosen = list(dict.fromkeys(file for name in some for file in (need[name][0], *need[name][1])))
        if rng.random() < .3:
            chosen += ['rocket.grim', 'rocket.stl']
        rng.shuffle(chosen)
        before = dict(names())
        with contextlib.redirect_stdout(io.StringIO()):
            drop([str(each) for each in chosen])
        for name in some:
            model[name] = (on_disk[name], model[name][1])
            if name in share:
                share[name] = in_file
        found = {name: placed for name, (placed, _response) in names().items()}
        now = {name: held(name) for name in share if name in found}
        right = not windows and not questions and settings_but_response() == settings_but_response(own) and found == {name: placed for name, (placed, _r) in model.items()} and now == share
        if not right:
            faults += 1
            print(f'WRONG step {step}: changed {changed}, dropped {chosen}: {before} -> {names()} instead of {model}; the lines hold {now} instead of {share}; windows {windows}, questions {questions}, status {panel.status_label.text()!r}', flush=True)
            share.update(now)
    say(not faults, f'{number} random drops, {faults} with a fault')


def settings_but_response(kept=None):
    kept = settings() if kept is None else kept
    text = json.dumps(kept)
    import re
    return re.sub(r'skin_with_gap_minus_skin(_\d+)?\.grim', 'gap', text)


import contextlib
import io
for part_148 in mine_148:
    word, _, value = part_148.partition('=')
    began = time.monotonic()
    with p.step(part_148):
        {'random': random_drops, 'many': many}[word](int(value)) if value else globals()[word]()
    print(f'--- {part_148}: {time.monotonic() - began:.0f} s', flush=True)
for problem in p.problems:
    print('WRONG', problem['where'], problem['error'], problem.get('trace', '')[-1200:])
print('wrong:', wrong)
sys.stdout.flush()
from probe_kit import leave
panel._recipe_dirty = False
window._confirm_python_script_close = lambda *_: True
leave(0)
