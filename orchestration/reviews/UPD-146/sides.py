"""UPD-146: the names x, y and z in the Assembly tab stand for the right sides, on the rocket, in the real window.

    PYTHONPATH=orchestration/checks python sides.py CHECKOUT OUT FILES PICTURES [camera] [sectors] [words] [texts]

FILES is a folder that UPD-123/rocket_files.py has written.

camera    where each view looks from, taken from how the picture is projected, not from its angles
sectors   bodies that shine only toward one side of the mesh, in files that see its +y axis at azimuth 90, 0 and 40: in Results, that side
          finds the peak, and no other side does
words     the words for a direction, against a rule of my own
texts     nothing in the tab says nose, tail, left or right for a side of the vehicle
"""
import re
import sys
from pathlib import Path

HERE_146 = Path(__file__).resolve().parent
mine_146 = sys.argv[5:] or ['camera', 'sectors', 'words', 'texts']
sys.argv[5:] = ['none']
__file__ = str(HERE_146.parent / 'UPD-142' / 'eyes.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\n\nfor part in mine_:')[0], __file__, 'exec'), globals())
from mpl_toolkits.mplot3d import proj3d
from PySide6.QtWidgets import QAbstractButton, QComboBox, QLabel, QLineEdit, QTableWidget, QTreeWidget, QWidget
from PySide6.QtGui import QAction

MINUS = '\u2212'
SIDES = {'+x': (1., 0., 0.), '+y': (0., 1., 0.), MINUS + 'x': (-1., 0., 0.), MINUS + 'y': (0., -1., 0.)}


def camera_():
    axes_ = space.scene_canvas.axes
    combo = space.cmb_camera_preset
    print('  views:', [combo.itemText(n) for n in range(combo.count())], flush=True)
    say([axes_.get_xlabel().split()[0], axes_.get_ylabel().split()[0], axes_.get_zlabel().split()[0]] == ['x', 'y', 'z'],
        f'the axes are called {axes_.get_xlabel()!r}, {axes_.get_ylabel()!r}, {axes_.get_zlabel()!r}')
    for n in range(combo.count()):
        text = combo.itemText(n)
        combo.setCurrentIndex(n)
        settle()
        window.grab().save(str(pictures / f'view {text}.png'.replace('/', '-')))
        found = re.fullmatch(r'From \+([xyz]) \(([xyz])\u2013([xyz])\)', text)
        if not found:
            say(text == 'Isometric', f'{text}: no side')
            continue
        middle = np.array([np.mean(axes_.get_xlim()), np.mean(axes_.get_ylim()), np.mean(axes_.get_zlim())])
        size = min(np.ptp(axes_.get_xlim()), np.ptp(axes_.get_ylim()), np.ptp(axes_.get_zlim())) / 4
        screen = {}
        for axis, name in enumerate('xyz'):
            ends = [proj3d.proj_transform(*(middle + sign * size * np.eye(3)[axis]), axes_.get_proj()) for sign in (1, -1)]
            screen[name] = np.subtract(*ends)           # to the right, up, and away from or toward the eye
        toward, across, up = found.groups()
        # Matplotlib's depth grows toward the eye.
        fine = (abs(screen[toward][2]) > 1e-9 and np.hypot(*screen[toward][:2]) < .05 * np.hypot(*screen[across][:2])
                and abs(screen[across][1]) < .02 * abs(screen[across][0]) and abs(screen[up][0]) < .02 * abs(screen[up][1]) and screen[up][1] > 0)
        sees = _nearer(axes_, middle, size, 'xyz'.index(toward))
        say(fine and sees > 0, f'{text}: +{toward} is {"nearer" if sees > 0 else "farther"}, {across} runs across ({"to the right" if screen[across][0] > 0 else "to the left"}), {up} up')


def _nearer(axes_, middle, size, axis):
    """Which end of an axis lies in front: seen through a perspective, the nearer of two equal rods is longer."""
    kind = axes_._focal_length
    axes_.set_proj_type('persp', focal_length=.5)
    axes_.figure.canvas.draw()
    other = (axis + 1) % 3
    lengths = []
    for sign in 1, -1:
        at = middle + sign * size * np.eye(3)[axis]
        ends = [proj3d.proj_transform(*(at + s * size * np.eye(3)[other]), axes_.get_proj())[:2] for s in (1, -1)]
        lengths.append(np.hypot(*np.subtract(*ends)))
    axes_.set_proj_type('ortho' if not np.isfinite(kind) else 'persp', focal_length=None if not np.isfinite(kind) else kind)
    axes_.figure.canvas.draw()
    return lengths[0] - lengths[1]


