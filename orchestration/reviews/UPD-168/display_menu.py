"""UPD-168 in the real window: Display of the Assembly tab as a menu, a readable skin distance, and no sentence under Results.

    PYTHONPATH=orchestration/checks python display_menu.py CHECKOUT OUT FILES [PART ...]        SEED=…  PICTURES=folder  START=theme

FILES is a folder that UPD-123/rocket_files.py has written.

entries    what the menu holds, what is checked at the start, and that nothing of the old strip is left
hand       the menu opened with the mouse and with the keyboard, a choice in each submenu, closed again with Esc and by a click beside it
themes     the open menu in each theme: words and check marks can be seen; pictures
camera     each view after the vehicle was turned by hand, the same view twice, a zoomed view, and with the vehicle drawn anew
body       Solid, Solid + edges and Wireframe: kept when the vehicle is drawn anew, for New vehicle, for a saved vehicle, and with the eye of the body closed
drag       a body of more than 4,000 facets dragged as a wireframe and as a solid: fewer facets while it is dragged, all of them afterward
arrows     on and off, with and without parts, for a part that comes later, with a hidden part, and what they cost
units      the axes follow the units of the points until some are chosen; what is drawn stays the same but for its numbers
skin       the skin distance: what is shown, what is kept, typed values, and what Return does to a value that was not touched
results    the line under Results: empty for a result, and the texts that still have to come
same       the pictures that the version before draws, too (a number for each, to compare two versions)
random=N   N random choices in the menu between changes of the vehicle; after each the menu, the view and the vehicle have to fit
low        the menu opened in small windows and at the edge of the screen: all of it is on the screen
"""
import hashlib
import os
import sys
from pathlib import Path

mine_168 = sys.argv[4:] or ['entries', 'hand', 'camera', 'body', 'drag', 'arrows', 'units', 'skin', 'results', 'random=100']
sys.argv[4:] = ['none']
HERE_168 = Path(__file__).resolve().parent
__file__ = str(HERE_168.parent / 'UPD-160' / 'less_text.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nfor part_160 in mine_160:')[0], __file__, 'exec'), globals())
from PySide6.QtCore import QTimer
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QComboBox, QMenu, QSlider
from display_strip import submenu
from matplotlib.colors import to_hex

MENU = space.btn_display_options.menu() is not None      # the version with a menu
view_168, THEMES_168 = space.scene_canvas, ('Dark', 'Neutral Dark', 'Colorful', 'Windows Classic')
print('the version with a Display menu' if MENU else 'the version with a Display strip')
if os.environ.get('START'):
    window._apply_application_palette(os.environ['START'], persist=False); settle()


def surface():
    return space.scene_model.group('feature-assembly/body')


def axes_look():
    axes = view_168.axes
    return round(float(axes.elev), 6), round(float(axes.azim), 6), round(float(axes.roll), 6)


def limits():
    axes = view_168.axes
    return tuple(round(float(each), 9) for each in (*axes.get_xlim3d(), *axes.get_ylim3d(), *axes.get_zlim3d()))


def dots():
    """The 3-D view as numbers."""
    view_168.draw()
    p.pump()
    return np.asarray(view_168.buffer_rgba())[..., :3].copy()


def checked(group):
    return [action.data() for action in group.actions() if action.isChecked()]


def pick_in(title, text):
    """A choice of the menu, by its text."""
    next(action for action in submenu(space, title).actions() if action.text().startswith(text)).trigger()
    settle()


def mouse_168(kind, x, y, button=Qt.MouseButton.LeftButton, held=None):
    spot = QPointF(x, y)
    held = button if held is None else held
    QApplication.sendEvent(view_168, QMouseEvent(kind, spot, view_168.mapToGlobal(spot), button if kind != QEvent.Type.MouseMove else Qt.MouseButton.NoButton,
                                                 held if kind != QEvent.Type.MouseButtonRelease else Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier))


def turned_by_hand(dx=60, dy=35, during=None):
    middle = view_168.rect().center()
    x, y = middle.x(), middle.y()
    mouse_168(QEvent.Type.MouseButtonPress, x, y)
    for step in range(1, 5):
        mouse_168(QEvent.Type.MouseMove, x + dx * step / 4, y + dy * step / 4)
        p.pump()
    found = during() if during else None
    mouse_168(QEvent.Type.MouseButtonRelease, x + dx, y + dy)
    p.pump(lambda: view_168._skin.smooth if hasattr(view_168._skin, 'smooth') else True, 5, 'the view after a drag')
    settle()
    return found


def with_menu(do, how='mouse'):
    """Open Display as a user does. While it is open the program waits in it, so what follows runs from a timer."""
    told_, failed = [], []

    def act():
        menu = QApplication.activePopupWidget()
        try:
            told_.append(do(menu))
        except Exception as problem:                    # nothing may keep the menu open
            failed.append(problem)
        while QApplication.activePopupWidget() is not None:
            QApplication.activePopupWidget().close()

    QTimer.singleShot(150, act)
    button = space.btn_display_options
    if how == 'mouse':
        QTest.mouseClick(button, Qt.MouseButton.LeftButton)
    else:
        button.setFocus(Qt.FocusReason.TabFocusReason)
        QTest.keyClick(button, Qt.Key.Key_Space)
    p.pump(lambda: bool(told_ or failed), 10, 'the menu')
    settle()
    if failed:
        raise failed[0]
    return told_[0]


