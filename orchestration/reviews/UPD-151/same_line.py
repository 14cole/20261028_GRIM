"""UPD-151: a line that is on the vehicle already is not added again.

    PYTHONPATH=orchestration/checks python same_line.py CHECKOUT OUT FILES [PART ...]

FILES is a folder that UPD-123/rocket_files.py has written.

random=N   ``line_there_already`` against lines whose places I know, N random vehicles (SEED)
window     through + Add part and through drops: the same line, turned around, divided, a part of it, a longer one, a loop,
           other units, after a rename, after the part was removed, in a vehicle that was saved and opened again
pair       a line from two 2-D files, one with the gap and one without it
sides      a seam on each side of a plate without thickness, whose sides the normals of the CSV tell
image      a line where the mirror image of another one is, and the same for 3-D parts: refused, or asked about
"""
import os
import sys
from pathlib import Path

mine_151 = sys.argv[4:] or ['random=400', 'window', 'pair', 'sides', 'image']
sys.argv[4:] = ['none']
HERE_151 = Path(__file__).resolve().parent
__file__ = str(HERE_151.parent / 'UPD-148' / 'drop_again.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nimport contextlib\nimport io\nfor part_148')[0], __file__, 'exec'), globals())
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QPlainTextEdit, QTextEdit, QTreeWidget
from GRIM_Backend.assembly.calculation.mirrored_placements import SAME_PLACE, line_there_already


# ---- the function alone

def along(path, other, distance, steps=400):
    """Whether a line runs along another one for its whole length: many points on each segment, with exact distances."""
    parts = np.linspace(0., 1., steps + 1)[:, None]
    points = np.concatenate([one + parts * (two - one) for one, two in path])
    nearest = np.full(len(points), np.inf)
    for one, two in other:
        way = two - one
        part = np.clip((points - one) @ way / max(way @ way, 1e-300), 0., 1.)[:, None]
        nearest = np.minimum(nearest, np.linalg.norm(points - one - part * way, axis=1))
    return nearest.max() <= distance


def segments(points):
    points = np.asarray(points, float)
    return np.stack([points[:-1], points[1:]], axis=1)


def random_lines(number):
    rng = np.random.default_rng(int(os.environ.get('SEED', '1')))
    wrong_, refused, kinds = 0, 0, {}
    for turn in range(number):
        size = float(rng.choice([.05, 1., 40., 3000.]))
        spot = lambda: rng.integers(-3, 4, 3) / 3. * size
        def line():
            count = int(rng.integers(2, 7))
            points = [spot()]
            while len(points) < count:
                new = points[-1].copy()
                new[rng.integers(3)] = rng.integers(-3, 4) / 3. * size          # on a grid, so that lines meet and overlap
                if not np.allclose(new, points[-1]):
                    points.append(new)
            if rng.random() < .3 and not np.allclose(points[0], points[-1]):
                points.append(points[0])
            return np.array(points)
        others = [line() for _ in range(int(rng.integers(1, 7)))]
        news = []
        for _ in range(int(rng.integers(1, 4))):
            base = others[rng.integers(len(others))]
            kind = str(rng.choice(['same', 'turned', 'divided', 'part', 'longer', 'beside', 'near', 'loop', 'other', 'corner']))
            new = base.copy()
            if kind == 'turned':
                new = new[::-1]
            elif kind == 'divided':
                at = rng.random((len(new) - 1, 2))
                new = np.concatenate([[new[0]]] + [np.sort(at[n])[:, None] * (new[n + 1] - new[n]) + new[n] if k == 0 else [new[n + 1]] for n in range(len(new) - 1) for k in (0, 1)])
            elif kind == 'part':
                new = np.array([new[0], new[0] + rng.uniform(.2, .8) * (new[1] - new[0])])
            elif kind == 'longer':
                way = new[-1] - new[-2]
                new = np.concatenate([new, [new[-1] + rng.uniform(.2, .8) * way]])
            elif kind in ('beside', 'near'):
                way = rng.normal(size=3)
                largest = max(np.abs(each).max() for each in others)
                new = new + way / np.linalg.norm(way) * largest * SAME_PLACE * (.5 if kind == 'near' else 3.)
            elif kind == 'loop' and np.allclose(new[0], new[-1]):
                new = np.roll(new[:-1], int(rng.integers(len(new) - 1)), axis=0)
                new = np.concatenate([new, new[:1]])[::rng.choice([-1, 1])]
            elif kind in ('other', 'corner'):
                new = line()
                if kind == 'corner':
                    new[0] = base[-1]
                    if np.allclose(new[0], new[1]):
                        continue
            news.append((kind, new))
        if not news:
            continue
        paths, on = [segments(new) for _kind, new in news], [segments(each) for each in others]
        same = SAME_PLACE * max(np.abs(path).max() for path in (*paths, *on))
        wanted = {(n, k) for n, path in enumerate(paths) for k, other in enumerate(on) if along(path, other, same) or along(other, path, same)}
        found = line_there_already(paths, on)
        first = min(wanted) if wanted else None
        for kind, _new in news:
            kinds[kind] = kinds.get(kind, 0) + 1
        refused += bool(wanted)
        if (found and tuple(found)) != first:
            wrong_ += 1
            if wrong_ <= 5:
                print('      vehicle', turn, 'says', found, 'expected', first, [kind for kind, _new in news], [new.round(4).tolist() for _kind, new in news], [each.round(4).tolist() for each in others])
    say(wrong_ == 0 and refused > number / 5, f'{number} random vehicles, {refused} of them with a line that is there already: {wrong_} told wrong; {kinds}')


