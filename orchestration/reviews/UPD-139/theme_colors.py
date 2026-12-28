"""UPD-139: the colors of the Assembly tab in every theme, on a rocket with every kind of part, in the real window.

    PYTHONPATH=orchestration/checks python theme_colors.py CHECKOUT OUT FILES [PICTURES]        START="Windows Classic" starts GRIM in that theme

FILES is a folder that UPD-123/rocket_files.py has written.

arrows   what Display draws at the parts, and the marks at a chosen line: contrast to the background, and whether these colors are really seen
key      the line above the 3-D view: its words can be read, and its arrows have the colors of the arrows in the view
table    the square in the title "Right side of drawing" has the color of the marks at the line
view     changing the theme and going back gives the same picture, and the camera does not move
combine  Combine datasets: how each group is added, and a dataset without data. Nothing counts as changed
build    the vehicle's field is the same whichever theme is on
For each theme a checksum of the 3-D view is printed: it has to be the same if GRIM starts in that theme.
"""
import hashlib
import os
import re
import shutil
import sys
from collections import Counter
from pathlib import Path

files = Path(sys.argv[3]).resolve()
pictures = Path(sys.argv[4]).resolve() if len(sys.argv) > 4 else None
probe = Path(__file__).resolve().parents[2] / 'checks' / 'probes' / 'probe_assembly.py'
source = probe.read_text(encoding='utf-8')
exec(compile(source[:source.index("with p.step('write the parts')")], str(probe), 'exec'))
from PySide6.QtCore import QSettings
from PySide6.QtGui import QColor
from GRIM_Backend.ui.palette import APPLICATION_PALETTE_SETTINGS_KEY, APPLICATION_PALETTES
from matplotlib.colors import to_hex

begin = os.environ.get('START', 'Dark')
saved = QSettings(str(p.work / 'settings.ini'), QSettings.Format.IniFormat)
saved.setValue(APPLICATION_PALETTE_SETTINGS_KEY, begin)
saved.sync()
exec(compile(source[source.index('# --- the Assembly tab'):source.index("with p.step('a vehicle built in the tab')")], str(probe), 'exec'))
for each in files.iterdir():
    if each.is_file():
        shutil.copy(each, p.work / each.name)
bad, THEMES = 0, ('Dark', 'Neutral Dark', 'Colorful', 'Windows Classic')
canvas = space.scene_canvas
from display_strip import old_names         # since UPD-168 Display is a menu
old_names(space)


def say(right, text):
    global bad
    bad += not right
    print('right' if right else 'WRONG', text, flush=True)