def open_sub(menu, title):
    """The mouse over an entry with a submenu: it opens by itself."""
    action = next(each for each in menu.actions() if each.text() == title)
    box = menu.actionGeometry(action)
    QTest.mouseMove(menu, box.center())
    menu.setActiveAction(action)
    sub = action.menu()
    until = time.monotonic() + 3
    while not sub.isVisible() and time.monotonic() < until:
        QApplication.processEvents(); time.sleep(.01)
    return sub


# ---- the parts --------------------------------------------------------------

def entries_():
    if not MENU:
        return
    menu = space.btn_display_options.menu()
    say([action.text() for action in menu.actions()] == ['Camera', 'Units', 'Body', 'Arrows'], f'the menu: {[action.text() for action in menu.actions()]}')
    for title in ('Camera', 'Units', 'Body'):
        print(f'      {title}:', [(action.text(), 'checked' if action.isChecked() else 'checkable' if action.isCheckable() else '') for action in submenu(space, title).actions()])
    say(checked(space.unit_choices) == ['Inches'] and checked(space.body_choices) == ['Solid'] and not space.act_arrows.isChecked(), 'at the start: inches, solid, no arrows')
    say(space.btn_display_options.isEnabled() and not space.btn_display_options.isCheckable(), f'the button {space.btn_display_options.text()!r} can be pressed without a vehicle, tooltip {space.btn_display_options.toolTip()!r}')
    # Without a vehicle every entry does no harm
    panel.clear_all(); settle()
    for title in ('Camera', 'Units', 'Body'):
        for action in submenu(space, title).actions():
            action.trigger(); settle()
    space.act_arrows.trigger(); space.act_arrows.trigger(); settle()
    say(checked(space.unit_choices) == ['Meters'] and checked(space.body_choices) == ['Wireframe'], 'every entry pressed without a vehicle')
    pick_in('Units', 'Inches'); pick_in('Body', 'Solid'); pick_in('Camera', 'Isometric')
    # (findChildren(QWidget) here would take the actions of Matplotlib's toolbars apart, a fault of PySide6)
    left = [(kind.__name__, each.currentText() if kind is QComboBox else each.value()) for kind in (QSlider, QComboBox)
            for each in space.scene_canvas.parent().findChildren(kind) if each.isVisible()]
    say(not left, f'controls beside the 3-D view that can be seen: {left}')
    names_ = [name for name in ('cmb_triangle_detail', 'lbl_legend', 'lbl_body_detail', 'display_options', 'btn_preview_layers') if hasattr(space, name)]
    print('      names that are left:', names_)


def hand_():
    example_vehicle()

    def camera(menu):
        sub = open_sub(menu, 'Camera')
        action = next(each for each in sub.actions() if each.text().startswith('From +z'))
        QTest.mouseClick(sub, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, sub.actionGeometry(action).center())
        return QApplication.activePopupWidget() is None

    view_168.axes.view_init(elev=11, azim=22); settle()
    say(with_menu(camera) and axes_look()[:2] == (90., -90.), f'mouse: Display, Camera, From +z: the view is {axes_look()}, and the menu closed by itself')

    def body(menu):
        sub = open_sub(menu, 'Body')
        action = next(each for each in sub.actions() if each.text() == 'Wireframe')
        QTest.mouseClick(sub, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, sub.actionGeometry(action).center())

    with_menu(body)
    say(surface().style['render_mode'] == 'Wireframe' and checked(space.body_choices) == ['Wireframe'], f'mouse: Body, Wireframe: {surface().style["render_mode"]}, checked {checked(space.body_choices)}')

    def arrows(menu):
        action = space.act_arrows
        QTest.mouseClick(menu, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, menu.actionGeometry(action).center())

    with_menu(arrows)
    say(space.act_arrows.isChecked() and view_168._orientation_vectors_visible, 'mouse: Arrows on')

    # The keyboard: Space opens the menu, the arrows go through it, Return chooses, Esc leaves it
    def keys(*presses):
        def go(menu):
            for key in presses:
                on = QApplication.activePopupWidget()
                if on is None:
                    return 'closed too early'
                QTest.keyClick(on, key); QApplication.processEvents()
            return QApplication.activePopupWidget() is None
        return go

    K = Qt.Key
    closed = with_menu(keys(K.Key_Down, K.Key_Down, K.Key_Right, K.Key_Down, K.Key_Return), 'keys')
    print('      Space, Down, Down, Right, Down, Return:', closed, checked(space.unit_choices), view_168.axes.get_xlabel())
    say(closed is True and checked(space.unit_choices) == ['Feet'] and view_168.axes.get_xlabel() == 'x (ft)', 'keyboard: Display, Units, Feet')
    before = axes_look(), limits(), checked(space.unit_choices), checked(space.body_choices), space.act_arrows.isChecked()
    with_menu(keys(K.Key_Down, K.Key_Right, K.Key_Down, K.Key_Escape, K.Key_Escape), 'keys')
    after = axes_look(), limits(), checked(space.unit_choices), checked(space.body_choices), space.act_arrows.isChecked()
    say(before == after and QApplication.activePopupWidget() is None, 'keyboard: Esc leaves the menu, and nothing changed')
    at = QApplication.focusWidget()
    print('      without a screen the keyboard is at', type(at).__name__, repr(getattr(at, 'text', lambda: '')()) if not isinstance(at, QMenu) else 'the menu, closed' if not at.isVisible() else 'the open menu')

    # A click beside the menu closes it and does nothing else
    parts = panel._selected_part
    with_menu(lambda menu: QTest.mouseClick(menu, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(-60, 40)))
    say(QApplication.activePopupWidget() is None and panel._selected_part == parts, 'a click beside the menu closes it')
    # While something runs the menu still works
    panel.advanced_section.header.setChecked(True); p.pump()
    panel.preview_button.click(); p.pump()
    running = panel.job_is_running()
    pick_quietly('Body', 'Solid')
    say(surface().style['render_mode'] == 'Solid', f'Body, Solid while a check is running ({running})')
    wait_160()
    say(panel._validated_plan_current and surface().style['render_mode'] == 'Solid', f'and after the check: {panel.next_step_label.text()!r}')
    space.act_arrows.setChecked(False); pick_in('Units', 'Inches')