# ---- in the window

def add(csv, response, name='', without='', mirror=False, **more):
    """What + Add part > Line expansion does when the window is accepted. The reason for a refusal, or ''."""
    try:
        panel.add_line({'points_csv': str(D / csv), 'response': str(D / response), 'without_gap': str(D / without) if without else '',
                        'name': name or Path(csv).stem, 'mirror': mirror, 'flip_drawing': False, 'onto_surface': False, **more})
    except ValueError as problem:
        return str(problem)
    settle()
    return ''


def lines(name, *found):
    table(name, [(f'line{n}', *point) for n, points in enumerate(found) for point in points], 'line,x,y,z')


SIDE = 3.93701
LONG = [(SIDE, 27., 0.), (SIDE, 4., 0.), (SIDE, -27., 0.)]


def in_window():
    lines('joint.csv', LONG)
    empty()
    p.on_dialog['LineDialog'] = take('line')
    say(add('joint.csv', 'joint.grim') == '', 'the first line is added')
    print('      parts', names())
    cases = {
        'copy.csv': [LONG], 'turned.csv': [LONG[::-1]], 'straight.csv': [[LONG[0], LONG[2]]], 'divided.csv': [[LONG[0], (SIDE, 10., 0.), (SIDE, 1., 0.), LONG[2]]],
        'part.csv': [[(SIDE, 10., 0.), (SIDE, -10., 0.)]], 'longer.csv': [[(SIDE, 28., 0.), (SIDE, -28., 0.)]],
        'second.csv': [[(-SIDE, 27., 0.), (-SIDE, -27., 0.)], LONG]}
    for name, found in cases.items():
        lines(name, *found)
        before = names()
        text = add(name, 'joint.grim')
        say('is on the vehicle already, with the same response, as joint.' in text and names() == before, f'{name}: {text}')
    lines('other.csv', [(-SIDE, 27., 0.), (-SIDE, -27., 0.)])
    lines('meets.csv', [(SIDE, -27., 0.), (0., -27., SIDE)])
    lines('crosses.csv', [(0., 0., SIDE), (SIDE, 0., 0.), (0., 0., -SIDE)])
    lines('overlap.csv', [(SIDE, 0., 0.), (SIDE, -29., 0.)])
    for name in ('other.csv', 'meets.csv', 'crosses.csv', 'overlap.csv'):
        text = add(name, 'joint.grim')
        say(text == '', f'{name} is added {text}')
    count = len(names())
    # In the window itself, and with files that are dropped.
    drop(['copy.csv', 'joint.grim'])
    print('      dropped:', windows, questions, '|', panel.status_label.text())
    say(len(names()) == count and any('already, with the same response, as joint' in str(each) for each in windows), 'a copy of the CSV dropped with the response is refused')
    # Another name for the part.
    panel.show_part('line', 'joint')
    text = add('copy.csv', 'joint.grim', 'third')
    say('as joint.' in text, f'told by the name of the part: {text}')
    # Saved and opened again: the response is a path relative to the vehicle then.
    path = D / 'vehicle.json'
    panel.save_recipe_path(path) if hasattr(panel, 'save_recipe_path') else None
    settle()
    panel.clear_all(); settle()
    panel._load_recipe_file(path) if hasattr(panel, '_load_recipe_file') else None
    settle()
    say(len(names()) == count, f'opened again: {names()}')
    text = add('turned.csv', 'joint.grim')
    say('is on the vehicle already' in text, f'in the vehicle opened again: {text}')
    # Removed, it can be added again.
    panel.show_part('line', 'joint'); panel.remove_part_button.click(); settle()
    say('joint' not in names() and add('turned.csv', 'joint.grim') == '', f'after joint was removed, it is added again: {names()}')


def pair():
    lines('joint.csv', LONG)
    flat('skin.grim', 0.), flat('gap.grim', 1.)
    for old in D.glob('gap_minus_skin*.grim'):
        old.unlink()
    empty()
    say(add('joint.csv', 'gap.grim', 'one', 'skin.grim') == '', f'added from two files: {names()}')
    lines('copy.csv', LONG)
    text = add('copy.csv', 'gap.grim', 'two', 'skin.grim')
    say('already, with the same response, as one.' in text, f'the same two files again: {text}')
    text = add('copy.csv', 'gap_minus_skin.grim', 'two')
    say('already, with the same response, as one.' in text, f'the difference itself: {text}')
    say(sorted(each.name for each in D.glob('gap_minus*.grim')) == ['gap_minus_skin.grim'], f"differences in the folder: {sorted(each.name for each in D.glob('gap_minus*.grim'))}")


