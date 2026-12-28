"""UPD-172: the 3-D view of the Assembly tab with many points, the message in it, and the name above the list of parts.

    PYTHONPATH=orchestration/checks python clean_view.py CHECKOUT OUT FILES [PART ...]        SEED=…  PICTURES=folder

FILES is a folder that UPD-123/rocket_files.py has written.

dots       a part with 1 to 10,000 points, and a single antenna among many fasteners: the size of the dots, and how much of the body they hide
pick       a click on a dot picks its part, and a click on the body beside the dots picks the body, with large and with small dots
message    the message at the top left against distances that are worked out here, for each step of building a vehicle
title      the name above the list of parts against a plain label with the same text: in each theme, with long names and in narrow windows
names      new, saved, changed, saved again, opened, and with names that a file can have
random=N   N random steps: parts come, go and float, are switched off, hidden, saved and opened; after each the dots, the message and the name
"""
import os
import sys
from pathlib import Path

mine_172 = sys.argv[4:] or ['dots', 'pick', 'message', 'title', 'names', 'random=60']
sys.argv[4:] = ['none']
HERE_172 = Path(__file__).resolve().parent
__file__ = str(HERE_172.parent / 'UPD-171' / 'all_cuts.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nALL_171 = ')[0], __file__, 'exec'), globals())
from PySide6.QtCore import QPointF as PointF_172
from PySide6.QtGui import QMouseEvent as Mouse_172
from PySide6.QtWidgets import QLabel as Label_172
from GRIM_Backend.assembly import workspace as module_172
from GRIM_Backend.assembly.scene_picking import on_screen

view_172 = space.scene_canvas
NEW_172 = hasattr(module_172, '_dot_size')
rng_172 = np.random.default_rng(int(os.environ.get('SEED', '1')))
THEMES_172 = ('Dark', 'Neutral Dark', 'Colorful', 'Windows Classic')
INCH = .0254
print('the cleaner 3-D view' if NEW_172 else 'the 3-D view as before')


# ---- helpers ----------------------------------------------------------------

def points_172(place, name, count, lift=0., around=(0., 2 * np.pi), seed=None):
    """A CSV with count points on the rocket's tube, lift inches off it."""
    rng = np.random.default_rng(count if seed is None else seed)
    angle, along = rng.uniform(*around, count), rng.uniform(-14, 12, count)
    radius = 3. + lift
    lines = ['name,x,y,z'] + [f'{n + 1},{radius * np.cos(a):.5f},{y:.5f},{radius * np.sin(a):.5f}' for n, (a, y) in enumerate(zip(angle, along))]
    (place / f'{name}.csv').write_text('\n'.join(lines) + '\n')
    return place / f'{name}.csv'


def body_172(folder='view'):
    """The example rocket without its parts."""
    place = example_files(folder)
    panel._recipe_dirty = False
    panel.clear_all(); settle()
    quiet_154(drop, [f'{folder}/rocket.stl', f'{folder}/rocket.grim'])
    choose(panel.surface_units, 'inches'); choose(panel.coordinate_units, 'inches')
    wait_160()
    return place


def add_172(place, name, count, lift=0., **more):
    panel.add_copies(str(place / 'fastener.grim'), str(points_172(place, name, count, lift, **more)), name)
    settle(); wait_160(); settle()


def groups_172():
    """The parts with points that the view has: name, points in meters, style."""
    model = space.scene_model
    return {name.rsplit('/', 1)[1]: model.group(name) for name in model.group_ids if name.startswith('feature-assembly/points/')}


def size_172(own, placed):
    return 28. * min(1., max(.2, 60. / max(1, own * placed) ** .5)) if NEW_172 else 28.


def sizes_172():
    """Dots with a size that is not the wanted one."""
    found = groups_172()
    placed = sum(len(group.geometry) for group in found.values())
    return {name: (len(group.geometry), group.style['size']) for name, group in found.items() if abs(group.style['size'] - size_172(len(group.geometry), placed)) > 1e-9}