def pick_quietly(title, text):
    """A choice of the menu while something runs: without waiting for the panel."""
    next(action for action in submenu(space, title).actions() if action.text().startswith(text)).trigger()
    p.pump()


def light(color):
    parts_ = [value / 255 for value in color]
    parts_ = [value / 12.92 if value <= .04045 else ((value + .055) / 1.055) ** 2.4 for value in parts_]
    return .2126 * parts_[0] + .7152 * parts_[1] + .0722 * parts_[2]


def contrast_168(one_, two_):
    low_, high_ = sorted((light(one_), light(two_)))
    return (high_ + .05) / (low_ + .05)


def seen_in(menu, action):
    """The strongest contrast in the words of an entry, and in the place of its check mark."""
    image = menu.grab().toImage()
    scale = image.width() / menu.width()
    box = menu.actionGeometry(action)
    colors = np.array([[image.pixelColor(x, y).getRgb()[:3] for x in range(int(box.left() * scale), int(box.right() * scale) + 1)] for y in range(int(box.top() * scale) + 1, int(box.bottom() * scale))])
    flat = colors.reshape(-1, 3)
    values, amounts = np.unique(flat, axis=0, return_counts=True)
    ground = values[amounts.argmax()]
    different = np.array([[contrast_168(each, ground) for each in row] for row in colors])
    strong = np.where(different.max(axis=0) > 1.6)[0]
    if not len(strong):
        return tuple(int(v) for v in ground), 0., 0.
    # words begin after the widest gap that follows the place of the mark
    metrics = menu.fontMetrics().horizontalAdvance(action.text()) * scale
    right = int(strong[-1])
    if action.menu() is not None:                       # the arrow of a submenu stands at the far right
        gaps = np.where(np.diff(strong) > 6 * scale)[0]
        right = int(strong[gaps[-1]]) if len(gaps) else right
    start = max(0, int(right - metrics - 3 * scale))
    return tuple(int(v) for v in ground), round(float(different[:, start:].max()), 1), round(float(different[:, :max(1, start - 1)].max()), 1)


def themes_():
    example_vehicle()
    space.act_arrows.setChecked(True)
    if not Path(os.environ.get('PICTURES', '')).name:
        print('      no PICTURES'); return
    folder = Path(os.environ['PICTURES']); folder.mkdir(parents=True, exist_ok=True)
    for theme in THEMES_168:
        window._apply_application_palette(theme, persist=False); settle()

        def look(menu):
            found = {}
            for action in menu.actions():
                found[action.text()] = seen_in(menu, action)
            menu.grab().save(str(folder / f'menu_{theme.replace(" ", "_")}.png'))
            for title in ('Camera', 'Units', 'Body'):
                sub = open_sub(menu, title)
                sub.grab().save(str(folder / f'menu_{theme.replace(" ", "_")}_{title}.png'))
                for action in sub.actions():
                    found[f'{title}/{action.text()}'] = seen_in(sub, action)
            window.grab().save(str(folder / f'window_{theme.replace(" ", "_")}.png'))
            return found

        found = with_menu(look)
        low_words = {name: each for name, each in found.items() if each[1] < 4.5}
        marks_ = {name: each[2] for name, each in found.items()}
        on = {'Arrows', 'Units/Inches (in)', 'Body/Solid'}
        off = {name for name in marks_ if '/' in name and not name.startswith('Camera') and name not in on}
        say(not low_words, f'{theme}: every word can be read; the faintest is {min(found.items(), key=lambda each: each[1][1])}')
        say(all(marks_[name] >= 3 for name in on), f'{theme}: check marks that are on: { {name: marks_[name] for name in sorted(on)} }, off: { {name: marks_[name] for name in sorted(off)} }')
    window._apply_application_palette(os.environ.get('START', 'Dark'), persist=False); settle()
    space.act_arrows.setChecked(False)