def stl(name, triangles):
    data = np.zeros(len(triangles), [('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    v = np.asarray(triangles, float)
    n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    data['n'], data['v'] = n / np.linalg.norm(n, axis=1)[:, None], v
    (D / name).write_bytes(bytes(80) + np.uint32(len(v)).tobytes() + data.tobytes())


def sides():
    a, b, c, d = (-5, -20, 0), (5, -20, 0), (5, 20, 0), (-5, 20, 0)
    stl('fin.stl', [(a, b, c), (a, c, d), (a, c, b), (a, d, c)])            # a plate without thickness, seen from both sides
    kept = dict(np.load(D / 'rocket.grim', allow_pickle=False))
    kept['elevations'] = np.array([-20., 0., 20.])
    with open(D / 'fin.grim', 'wb') as file:
        np.savez(file, **kept)
    for name, z in (('upper.csv', 1), ('lower.csv', -1)):
        table(name, [(0, 10, 0, 0, 0, z), (0, -10, 0, 0, 0, z)], 'x,y,z,nx,ny,nz')
    table('both.csv', [(line, 0, y, 0, 0, 0, z) for line, z in (('u', 1), ('l', -1)) for y in (10, -10)], 'line,x,y,z,nx,ny,nz')
    def plate():
        panel.clear_all(); settle()
        drop(['fin.grim'])
        browse(panel.surface_picker, 'fin.stl')
        choose(panel.surface_units, 'inches'); choose(panel.coordinate_units, 'inches')
    plate()
    say(add('both.csv', 'joint.grim') == '', f'both sides in one CSV: {names()}')
    together = build('both.grim')
    plate()
    say(add('upper.csv', 'joint.grim') == '', f'the upper side: {names()}')
    one = build('upper.grim')
    print(f'      the lower side adds up to {np.abs(together - one).max():.3g} to a field of up to {np.abs(one).max():.3g}')
    text = add('lower.csv', 'joint.grim')
    say(text == '', f'the lower side: {text or names()}')
    if not text:
        say(np.allclose(build('sides.grim'), together, atol=1e-6), 'the field with a part for each side is that of one CSV with both')


def to_check():
    """What the panel says about mirror images, wherever it says it."""
    texts = [label.text() for label in panel.findChildren(QLabel)]
    texts += [view.toPlainText() for kind in (QPlainTextEdit, QTextEdit) for view in panel.findChildren(kind)]
    for view in panel.findChildren(QTreeWidget):
        texts += [item.text(column) for item in view.findItems('', Qt.MatchFlag.MatchContains | Qt.MatchFlag.MatchRecursive) for column in range(view.columnCount())]
    lines_ = [line.strip() for text in texts for line in text.splitlines()]
    return [line for line in dict.fromkeys(lines_) if 'mirror image' in line.lower()]


def image():
    lines('joint.csv', LONG), lines('other.csv', [(-x, y, z) for x, y, z in LONG])
    empty()
    say(add('joint.csv', 'joint.grim', mirror='x') == '', f'a line mirrored across x: {names()}')
    before = build('mirrored.grim')
    text = add('other.csv', 'joint.grim')
    print('      a line where its image is:', text or f'added: {names()}')
    if not text:
        print('      says before the build:', panel.next_step_label.text(), to_check())
        print(f"      the field changes by up to {np.abs(build('twice.grim') - before).max():.3g} (up to {np.abs(before).max():.3g})")
        print('      says after it:', panel.next_step_label.text(), '|', panel.status_label.text(), to_check())
    say(bool(text or to_check()), f"a line at the place of a mirror image is {'refused' if text else 'asked about after the build'}")
    p.on_dialog['SolidDialog'] = take('3-D part')
    empty()
    latches('latches.csv', 1), table('image.csv', [(-float(x), y, z, a) for x, y, z, a in latch_rows[:1]], 'x,y,z,angle')
    add_it(['latch.grim', 'latches.csv'], 'Latch', 'x')
    count = names()
    drop(['image.csv', 'latch.grim'])
    print('      a 3-D part where the image of another one is:', windows, names())
    print('      says before the build:', panel.next_step_label.text(), to_check())
    build('point_twice.grim')
    print('      says after it:', panel.next_step_label.text(), '|', panel.status_label.text(), to_check())
    say(bool(names() == count or to_check()), f"a 3-D part at the place of a mirror image is {'refused' if names() == count else 'asked about after the build'}")


for part_151 in mine_151:
    name_151, _, number_151 = part_151.partition('=')
    print('##', part_151)
    with p.step(part_151):
        {'random': lambda: random_lines(int(number_151 or 400)), 'window': in_window, 'pair': pair, 'sides': sides, 'image': image}[name_151]()
for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'], problem.get('trace', '')[-900:])
print(f'{wrong} WRONG, {len(p.problems)} problems')
sys.stdout.flush()
panel._recipe_dirty = False
window._confirm_python_script_close = lambda *_: True
from probe_kit import leave
leave(1 if wrong or p.problems else 0)