def dots_172():
    view_172.draw(); p.pump()
    return np.asarray(view_172.buffer_rgba())[..., :3].astype(int)


def eye_172(key):
    keys_ = [part.key for part in panel.vehicle_parts()]
    eye = panel.parts_table.cellWidget(keys_.index(key), 5)
    if eye is None or not eye.isEnabled():
        return False
    eye.click(); settle()
    return True


def use_172(name, on):
    for at in range(panel.parts_table.rowCount()):
        if panel.parts_table.item(at, 1).text() == name:
            panel.parts_table.item(at, 0).setCheckState(Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)
            break
    settle(); wait_160()


def click_172(x, y):
    """A click in the view at this pixel of the picture, counted from below as Matplotlib does."""
    ratio = view_172.device_pixel_ratio
    spot = PointF_172(x / ratio, view_172.height() - y / ratio)
    for kind, held in ((QEvent.Type.MouseButtonPress, Qt.MouseButton.LeftButton), (QEvent.Type.MouseButtonRelease, Qt.MouseButton.NoButton)):
        App_171.sendEvent(view_172, Mouse_172(kind, spot, view_172.mapToGlobal(spot), Qt.MouseButton.LeftButton, held, Qt.KeyboardModifier.NoModifier))
    settle()


_mesh_172, _known_172 = {}, {}


def off_172(points):
    """The largest distance of points (meters) from the rocket's mesh."""
    points = np.asarray(points, float).reshape(-1, 3)
    key = points.tobytes()
    if key not in _known_172:
        _known_172[key] = _far_172(points)
    return _known_172[key]


def _far_172(points):
    """The same, worked out triangle by triangle."""
    if 'corners' not in _mesh_172:
        data = (tree / 'GRIM_Backend/assembly/example/rocket.stl').read_bytes()
        rows = np.frombuffer(data[84:], np.dtype([('normal', '<f4', 3), ('corners', '<f4', (3, 3)), ('more', '<u2')]), int(np.frombuffer(data[80:84], '<u4')[0]))
        _mesh_172['corners'] = rows['corners'].astype(float) * INCH
    a, b, c = (_mesh_172['corners'][:, k] for k in range(3))
    worst = 0.
    for point in points:
        ab, ac, ap = b - a, c - a, point - a
        d1, d2 = np.sum(ab * ap, 1), np.sum(ac * ap, 1)
        bp, cp = point - b, point - c
        d3, d4, d5, d6 = np.sum(ab * bp, 1), np.sum(ac * bp, 1), np.sum(ab * cp, 1), np.sum(ac * cp, 1)
        va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
        inside = (va >= 0) & (vb >= 0) & (vc >= 0) & (va + vb + vc > 0)
        whole = np.where(inside, va + vb + vc, 1.)
        near = a + ab * (vb / whole)[:, None] + ac * (vc / whole)[:, None]
        best = np.where(inside, np.linalg.norm(near - point, axis=1), np.inf)
        for one, two in ((a, b), (b, c), (c, a)):
            edge = two - one
            along = np.clip(np.sum((point - one) * edge, 1) / np.maximum(np.sum(edge * edge, 1), 1e-30), 0, 1)
            best = np.minimum(best, np.linalg.norm(one + along[:, None] * edge - point, axis=1))
        worst = max(worst, float(best.min()))
    return worst


def told_172():
    """The message in the view as it is drawn, or '' when there is none."""
    artist = view_172._stage_artist
    return artist.get_text() if artist.get_visible() else ''


def wanted_172(stale=False):
    """The message that belongs to what the view shows."""
    if stale:
        return 'OUT OF DATE \u2022 INPUTS CHANGED'
    found = groups_172()
    allowed = min(1e-3, panel.model.values.skin_tol_m or 1e-3)
    return 'NOT ALL ON THE SURFACE' if any(off_172(group.geometry) > allowed for group in found.values()) else ''