def camera_():
    example_vehicle()
    fitted = limits()
    for name, look in (('Isometric', (24., -58.)), ('From +y', (0., 90.)), ('From +x', (0., 0.)), ('From +z', (90., -90.)), ('From +z', (90., -90.)), ('Isometric', (24., -58.))):
        for hand in (False, True):
            if hand:
                turned_by_hand()
                say(axes_look()[:2] != look, f'turned by hand: {axes_look()}')
            pick_in('Camera', name)
            say(axes_look()[:2] == look and limits() == fitted, f'{name}{" after the vehicle was turned by hand" if hand else ""}: {axes_look()}, the limits are {"the same" if limits() == fitted else "others"}')
    # a view that was zoomed stays zoomed, and Fit shows everything again
    view_168.zoom(3) if hasattr(view_168, 'zoom') else None
    axes = view_168.axes
    for name in ('x', 'y', 'z'):
        low_, high_ = getattr(axes, f'get_{name}lim3d')()
        getattr(axes, f'set_{name}lim3d')(low_ + .2 * (high_ - low_), high_ - .2 * (high_ - low_))
    zoomed = limits()
    pick_in('Camera', 'From +x')
    say(limits() == zoomed, 'a view that was zoomed stays zoomed')
    browse(panel.surface_picker, 'the example/rocket.stl') if (D / 'the example/rocket.stl').is_file() else None
    settle()
    say(axes_look()[:2] == (0., 0.), f'the vehicle drawn anew: the view stays, {axes_look()}')
    click(space.btn_fit_visible); settle()
    print('      after Fit:', axes_look(), limits() == fitted)
    pick_in('Camera', 'Isometric')


def body_():
    place = example_vehicle()
    kept = D / 'drawn.assembly.json'
    shown = {}
    for mode in ('Solid', 'Solid + edges', 'Wireframe', 'Solid'):
        pick_in('Body', mode)
        shown.setdefault(mode, dots())
        say(surface().style['render_mode'] == mode and surface().style['alpha'] == 1. and checked(space.body_choices) == [mode], f'{mode}: {surface().style["render_mode"]}, opacity {surface().style["alpha"]}')
        picture(f'body_{mode.replace(" ", "_").replace("+", "and")}')
    say(np.array_equal(shown['Solid'], dots()), 'Solid again: the same picture as at first')
    say(len({hashlib.sha256(each.tobytes()).hexdigest() for each in shown.values()}) == 3, 'the three are different pictures')
    for mode in ('Wireframe', 'Solid + edges'):
        pick_in('Body', mode)
        for name, change in (('the mesh in other units', lambda: (choose(panel.surface_units, 'feet'), choose(panel.surface_units, 'inches'))),
                             ('a part that is not used, and used again', lambda: (use_('Fastener', False), use_('Fastener', True))),
                             ('another theme', lambda: (window._apply_application_palette('Windows Classic', persist=False), window._apply_application_palette('Dark', persist=False))),
                             ('the eye of the body closed and opened', lambda: (eye_('body'), eye_('body'))),
                             ('a check', check_160)):
            change(); settle()
            say(surface().style['render_mode'] == mode, f'{mode}, then {name}: {surface().style["render_mode"]}')
        eye_('body')
        pick_in('Body', 'Solid'); pick_in('Body', mode)
        eye_('body')
        say(surface().visible and surface().style['render_mode'] == mode, f'{mode} chosen while the body is hidden: {surface().style["render_mode"]} once it is shown')
        panel.save_recipe_path(kept)
        text = kept.read_text(encoding='utf-8')
        say('ireframe' not in text and 'render' not in text, 'a saved vehicle holds nothing of it')
        panel._recipe_dirty = False
        panel.clear_all(); settle()
        say('feature-assembly/body' not in space.scene_model.group_ids and checked(space.body_choices) == [mode], f'New vehicle: {checked(space.body_choices)} stays chosen')
        panel.load_recipe_path(kept); settle()
        say(surface().style['render_mode'] == mode, f'the vehicle opened again: {surface().style["render_mode"]}')
    pick_in('Body', 'Solid')
    dirty = panel._recipe_dirty
    say(not dirty, f'a choice under Display does not count as a change of the vehicle: {dirty}')
    checked_before = panel._validated_plan_current
    check_160()
    now = panel.next_step_label.text(), panel._validated_plan_current
    for title, text_ in (('Body', 'Wireframe'), ('Units', 'Feet'), ('Camera', 'From +y')):
        pick_in(title, text_)
    space.act_arrows.trigger(); settle()
    say((panel.next_step_label.text(), panel._validated_plan_current) == now and view_168.preview_stage == 'validated', f'and does not drop a check: {panel.next_step_label.text()!r}, {view_168.preview_stage!r}')
    space.act_arrows.trigger(); pick_in('Body', 'Solid'); pick_in('Units', 'Inches'); pick_in('Camera', 'Isometric')