def bright(color):
    color = QColor(color)
    linear = [(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (color.redF(), color.greenF(), color.blueF())]
    return .2126 * linear[0] + .7152 * linear[1] + .0722 * linear[2]


def contrast(one, two):
    one, two = sorted((bright(one), bright(two)))
    return (two + .05) / (one + .05)


def scene():
    p.pump()
    canvas.draw()
    return np.asarray(canvas.buffer_rgba())[..., :3].copy()


def near(image, color):
    """How many points of a picture have about this color."""
    wanted = np.array(QColor(color).getRgb()[:3], int)
    return int((np.abs(image.astype(int) - wanted).max(axis=-1) <= 10).sum())


KINDS = {'Normals': 'normals', 'Point +x': 'projected roll +x', 'Line +t': 'path +t', 'Line +b': 'signed +b'}


def arrows():
    """The colors of the arrows in the 3-D view, by their name in the key."""
    found = {}
    for artist in canvas.axes.collections:
        for name, ending in KINDS.items():
            if str(artist.get_label()).endswith(ending):
                found.setdefault(name, set()).update(to_hex(color) for color in np.atleast_2d(artist.get_edgecolor()))
    return found


def marks():
    """The colors of the arrowhead and of the marks on the right side of the chosen line."""
    return [to_hex(color) for artist in canvas._mark_artists if type(artist).__name__ == '_LineDirections' for color in artist._all[2]]


def key():
    """Color, symbol and word of each entry of the key. Before UPD-139 the words stood inside the color."""
    text = space.lbl_legend.text()
    return re.findall(r'color:(#\w{6})">(\W)(?:&nbsp;|\s)*</span>(?:&nbsp;)*([\w +]+)', text) or [
        (color, symbol, word) for color, symbol, word in re.findall(r'color:(#\w{6})">(\W) ([^<]+)</span>', text)]


def behind(widget):
    image = widget.window().grab(widget.rect().translated(widget.mapTo(widget.window(), widget.rect().topLeft()))).toImage()
    return Counter(image.pixelColor(x, y).name() for x in range(image.width()) for y in range(image.height())).most_common(1)[0][0]


def look(theme, how):
    image = scene()
    colors, amounts = np.unique(image.reshape(-1, 3), axis=0, return_counts=True)
    ground = '#%02x%02x%02x' % tuple(colors[amounts.argmax()])
    seen, told = arrows(), {word.strip(): color for color, _symbol, word in key()}
    for name in KINDS:
        color = min(seen.get(name, {'#000000'}))
        amount = near(image, color)
        say(len(seen.get(name, ())) == 1 and amount > 15 and contrast(color, ground) >= 3 and told.get(name) == color,
            f'{theme} {how}, {name}: {color} on {ground}, contrast {contrast(color, ground):.1f}, {amount} points of the picture, in the key {told.get(name)}')
    if (chosen := marks()):
        say(len(chosen) == 2 and min(contrast(color, ground) for color in chosen) >= 3 and chosen[1] == min(seen.get('Line +b', {''})),
            f'{theme} {how}, marks at the chosen line: {chosen}, contrast {[round(contrast(color, ground), 1) for color in chosen]}')
        table = panel.findChildren(type(panel.line_table))[0] if hasattr(panel, 'line_table') else next(
            each for each in panel.findChildren(QTableWidget) if type(each).__name__ == 'LineTable' and each.isVisible())
        square = table.horizontalHeaderItem(3).icon().pixmap(12, 12).toImage().pixelColor(6, 6).name()
        say(square == chosen[1], f'{theme} {how}, square in the title of the line table: {square}')
    else:
        say(False, f'{theme} {how}: no marks at the line')
    label, words = space.lbl_legend, behind(space.lbl_legend)
    ink = label.palette().color(label.foregroundRole()).name()
    picture_of_key = label.grab().toImage()
    drawn = {picture_of_key.pixelColor(x, y).name() for x in range(picture_of_key.width()) for y in range(picture_of_key.height())}
    say(contrast(ink, words) >= 4.5 and ink in drawn and len(key()) == 7, f'{theme} {how}, words of the key: {ink} on {words}, contrast {contrast(ink, words):.1f}: {[word.strip() for _c, _s, word in key()]}')
    low = [(word.strip(), color, round(contrast(color, words), 1)) for color, _symbol, word in key() if contrast(color, words) < 3]
    print(f'      symbols under 3: {low}')
    print(f'      scene {theme}: {hashlib.sha256(image.tobytes()).hexdigest()[:16]}', flush=True)
    return image


def camera():
    axes = canvas.axes
    return tuple(round(float(value), 9) for value in (axes.elev, axes.azim, axes.roll, *axes.get_xlim3d(), *axes.get_ylim3d(), *axes.get_zlim3d()))


def ask(kind, dialog_name, response, csv=None):
    def answer(dialog):
        dialog.pickers['response'].set_path(str(p.work / response))
        dialog.pickers['response'].editing_finished.emit()
        if csv:
            dialog.csv.set_path(str(p.work / csv))
            dialog.csv.editing_finished.emit()
        dialog.accept()
        return dialog.result()

    p.on_dialog[dialog_name] = answer
    panel.add_part_actions[kind].trigger()
    settle()


from PySide6.QtWidgets import QTableWidget
window.resize(1500, 900)
with p.step('the rocket'):
    say(window.application_palette_name == begin, f'GRIM starts in {window.application_palette_name}')
    panel.clear_all()
    settle()
    browse(panel.base_picker, 'rocket.grim')
    if not panel.surface_picker.path():
        browse(panel.surface_picker, 'rocket.stl')
    choose(panel.surface_units, 'inches')
    choose(panel.coordinate_units, 'inches')
    ask('piece', 'SolidDialog', 'inlet.grim')
    ask('piece', 'SolidDialog', 'latch.grim', 'latches.csv')
    ask('line', 'LineDialog', 'joint.grim', 'joint.csv')
    space.btn_display_options.setChecked(True)
    space.chk_orientation_frames.setChecked(True)
    space.sld_orientation_scale.setValue(200)
    space.cmb_camera_preset.setCurrentIndex(max(0, space.cmb_camera_preset.findText('Isometric')))
    line = next(part for part in panel.vehicle_parts() if part.kind == 'line')
    panel.show_part(line.kind, line.name)
    settle()
    first = look(begin, 'at the start')
    if pictures:
        pictures.mkdir(parents=True, exist_ok=True)
        window.grab().save(str(pictures / f'started in {begin}.png'))

with p.step('themes'):
    place, chosen = camera(), (panel.parts_table.currentRow(), panel.next_step_label.text())
    scenes = {}
    for theme in (*THEMES, *THEMES[::-1], begin):
        window._apply_application_palette(theme, persist=False)
        settle()
        image = look(theme, 'changed')
        say(np.array_equal(image, scenes.setdefault(theme, image)), f'{theme}: each time the same picture')
        say(camera() == place and (panel.parts_table.currentRow(), panel.next_step_label.text()) == chosen, f'{theme}: the camera, the chosen part and the next step are the same')
        if pictures:
            window.grab().save(str(pictures / f'{theme}.png'))
    same = np.array_equal(image, scenes[begin])
    say(same, f'there and back: the same picture of {begin}')
    apart = np.abs(image.astype(int) - first).max(axis=-1) > 0
    print(f'      {apart.sum()} points differ from the picture at the start: a change of theme draws the marks at the line again, so they lie over its arrows (as in main)')
    space.chk_orientation_frames.setChecked(False)
    hidden = scene()
    say(not arrows(), 'Display without arrows: none are left')
    for theme in THEMES[::-1]:
        window._apply_application_palette(theme, persist=False)
        settle()
        say(not arrows(), f'{theme}: still none')
    space.chk_orientation_frames.setChecked(True)
    look(THEMES[0], 'arrows shown again')

with p.step('builds'):
    results = []
    for theme in 'Windows Classic', 'Dark':
        window._apply_application_palette(theme, persist=False)
        results.append(build(f'in_{theme.split()[0]}.grim'))
    say(np.array_equal(*results), f'the same field from both themes, {results[0].shape}')

with p.step('Combine datasets'):
    from PySide6.QtWidgets import QTreeWidget
    from GRIM_Backend.assembly import tree as module
    space.btn_preview_layers.click()
    settle()
    host = space.assembly_tree_panel
    tree, changes = host.tree, []
    grid = RcsGrid.load(str(p.work / 'rocket.grim'))
    root = tree.topLevelItem(0)
    if root is None:
        host._add_branch()
        root = tree.topLevelItem(0)
    groups = []
    for name, mode in ('field', module._MODE_COH), ('power', module._MODE_INCOH), ('auto', module._MODE_AUTO):
        branch = tree._make_node(name, module._TYPE_BRANCH) if 'node_type' in tree._make_node.__code__.co_varnames[:3] else tree._make_node(module._TYPE_BRANCH, name)
        root.addChild(branch)
        branch.addChild(tree._make_leaf(f'{name}, rocket', grid))
        module._set_node_mode(branch, mode)
        groups.append(branch)
    lost = tree._make_leaf('without data')
    groups[0].addChild(lost)
    tree.expandAll()
    groups[1].setExpanded(False)
    tree.setCurrentItem(groups[2])
    settle()
    host._set_dirty(False)
    tree.itemChanged.connect(lambda *what: changes.append(what))
    tree.content_changed.connect(lambda *what: changes.append('content'))
    tree.visibility_changed.connect(lambda *what: changes.append('shown'))
    state = lambda: (repr(module._item_to_save_snapshot(root))[:20000], [each.isExpanded() for each in groups], tree.currentItem() is groups[2], host.is_dirty(),
                     [module._item_preview_visible(each) for each in (*groups, lost)], [each.toolTip(1) for each in groups], lost.toolTip(0))
    before = state()
    for theme in (*THEMES, *THEMES[::-1]):
        window._apply_application_palette(theme, persist=False)
        settle()
        p.pump()
        tree.setCurrentItem(None)
        image = tree.viewport().grab().toImage()
        for item, column in (*((each, 1) for each in groups), (lost, 0)):
            rect = tree.visualRect(tree.indexFromItem(item, column)).intersected(tree.viewport().rect())
            seen = Counter(image.pixelColor(x, y).name() for x in range(rect.left(), rect.right()) for y in range(rect.top(), rect.bottom()))
            ground, ink = seen.most_common(1)[0][0], item.foreground(column).color().name()
            say(contrast(ink, ground) >= 4.5 and ink in seen, f'{theme}, {item.text(column)!r}: {ink} on {ground}, contrast {contrast(ink, ground):.1f}')
        plain = [each.child(0).foreground(0).style() == Qt.NoBrush for each in groups]
        tree.setCurrentItem(groups[2])
        say(all(plain) and state() == before and not changes, f'{theme}: datasets with data have the usual color, nothing counts as changed: {plain}, {len(changes)} changes')
        if pictures:
            tree.window().grab().save(str(pictures / f'Combine datasets {theme}.png'))

for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'], str(problem.get('trace', ''))[-900:])
print('dialogs:', [str(each)[:200] for each in p.dialogs[-6:]])
print(f'{bad} WRONG', flush=True)
from probe_kit import leave
leave(1 if bad or p.problems else 0)