GOOD = ('ALL ON THE SURFACE', 'PLACEMENTS CHECKED', 'PLACEMENTS NOT CHECKED YET')


def message_172(when, wanted):
    told = told_172()
    fits = told == wanted or not NEW_172 and not wanted and told in GOOD
    say(fits, f'{when}: the view says {told!r}, the page {panel.next_step_label.text()[:90]!r}')


# ---- the parts --------------------------------------------------------------

def dots_():
    place = body_172()
    plain = dots_172()
    eye_172(('body', '')); empty = dots_172(); eye_172(('body', ''))
    body = np.abs(plain - empty).max(-1) > 24
    for count in (1, 12, 60, 61, 100, 200, 300, 301, 1000, 4000, 10000):
        body_172()
        began = time.perf_counter()
        add_172(place, 'Many', count)
        took = time.perf_counter() - began
        first = groups_172()['Many']
        click_row(('body', '')); settle()
        shown = dots_172()
        eye_172(('point', 'Many')); hidden = dots_172(); eye_172(('point', 'Many'))
        covered = (np.abs(shown - hidden).max(-1) > 24)
        share = (covered & body).sum() / body.sum()
        say(not sizes_172() and len(first.geometry) == count, f'{count} points: dots of {first.style["size"]:.2f}, {100 * share:.0f} % of the body behind them, in the view after {took:.1f} s; {panel.next_step_label.text()[:60]!r}')
        if count in (12, 300, 10000):
            picture(f'dots_{count}')
    body_172()
    add_172(place, 'Fasteners', 480)
    before = groups_172()['Fasteners'].style['size']
    add_172(place, 'Antenna', 1)
    sizes = {name: round(float(group.style['size']), 2) for name, group in groups_172().items()}
    say(not sizes_172(), f'an antenna among 480 fasteners: {sizes}, the fasteners alone {before:.2f}')
    for theme in THEMES_172:
        window._apply_application_palette(theme, persist=False); settle()
        click_row(('point', 'Fasteners')); settle(); picture(f'antenna {theme}, fasteners picked')
        click_row(('body', '')); settle(); picture(f'antenna {theme}')
    window._apply_application_palette('Dark', persist=False); settle()
    use_172('Fasteners', False)
    say(not sizes_172(), f'the fasteners switched off: {({name: round(float(group.style["size"]), 2) for name, group in groups_172().items()})}')
    use_172('Fasteners', True)
    say(not sizes_172(), f'and on again: {({name: round(float(group.style["size"]), 2) for name, group in groups_172().items()})}')
    eye_172(('point', 'Antenna'))
    say(not sizes_172(), 'the antenna hidden')
    eye_172(('point', 'Antenna'))
    panel.show_part('point', 'Fasteners'); settle()
    click(panel.remove_part_button); settle(); wait_160()
    say(not sizes_172() and list(groups_172()) == ['Antenna'], f'the fasteners removed: {({name: round(float(group.style["size"]), 2) for name, group in groups_172().items()})}')


def front_172(points):
    """Which of the points lie on the near side of the tube, and where they are drawn."""
    axes = view_172.axes
    place_ = on_screen(axes, points)
    outward = np.array(points, float); outward[:, 1] = 0
    ahead = on_screen(axes, np.asarray(points) + outward * .2)
    return ahead[:, 2] < place_[:, 2] - 1e-6, place_