def use_(name, on):
    """The check box of a part in the list."""
    for row in range(panel.parts_table.rowCount()):
        item = panel.parts_table.item(row, 1)
        if item is not None and item.text().startswith(name):
            panel.parts_table.item(row, 0).setCheckState(Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)
    wait_160()


def eye_(kind, name=''):
    """The eye of a part in the list."""
    keys_ = [part.key for part in panel.vehicle_parts()]
    row = next(at for at, key in enumerate(keys_) if key[0] == kind and (not name or key[1] == name))
    panel.parts_table.cellWidget(row, 5).click()
    settle()


def drag_():
    """A mesh with many facets."""
    from GRIM_Backend.assembly import workspace as module_
    n = 90
    around, along = np.linspace(0, 2 * np.pi, 2 * n, endpoint=False), np.linspace(-20, 20, n)
    rounds = np.array([[(3 * np.cos(a), y, 3 * np.sin(a)) for a in around] for y in along])
    faces = []
    for i in range(n - 1):
        a, b = rounds[i], rounds[i + 1]
        c, d = np.roll(a, -1, axis=0), np.roll(b, -1, axis=0)
        faces += [np.stack([a, c, b], axis=1), np.stack([c, d, b], axis=1)]
    for ring, sign in ((rounds[0], 1), (rounds[-1], -1)):
        middle = np.broadcast_to(ring.mean(axis=0), ring.shape)
        faces.append(np.stack([middle, np.roll(ring, -1, axis=0), ring][::sign], axis=1))
    stl('fine.stl', np.concatenate(faces).astype(float))
    example_vehicle()
    browse(panel.surface_picker, 'fine.stl'); settle()
    choose(panel.surface_units, 'inches'); settle()
    whole = surface().display_count
    print(f'      {surface().source_count} facets in the file, {whole} drawn')
    for mode in ('Solid', 'Wireframe', 'Solid + edges'):
        pick_in('Body', mode)
        before = dots()
        look = axes_look()
        during = turned_by_hand(during=lambda: (surface().display_count, view_168._lod_artist.get_visible(), axes_look()))
        if MENU:
            wanted = whole if mode == 'Solid' else module_.DRAG_TRIANGLES
            say(during[0] <= max(wanted, 1) and (mode == 'Solid') == (during[0] == whole) and during[1] == (mode != 'Solid'), f'{mode}: {during[0]} facets while it is dragged, sign {during[1]}')
        say(surface().display_count == whole and axes_look() != look and not view_168._lod_artist.get_visible(), f'{mode}: {surface().display_count} afterward, the view was turned to {axes_look()}')
        pick_in('Camera', 'Isometric')
        say(np.array_equal(dots(), before) or axes_look() != look, f'{mode}: turned back, the same picture as before the drag')
    # A mode chosen between two drags, and a choice while the button is down
    pick_in('Body', 'Wireframe')
    middle = view_168.rect().center()
    mouse_168(QEvent.Type.MouseButtonPress, middle.x(), middle.y())
    mouse_168(QEvent.Type.MouseMove, middle.x() + 20, middle.y() + 10); p.pump()
    pick_quietly('Body', 'Solid'); pick_quietly('Units', 'Feet')
    mouse_168(QEvent.Type.MouseButtonRelease, middle.x() + 20, middle.y() + 10); settle()
    say(surface().display_count == whole and surface().style['render_mode'] == 'Solid', f'Solid chosen during a drag of a wireframe: {surface().display_count} facets, {surface().style["render_mode"]}')
    pick_in('Units', 'Inches'); pick_in('Camera', 'Isometric')


def artists_of(name):
    """How many things are drawn for a part: itself, and its arrows."""
    drawn = view_168._artists.get(name, ())
    return len(drawn) if isinstance(drawn, (list, tuple)) else 1