def body_that_shines(name, north, side):
    """The rocket's file with a strong return at one azimuth: that at which the radar stands on this side of the mesh."""
    with np.load(files / 'rocket.grim', allow_pickle=False) as source:
        data = {key: source[key] for key in source.files}
    text = str(data['history'])
    assert 'axis_az=90 ' in text
    data['history'] = np.array(text.replace('axis_az=90 ', f'axis_az={north} '))
    if north != 90:
        del data['component_provenance_json']           # The PO solver's own record of its axes. GHOST has only the history.
    x, y, _ = SIDES[side]
    bearing = np.degrees(np.arctan2(-x, y))             # counterclockwise from +y, seen from above
    azimuths = np.asarray(data['azimuths'], float)
    at = (north + bearing) % 360.
    away = np.abs((azimuths - at + 180.) % 360. - 180.)
    row = int(np.argmin(away))
    field = np.full_like(data['rcs_complex'], 1e-4)
    field[row] = 3.
    data['rcs_complex'] = field
    with open(p.work / name, 'wb') as out:
        np.savez(out, **data)
    return float(azimuths[row])


def sectors_():
    vehicle()
    page_ = space.response_comparison
    for north in 90, 0, 40:        # The inlet needs looks of its own table, every 5 degrees.
        for side in SIDES:
            name = f'body_{north}_{list(SIDES).index(side)}.grim'
            bright_at = body_that_shines(name, north, side)
            browse(panel.base_picker, name)
            settle()
            panel.output_picker.set_path(str(p.work / f'built_{name}')) if hasattr(panel, 'output_picker') else None
            panel.build_button.click()
            settle()
            for _ in range(100):
                if page_._last_result is not None and window._background_job_active() is False:
                    break
                settle()
            settle()
            names = [page_.sector.itemText(n) for n in range(page_.sector.count())]
            peaks = {}
            for n, text in enumerate(names):
                if text[:2] not in SIDES:
                    continue
                page_.sector.setCurrentIndex(n)
                settle()
                for row in range(page_.table.rowCount()):
                    if page_.table.item(row, 0).text().lower().startswith('body'):
                        peaks[text[:2]] = page_.table.item(row, 1).text(), page_.table.item(row, 2).text()
            right = {key: value for key, value in peaks.items() if value[0] not in ('none', '\u2013') and float(value[0].replace(MINUS, '-')) > 0}
            say(list(right) == [side] and abs(float(right[side][1]) - bright_at) < .01 if right else False,
                f'+y at azimuth {north}, bright toward {side} at {bright_at:g}: peak and azimuth by side {peaks}')
            if north == 90 and side == '+x':
                space.view_tabs.setCurrentWidget(page_) if hasattr(space, 'view_tabs') else None
                window.grab().save(str(pictures / 'results.png'))


def words_():
    from GRIM_Backend.assembly import line_points
    worth = line_points._WORTH_A_WORD
    rng, faults = np.random.default_rng(5), 0
    for _ in range(4000):
        direction = rng.normal(size=3) * rng.choice([0., .02, 1.], size=3)
        if not np.linalg.norm(direction):
            continue
        direction /= np.linalg.norm(direction)
        order = sorted(range(3), key=lambda n: -abs(direction[n]))
        want = [('+' if direction[n] > 0 else MINUS) + 'xyz'[n] for n in order if abs(direction[n]) > worth]
        found = re.split(r', | and ', line_points.direction_words(direction))
        faults += found != want
    say(not faults, f'words for 4,000 directions, those of less than {worth:g} left out: {faults} differ; for example {line_points.direction_words(np.array([.7, 0., -.7]))!r}')


def texts_():
    vehicle()
    seen = set()
    for kind in 'latch', 'joint', 'inlet', 'body':
        try:
            panel.show_part(*named(kind))
        except StopIteration:
            continue
        settle()
        for widget in [space, *space.findChildren(QWidget), panel, *panel.findChildren(QWidget)]:
            texts = [widget.toolTip(), widget.whatsThis(), widget.accessibleName()]
            if isinstance(widget, (QLabel, QAbstractButton)):
                texts.append(widget.text())
            if isinstance(widget, QLineEdit):
                texts.append(widget.placeholderText())
            if isinstance(widget, QComboBox):
                texts += [widget.itemText(n) for n in range(widget.count())]
            if isinstance(widget, QTableWidget):
                texts += [item.text() + ' | ' + item.toolTip() for n in range(widget.columnCount()) if (item := widget.horizontalHeaderItem(n))]
                texts += [item.text() + ' | ' + item.toolTip() for n in range(widget.columnCount()) for m in range(widget.rowCount()) if (item := widget.item(m, n))]
            seen.update(texts)
        for action in panel.findChildren(QAction) + space.findChildren(QAction):
            seen.update([action.text(), action.toolTip()])
    print(f'  {len(seen)} different texts', flush=True)
    for text in sorted(seen):
        for word in re.findall(r'\b(nose|tail|left|right|starboard|port|front|rear|aft|forward)\b', text, re.IGNORECASE):
            place = text.lower().index(word.lower())
            print(f'  {word!r}: ...{text[max(0, place - 60):place + 60]!r}', flush=True)


for part in mine_146:
    print('==', part, flush=True)
    with p.step(part):
        dict(camera=camera_, sectors=sectors_, words=words_, texts=texts_)[part]()
for problem in p.problems:
    say(False, f"{problem['where']}: {problem['error']}\n{problem.get('trace', '')}")
print(bad, 'WRONG', flush=True)
from probe_kit import leave
panel._recipe_dirty = False
leave(0)