def pick_():
    for count in (1, 12, 100, 300, 1000, 10000):
        place = body_172()
        add_172(place, 'Many', count, **({'around': (np.pi, 1.6 * np.pi)} if count == 1 else {}))
        dots_172()
        points = np.asarray(groups_172()['Many'].geometry, float)
        near, drawn = front_172(points)
        if count == 1 and not near[0]:
            near[:] = True                                                   # a single one: from behind it is picked beside the body only
        missed = 0                                                           # a dot behind the body is picked, too, where a click is close to it (as before)
        tries = rng_172.permutation(np.flatnonzero(near))[:12]
        for at in tries:
            click_row(('body', '')); settle()
            _, drawn = front_172(points)
            click_172(*(drawn[at, :2] + rng_172.uniform(-2, 2, 2)))
            missed += panel._selected_part != ('point', 'Many')
        # a place of the body with no dot of the near side closer than the reach of a click
        near, drawn = front_172(points)
        around, along = np.meshgrid(np.linspace(0, 2 * np.pi, 181), np.linspace(-13, 11, 97))
        skin = np.column_stack((3 * np.cos(around.ravel()), along.ravel(), 3 * np.sin(around.ravel()))) * INCH
        ahead, spots = front_172(skin)
        spots = spots[ahead]
        apart = np.min(np.linalg.norm(spots[:, None, :2] - drawn[None, :, :2], axis=2), axis=1)
        free = spots[apart > 12 * view_172.device_pixel_ratio]                  # 8 pixels of the screen as Windows counts them are the reach
        wrong_body = 0
        for at in rng_172.permutation(len(free))[:6]:
            click_row(('body', '') if count <= 100 else ('point', 'Many')); settle()       # a picked part with up to 100 points has arrows, which can be clicked, too
            click_172(*free[at, :2])
            if panel._selected_part != ('body', ''):
                wrong_body += 1
                far = np.linalg.norm(drawn[~near, :2] - free[at, :2], axis=1).min() if (~near).any() else 99.
                print(f'       {np.round(free[at], 2)} picked {panel._selected_part}; the next dot of the near side is {np.linalg.norm(drawn[near, :2] - free[at, :2], axis=1).min() if near.any() else 99:.1f} px away, of the far side {far:.1f} px')
        say(not missed and not wrong_body, f'{count} points, dots of {groups_172()["Many"].style["size"]:.1f}: {len(tries)} clicks on dots, {missed} missed; {min(6, len(free))} clicks on the body between them, {wrong_body} wrong; {100 * len(free) / len(spots):.0f} % of the tube has no dot near')


def message_():
    body_172(); panel.clear_all(); settle()
    message_172('New vehicle', '')
    place = body_172()
    message_172('the body alone', '')
    add_172(place, 'Good', 12)
    message_172('12 points on the surface', wanted_172())
    check_160(); message_172('after a check', wanted_172())
    panel.output_picker.set_path(str(place / 'message.grim')); panel._output_path_changed(); settle()
    panel.build_button.click(); wait_160(); settle()
    message_172('after a build', wanted_172())
    add_172(place, 'Floating', 5, lift=.5)
    message_172('5 more, half an inch off', wanted_172())
    say(wanted_172() == 'NOT ALL ON THE SURFACE', f'worked out here: {off_172(groups_172()["Floating"].geometry) / INCH:.3f} in off')
    picture('message floating')
    check_160(); message_172('after a check that finds them', wanted_172())
    use_172('Floating', False); message_172('these switched off', wanted_172())
    use_172('Floating', True); message_172('and on again', wanted_172())
    eye_172(('point', 'Floating')); print(f'      with these hidden the view says {told_172()!r}'); eye_172(('point', 'Floating'))
    for lift in (.03, .045):
        points_172(place, 'Floating', 5, lift=lift)
        panel.use_points('point', 'Floating', str(place / 'Floating.csv')); settle(); wait_160()
        message_172(f'moved to {off_172(groups_172()["Floating"].geometry) / INCH:.4f} in off (0.0394 allowed)', wanted_172())
    points_172(place, 'Floating', 5)
    panel.use_points('point', 'Floating', str(place / 'Floating.csv')); settle(); wait_160()
    message_172('and onto the surface', wanted_172())
    stale = []
    view_172_set = view_172.set_preview_stage

    def watch(stage, on_surface=None):
        view_172_set(stage, on_surface); stale.append((stage, told_172()))
    view_172.set_preview_stage = watch
    panel._mark_preview_stale(); at_once = told_172(); panel._schedule_geometry_preview(); wait_160()
    view_172.set_preview_stage = view_172_set
    say(at_once.startswith('OUT OF DATE') and not wanted_172() and told_172() in ('', *(() if NEW_172 else GOOD)), f'out of date for a moment: {at_once!r}, then {told_172()!r}; {stale}')
    # an entry that can't be read, so that nothing is drawn anew
    field = next(iter(panel.study_fields.values())) if isinstance(panel.study_fields, dict) else panel.study_fields[0]
    print(f'      {type(field).__name__} of the frequencies')
    # points and no mesh to check them on
    panel._recipe_dirty = False; panel.clear_all(); settle()
    quiet_154(drop, ['view/rocket.grim']); settle(); wait_160()
    panel.add_copies(str(place / 'fastener.grim'), str(points_172(place, 'Good', 12)), 'Good'); settle(); wait_160()
    print(f'      a body without a mesh: the view says {told_172()!r}, the page {panel.next_step_label.text()!r}; build {panel.build_button.isEnabled()}')
    check_160()
    print(f'      after a check: the view says {told_172()!r}, the page {panel.next_step_label.text()!r}, below {panel.status_label.text()!r}; build {panel.build_button.isEnabled()}')
    for theme in THEMES_172:
        place = body_172(); add_172(place, 'Floating', 5, lift=.5)
        window._apply_application_palette(theme, persist=False); settle()
        message_172(f'{theme}: 5 points off', 'NOT ALL ON THE SURFACE')
        shot = dots_172()
        view_172.set_preview_stage('stale'); other = dots_172()
        print(f'      {theme}: {int((np.abs(shot - other).max(-1) > 24).sum())} dots of the picture are different with the other message')
        picture(f'message stale {theme}')
    window._apply_application_palette('Dark', persist=False); settle()