def arrows_():
    place = example_files()
    panel.clear_all(); settle()
    space.act_arrows.setChecked(True); settle()
    quiet_154(drop, [f'the example/{name}' for name in EXAMPLE[:2]])
    choose(panel.surface_units, 'inches'); choose(panel.coordinate_units, 'inches'); settle()
    body_only = dots()
    space.act_arrows.trigger(); settle()
    say(np.array_equal(body_only, dots()), 'a body without parts looks the same with Arrows')
    space.act_arrows.trigger(); settle()
    quiet_154(drop, [f'the example/{name}' for name in EXAMPLE[2:]]); settle()
    groups = [name for name in space.scene_model.group_ids if '/points/' in name or '/lines/' in name]
    with_ = {name: artists_of(name) for name in groups}
    picture('arrows_on')
    seen = dots()
    space.act_arrows.trigger(); settle()
    without_ = {name: artists_of(name) for name in groups}
    say(len(groups) == 2 and all(with_[name] > without_[name] == 1 for name in groups), f'parts that were added while Arrows was on have theirs: {with_}, off: {without_}')
    say((seen != dots()).any(axis=-1).sum() > 100, f'{(seen != dots()).any(axis=-1).sum()} points of the picture are arrows')
    space.act_arrows.trigger(); settle()
    # The marks at the line are drawn before or after its arrows, as before this update: a few points of the picture differ
    apart = lambda: int((seen != dots()).any(axis=-1).sum())
    say(apart() < 700, f'on again: {apart()} points of the picture differ')
    kind, name = next(part.key for part in panel.vehicle_parts() if part.kind == 'point')
    eye_(kind, name)
    hidden = dots()
    eye_(kind, name)
    say((hidden != dots()).any(axis=-1).sum() > 50 and apart() < 700, f'the eye of a part takes its arrows, too, and brings them back: {apart()} points differ')
    for theme in THEMES_168:
        window._apply_application_palette(theme, persist=False); settle()
        say(all(artists_of(each) == with_[each] for each in groups), f'{theme}: the arrows are there')
    window._apply_application_palette('Dark', persist=False); settle()
    say(apart() < 700, f'there and back through the themes: {apart()} points differ')
    panel._recipe_dirty = False
    panel.clear_all(); settle()
    say(space.act_arrows.isChecked(), 'New vehicle keeps Arrows on')
    space.act_arrows.setChecked(False); settle()


def units_():
    space._display_units_chosen = False
    names_ = {'inches': ('Inches', 'in'), 'feet': ('Feet', 'ft'), 'millimeters': ('Millimeters', 'mm'), 'meters': ('Meters', 'm')}
    example_vehicle()
    offered = [panel.coordinate_units.itemData(at) for at in range(panel.coordinate_units.count())]
    print('      units offered for the points:', offered)
    for unit in [each for each in offered if each in names_] + ['inches']:
        choose(panel.coordinate_units, unit); settle()
        name, short_ = names_[unit]
        say(view_168.display_units == name and checked(space.unit_choices) == [name] and view_168.axes.get_ylabel() == f'y ({short_})', f'points in {unit}: the axes say {view_168.axes.get_ylabel()!r}, checked {checked(space.unit_choices)}')
    # What is drawn stays where it is; only the numbers at the axes change
    look = axes_look(), limits()
    ticks = {}
    for unit, scale in (('Inches', 1 / .0254), ('Feet', 1 / .3048), ('Millimeters', 1000.), ('Meters', 1.)):
        pick_in('Units', unit)
        view_168.draw()
        ticks[unit] = [label.get_text() for label in view_168.axes.get_yticklabels()]
        places = view_168.axes.get_yticks()
        inside = [(place, text) for place, text in zip(places, ticks[unit]) if text]
        right = all(abs(float(text.replace('\u2212', '-')) - place * scale) <= 1e-5 * max(1., abs(place * scale)) for place, text in inside)
        say((axes_look(), limits()) == look and right and len(inside) > 1, f'{unit}: {ticks[unit]}')
    choose(panel.coordinate_units, 'meters'); choose(panel.coordinate_units, 'inches')
    say(checked(space.unit_choices) == ['Meters'], f'units that were chosen stay when those of the points change: {checked(space.unit_choices)}')
    panel._recipe_dirty = False
    panel.clear_all(); settle()
    example_vehicle()
    print('      after New vehicle:', checked(space.unit_choices), view_168.display_units)
    # What is said under the mouse and beside the cursor is in the same units
    pick_in('Units', 'Inches')


def skin_():
    example_vehicle()
    panel.advanced_section.header.setChecked(True); panel.tolerance_section.header.setChecked(True); p.pump()
    box = panel.skin_tol
    begin = panel.model.values.skin_tol_m
    print(f'      shown {box.text()!r}, value {box.value()!r} in, in the vehicle {begin!r} m, tooltip {box.toolTip()!r}')
    say(box.text() == '0.0394 in', f'the skin distance reads {box.text()!r}')
    check_160()
    checked_ = panel._validated_plan_current, panel.next_step_label.text()
    # Return and Tab in the box, nothing typed
    for name, key in (('Tab', Qt.Key.Key_Tab), ('Return', Qt.Key.Key_Return)):
        box.setFocus(); p.pump()
        QTest.keyClick(box, key); settle()
        same = panel.model.values.skin_tol_m == begin
        text = f'{name} in the box, nothing typed: {box.text()!r}, {panel.model.values.skin_tol_m!r} m, the check is {"still there" if (panel._validated_plan_current, panel.next_step_label.text()) == checked_ else "gone"}'
        say(same, text)
    panel.skin_tol.setValue(begin / .0254); settle()
    for typed, wanted in (('0.02', .02), ('.5', .5), ('1', 1.), ('0', 0.), ('0.00012', .00012), ('0.12345678', .12345678), ('3.937', 3.937), ('10', None)):
        box.setFocus(); box.lineEdit().selectAll()
        QTest.keyClicks(box.lineEdit(), typed); QTest.keyClick(box, Qt.Key.Key_Return); settle()
        got = panel.model.values.skin_tol_m / .0254
        if wanted is None:
            print(f'       typed {typed!r}: shown {box.text()!r}, in the vehicle {got:.10g} in')
        else:
            say(abs(got - wanted) < 1e-12, f'typed {typed!r}: shown {box.text()!r}, in the vehicle {got:.10g} in')
        # and Return once more
        QTest.keyClick(box, Qt.Key.Key_Return); settle()
        again = panel.model.values.skin_tol_m / .0254
        if abs(again - got) > 1e-12:
            say(False, f'      Return once more: {got:.10g} in became {again:.10g} in')
    # Saved and opened
    panel.skin_tol.setValue(.0123456789); settle()
    kept = D / 'skin.assembly.json'
    panel.save_recipe_path(kept)
    panel._recipe_dirty = False
    panel.clear_all(); settle(); panel.load_recipe_path(kept); settle()
    say(abs(panel.model.values.skin_tol_m / .0254 - .0123456789) < 1e-12 and not panel._recipe_dirty, f'saved and opened: {panel.model.values.skin_tol_m / .0254!r} in, shown {panel.skin_tol.text()!r}, changed {panel._recipe_dirty}')
    panel._recipe_dirty = False


def results_():
    example_vehicle()
    results = space.response_comparison
    print('      before a build:', repr(results.status.text()))
    output = D / 'built168.grim'
    panel.output_picker.set_path(str(output)); panel._output_path_changed(); settle()
    check_160()
    panel.build_button.click(); wait_160()
    p.pump(lambda: bool(results._rows), 30, 'the results'); settle()
    print('      after a build:', repr(results.status.text()), 'rows', [(row['label'], None if row['statistics'] is None else 'numbers') for row in results._rows], repr(panel.next_step_label.text()), repr(space.lbl_status.text()))
    if MENU:
        say(results.status.text() == '', f'nothing under Results: {results.status.text()!r}, shown {results.status.isVisible()}')
    picture('results')
    results.range_from.setValue(31.2); results.range_to.setValue(31.4); settle()
    p.pump(lambda: 'no angle' in results.status.text(), 10, 'the range')
    say('no angle' in results.status.text(), f'a range without an angle: {results.status.text()!r}')
    results.range_from.setValue(0.); results.range_to.setValue(90.); settle()
    p.pump(lambda: 'no angle' not in results.status.text(), 10, 'the range')
    print('      a range with angles:', repr(results.status.text()))
    use_('Seam', False)
    p.pump(); settle()
    print('      a part left out after the build:', repr(results.status.text()), repr(panel.next_step_label.text()))
    use_('Seam', True)


def same_():
    """A number for each picture that both versions can draw."""
    example_vehicle()
    told_ = {}
    for theme in ('Dark', 'Windows Classic'):
        window._apply_application_palette(theme, persist=False); settle()
        for camera in range(4):
            space.cmb_camera_preset.setCurrentIndex(camera); settle()
            for mode in range(3):
                space.cmb_body_render.setCurrentIndex(mode); settle()
                for arrows in (False, True):
                    space.chk_orientation_frames.setChecked(arrows); settle()
                    told_[f'{theme}, {space.cmb_camera_preset.itemText(camera)}, {space.cmb_body_render.itemText(mode)}, arrows {arrows}'] = hashlib.sha256(dots().tobytes()).hexdigest()[:16]
    for unit in ('Meters', 'Feet', 'Millimeters', 'Inches'):
        space.cmb_display_units.setCurrentIndex(space.cmb_display_units.findData(unit)); settle()
        told_[f'in {unit}'] = hashlib.sha256(dots().tobytes()).hexdigest()[:16]
    for name, number in told_.items():
        print('SAME', name, number)
    window._apply_application_palette('Dark', persist=False)
    space.cmb_camera_preset.setCurrentIndex(0); space.cmb_body_render.setCurrentIndex(0); space.chk_orientation_frames.setChecked(False); settle()