def plain_172(text):
    """The same line as a plain label at the same place, as a picture."""
    title = panel.vehicle_title
    label = Label_172(text, title.parentWidget())
    label.setObjectName(title.objectName()); label.setAlignment(title.alignment()); label.setIndent(0); label.setGeometry(title.geometry()); label.show(); label.ensurePolished(); p.pump()
    found = on_gray(label); label.hide(); label.setParent(None); label.deleteLater(); p.pump()
    return found


def on_gray(widget):
    """The letters of a label alone, on a gray that no theme has."""
    from PySide6.QtCore import QPoint as Point
    from PySide6.QtGui import QImage, QRegion
    from PySide6.QtWidgets import QWidget as Widget
    ratio = widget.devicePixelRatioF()
    image = QImage(round(widget.width() * ratio), round(widget.height() * ratio), QImage.Format.Format_RGB32)
    image.setDevicePixelRatio(ratio); image.fill(0xff808080)
    widget.render(image, Point(), QRegion(), Widget.RenderFlag(0))
    return pixels_172(image)


def pixels_172(image):
    from PySide6.QtGui import QImage
    image = image.convertToFormat(QImage.Format.Format_RGB32)
    return np.frombuffer(image.constBits(), np.uint8).reshape(image.height(), image.bytesPerLine() // 4, 4)[:, :image.width(), :3].astype(int)


def shown_172():
    """The name as it is drawn, and as it must be: whole, or without its middle."""
    title = panel.vehicle_title
    room = title.contentsRect().width()
    whole = title.text()
    short = title.fontMetrics().elidedText(whole, Qt.TextElideMode.ElideMiddle, room)
    drawn = on_gray(title)
    return whole, short, drawn


def title_():
    place = body_172()
    sizes = [(window.width(), window.height())]
    for theme in THEMES_172:
        window._apply_application_palette(theme, persist=False); settle()
        panel._recipe_dirty = False; body_172()
        for name in ('', 'rocket', 'a name with spaces & signs, 3 GHz (2)', 'x' * 60, 'winged_sounding_rocket_with_every_fastener_and_both_seams_2026-12-28_after_the_second_review', 'W' * 150):
            if name:
                panel.save_recipe_path(str(place / f'{name}.assembly.json')); settle()
                panel._set_recipe_dirty(); panel._update_workflow_readiness(); settle()
            whole, short, drawn = shown_172()
            wanted = plain_172(short)
            apart = int((np.abs(drawn - wanted).max(-1) > 0).sum()) if drawn.shape == wanted.shape else -1
            seen = int((np.abs(drawn - 128).max(-1) > 60).sum())
            fits = apart == 0 and seen > 40 and (whole.endswith('(not saved)') and short.endswith('(not saved)') if name else whole == 'New vehicle') if NEW_172 else seen > 40
            say(fits, f'{theme}: {len(name)} letters, drawn {short[:80]!r}, {apart} dots are not those of a plain label, {seen} belong to letters; tooltip {panel.vehicle_title.toolTip()[:60]!r}')
        picture(f'title {theme}')
    window._apply_application_palette('Dark', persist=False); settle()
    kept = window.size()
    for width in (1920, 1366, 1280, 1024, 900):
        window.resize(width, 768); settle()
        whole, short, drawn = shown_172()
        wanted = plain_172(short)
        title = panel.vehicle_title
        say(np.array_equal(drawn, wanted) or not NEW_172, f'{width} px asked, {window.width()} px wide: room for {title.contentsRect().width()} px, drawn {short!r}')
        picture(f'title width {width}')
    window.resize(kept); settle()


def names_():
    place = body_172()
    add_172(place, 'Good', 12)

    def told(when, wanted):
        text = panel.vehicle_title.text()
        say(text == wanted or not NEW_172, f'{when}: {text!r}' + ('' if text == wanted or not NEW_172 else f', wanted {wanted!r}'))
    told('never saved', 'New vehicle')
    panel.save_recipe_path(str(place / 'rocket one.assembly.json')); settle(); told('saved', 'Vehicle: rocket one')
    use_172('Good', False); told('a part switched off', 'Vehicle: rocket one (not saved)')
    panel.save_recipe_path(str(place / 'rocket one.assembly.json')); settle(); told('saved again', 'Vehicle: rocket one')
    use_172('Good', True)
    panel.save_recipe_path(str(place / 'rocket.v2.assembly.json')); settle(); told('saved as another one', 'Vehicle: rocket.v2')
    panel.load_recipe_path(str(place / 'rocket one.assembly.json')); settle(); wait_160(); told('the first one opened', 'Vehicle: rocket one')
    say([part.name for part in panel.vehicle_parts() if part.kind == 'point'] == ['Good'], f'with its part, {panel.next_step_label.text()[:60]!r}')
    (place / 'plain.json').write_bytes((place / 'rocket one.assembly.json').read_bytes())
    panel.load_recipe_path(str(place / 'plain.json')); settle(); wait_160(); told('a file that ends in .json alone', 'Vehicle: plain')
    (place / 'assembly.json').write_bytes((place / 'rocket one.assembly.json').read_bytes())
    panel.load_recipe_path(str(place / 'assembly.json')); settle(); wait_160(); print(f'      a file called assembly.json: {panel.vehicle_title.text()!r}')
    panel._recipe_dirty = False; panel.clear_all(); settle(); told('New vehicle', 'New vehicle')


def random_172(number):
    place = body_172('chance')
    parts, saved, faults, done, name = {}, None, [], [], 0
    dirty = False
    for step in range(number):
        what = str(rng_172.choice(['add', 'float', 'remove', 'use', 'eye', 'move', 'save', 'open', 'new', 'theme', 'check', 'row'], p=[.2, .1, .1, .14, .08, .1, .08, .05, .03, .03, .04, .05]))
        if what in ('add', 'float'):
            name += 1
            count = int(rng_172.choice([1, 2, 7, 40, 130, 420, 1500]))
            lift = 0. if what == 'add' else float(rng_172.choice([.2, 1., 3.]))
            add_172(place, f'part{name}', count, lift, seed=1000 + name)
            parts[f'part{name}'] = [count, lift, True]; dirty = True
        elif not parts and what in ('remove', 'use', 'eye', 'move', 'row'):
            continue
        elif what == 'remove':
            gone = str(rng_172.choice(sorted(parts)))
            panel.show_part('point', gone); settle(); click(panel.remove_part_button); settle(); wait_160()
            del parts[gone]; dirty = True
        elif what == 'use':
            one = str(rng_172.choice(sorted(parts)))
            parts[one][2] = not parts[one][2]; use_172(one, parts[one][2]); dirty = True
        elif what == 'eye':
            eye_172(('point', str(rng_172.choice(sorted(parts)))))
        elif what == 'move':
            one = str(rng_172.choice(sorted(parts)))
            count = parts[one][0]
            parts[one][:2] = int(rng_172.choice([3, 90, 700])), float(rng_172.choice([0., 0., .4]))
            points_172(place, one, parts[one][0], parts[one][1], seed=5000 + step)
            panel.use_points('point', one, str(place / f'{one}.csv')); settle(); wait_160(); dirty = True
            parts[one][2] |= parts[one][0] != count                          # with another number of points a part is used again, as before
        elif what == 'save':
            saved = place / f'vehicle {step}.assembly.json'
            panel.save_recipe_path(str(saved)); settle(); kept = {key: list(value) for key, value in parts.items()}; dirty = False
        elif what == 'open':
            if saved is None:
                continue
            panel._recipe_dirty = False; panel.load_recipe_path(str(saved)); settle(); wait_160()
            # a CSV that was written anew since then is read as it is now
            parts = {key: [len((place / f'{key}.csv').read_text().splitlines()) - 1, value[1], value[2]] for key, value in kept.items()}; dirty = False
        elif what == 'new':
            body_172('chance'); parts, saved, dirty = {}, None, True
        elif what == 'theme':
            window._apply_application_palette(str(rng_172.choice(THEMES_172)), persist=False); settle()
        elif what == 'check':
            check_160()
        elif what == 'row':
            panel.show_part('point', str(rng_172.choice(sorted(parts)))); settle()
        done.append(what)
        found = groups_172()
        if {key for key, value in parts.items() if value[2]} != set(found):
            faults.append((step, what, f'the view has {sorted(found)}, not {sorted(key for key, value in parts.items() if value[2])}'))
            continue
        if sizes_172():
            faults.append((step, what, sizes_172()))
        if NEW_172 and told_172() != wanted_172():
            faults.append((step, what, f'the view says {told_172()!r}, wanted {wanted_172()!r}'))
        text = panel.vehicle_title.text()
        if NEW_172 and text != ('New vehicle' if saved is None else f'Vehicle: {saved.name.removesuffix(".assembly.json")}' + (' (not saved)' if dirty else '')):
            faults.append((step, what, f'the name is {text!r}, changed {dirty}'))
    for each in faults[:12]:
        print('      ', str(each)[:300])
    say(not faults, f'{len(done)} random steps: {({each: done.count(each) for each in sorted(set(done))})}')


ALL_172 = dict(dots=dots_, pick=pick_, message=message_, title=title_, names=names_, random=random_172)
window._confirm_python_script_close = lambda *_: True
for part_172 in mine_172:
    name_172, _, number_172 = part_172.partition('=')
    print(f'--- {part_172}')
    begun_172 = time.perf_counter()
    with p.step(part_172):
        ALL_172[name_172](*([int(number_172)] if number_172 else []))
    print(f'--- {part_172}: {time.perf_counter() - begun_172:.0f} s')
for problem in p.problems:
    print('PROBLEM', problem.get('where'), str(problem.get('error'))[:300], str(problem.get('trace', ''))[-900:])
print(f"=== {' '.join(mine_172)}: {wrong + len(p.problems)} WRONG")
panel._recipe_dirty = False
leave(1 if wrong or p.problems else 0)