def random_(count):
    rng_ = np.random.default_rng(int(os.environ.get('SEED', '1')))
    space._display_units_chosen = False
    example_vehicle()
    state = dict(units='Inches', chosen=False, mode='Solid', arrows=False)
    pick_in('Body', 'Solid'); space.act_arrows.setChecked(False)
    kept, faults, done = D / 'random168.assembly.json', 0, {}
    choose(panel.coordinate_units, 'meters'); settle(); panel._recipe_dirty = False; panel.clear_all(); settle()
    follows = view_168.display_units == 'Inches'          # up to UPD-170 a new vehicle left the units of the view as they were
    print('      a new vehicle brings the view back to inches:', follows)
    space._follow_placement_units(); example_vehicle()
    for step in range(count):
        kind = str(rng_.choice(['camera', 'units', 'mode', 'mode', 'arrows', 'points units', 'eye', 'use', 'theme', 'turn', 'new', 'open', 'check', 'select', 'fit', 'resize']))
        done[kind] = done.get(kind, 0) + 1
        look = None
        if kind == 'camera':
            actions = submenu(space, 'Camera').actions(); actions[int(rng_.integers(len(actions)))].trigger()
        elif kind == 'units':
            action = space.unit_choices.actions()[int(rng_.integers(4))]; action.trigger()
            state.update(units=action.data(), chosen=True)
        elif kind == 'mode':
            action = space.body_choices.actions()[int(rng_.integers(3))]; action.trigger()
            state['mode'] = action.data()
        elif kind == 'arrows':
            space.act_arrows.trigger(); state['arrows'] = not state['arrows']
        elif kind == 'points units':
            unit = str(rng_.choice(['inches', 'meters', 'millimeters'])); choose(panel.coordinate_units, unit)
            if not state['chosen']:
                state['units'] = unit.capitalize()
        elif kind == 'eye':
            row = int(rng_.integers(panel.parts_table.rowCount())); eye = panel.parts_table.cellWidget(row, 5)
            eye.click() if eye is not None and eye.isEnabled() else None
        elif kind == 'use':
            name = str(rng_.choice(['Fastener', 'Seam'])); use_(name, bool(rng_.integers(2)))
        elif kind == 'theme':
            window._apply_application_palette(str(rng_.choice(THEMES_168)), persist=False)
        elif kind == 'turn':
            turned_by_hand(int(rng_.integers(-80, 80)) or 5, int(rng_.integers(-50, 50)))
        elif kind == 'new':
            panel._recipe_dirty = False; panel.clear_all(); settle()
            space_units = str(panel.coordinate_units.currentData())
            example_vehicle()
            if follows and not state['chosen']:
                state['units'] = 'Inches'
        elif kind == 'open':
            unit = str(panel.coordinate_units.currentData())
            panel.save_recipe_path(kept); panel._recipe_dirty = False; panel.clear_all(); settle(); panel.load_recipe_path(kept)
            if not state['chosen']:
                state['units'] = unit.capitalize()
        elif kind == 'check':
            check_160()
        elif kind == 'select':
            panel.parts_table.selectRow(int(rng_.integers(panel.parts_table.rowCount())))
        elif kind == 'fit':
            click(space.btn_fit_visible)
        else:
            window.resize(int(rng_.integers(1024, 1700)), int(rng_.integers(620, 1000)))
        settle(); wait_160()
        now = dict(units=view_168.display_units, mode=surface().style['render_mode'], arrows=view_168._orientation_vectors_visible)
        wanted = {key: state[key] for key in now}
        in_menu = dict(units=checked(space.unit_choices), mode=checked(space.body_choices), arrows=space.act_arrows.isChecked())
        right = now == wanted and in_menu == dict(units=[state['units']], mode=[state['mode']], arrows=state['arrows']) and surface().style['alpha'] == 1.
        for name in space.scene_model.group_ids:
            if '/points/' in name or '/lines/' in name:
                right = right and (artists_of(name) > 1) == state['arrows']
        if not right:
            faults += 1
            say(False, f'step {step}, {kind}: {now} and {in_menu}, not {state}')
            if faults > 5:
                break
    say(not faults, f'{count} random actions: {done}')
    window.resize(1500, 950); window._apply_application_palette('Dark', persist=False); settle()


def low_():
    example_vehicle()
    screen = window.screen().availableGeometry()
    print('      the screen:', screen)
    for size in ((1024, 654), (1280, 650), (1366, 700), (1500, 900)):
        window.resize(*size); settle()
        for corner in ('top left', 'right edge', 'bottom'):
            window.move(0 if corner != 'right edge' else max(0, screen.width() - window.width()), 0 if corner != 'bottom' else max(0, screen.height() - window.height())); p.pump()

            def fits(menu):
                boxes = [menu.geometry()]
                for title in ('Camera', 'Units', 'Body'):
                    boxes.append(open_sub(menu, title).geometry())
                return [box for box in boxes if not screen.contains(box)], boxes
            outside, boxes = with_menu(fits)
            say(not outside, f'{size[0]} x {size[1]}, {corner}: the menu and its submenus are on the screen{"" if not outside else f"; {outside}"}')
        in_view_ = space.btn_display_options.visibleRegion().boundingRect().width() >= space.btn_display_options.width()
        say(in_view_, f'{size[0]} x {size[1]}: the button is whole, {space.btn_display_options.width()} px')


import time
ALL_168 = {name[:-1]: value for name, value in list(globals().items()) if name.endswith('_') and callable(value) and name[:-1] in (
    'entries', 'hand', 'themes', 'camera', 'body', 'drag', 'arrows', 'units', 'skin', 'results', 'same', 'random', 'low')}
for part_168 in mine_168:
    name_168, _, number_168 = part_168.partition('=')
    print('---', part_168, flush=True)
    if not MENU and name_168 not in ('same', 'skin', 'results'):
        print('      only for the version with a menu'); continue
    begun_168 = time.perf_counter()
    with p.step(part_168):
        ALL_168[name_168](*([int(number_168)] if number_168 else []))
    print(f'      {time.perf_counter() - begun_168:.1f} s', flush=True)
window._confirm_python_script_close = lambda *_: True
panel._recipe_dirty = False
for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'], problem['trace'][-3500:])
print(f'=== {" ".join(mine_168)}: {wrong} WRONG, {len(p.problems)} problems', flush=True)
leave(1 if wrong or p.problems else 0)
