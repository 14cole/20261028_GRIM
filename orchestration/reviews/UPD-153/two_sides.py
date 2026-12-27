"""UPD-153: fins without thickness, in the window, on a rocket whose four fins are sheets.

    PYTHONPATH=orchestration/checks python two_sides.py CHECKOUT OUT FILES [PART ...]

FILES is a folder that UPD-123/rocket_files.py has written.

fins       a seam and a 3-D part on one side of a fin, mirrored across the plane of the fin: the field is that of a CSV with both sides,
           what the image adds is the mirror image of the field, and nothing depends on how the mesh draws the fin
given      which side a seam and a 3-D part are on, with and without nx, ny, nz in the CSV, for a fin drawn from one side, the other, both
root       a seam along the root of a fin
wall       a feature on a flat side of a closed body that lies in the mirror plane: GRIM says why it can't be mirrored
cracks     a body whose sides share no corners: a CSV that points into it
together   one CSV with a feature on each side of a fin at the same place
"""
import os
import sys
from pathlib import Path

mine_153 = sys.argv[4:] or ['fins', 'given', 'root', 'wall', 'cracks', 'together']
sys.argv[4:] = ['none']
HERE_153 = Path(__file__).resolve().parent
__file__ = str(HERE_153.parent / 'UPD-151' / 'same_line.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nfor part_151 in mine_151:')[0]
             .replace('import SAME_PLACE, line_there_already', 'import SAME_PLACE'), __file__, 'exec'), globals())        # the version before has no line_there_already
sys.path.insert(1, str(HERE_153.parent / 'UPD-093'))
from rocket import rocket, spun

INCH = .0254
blocks = rocket(.5)                                   # the same on both sides of x = 0 and of z = 0
hull = np.concatenate([blocks['nose'], blocks['tube']]) / INCH
ROOT, TIP = 3.7, 11.8                                   # inches from the axis; the root is a little inside the tube


def sheet_fins(drawn):
    """Four fins: at x = 0 above and below, and at z = 0 on both sides."""
    a, b, c, d = (0, -37, ROOT), (0, -52, ROOT), (0, -56, TIP), (0, -47, TIP)
    one = np.array([[a, b, c], [a, c, d]], float)
    one = {'one side': one, 'the other': one[:, ::-1], 'both sides': np.concatenate([one, one[:, ::-1]])}[drawn]
    return np.concatenate([spun(one, k * np.pi / 2) for k in range(4)])


def body(drawn='both sides', mesh=None):
    """The rocket's body file with elevations on both sides of 0, and its mesh with sheets as fins."""
    kept = dict(np.load(files / 'rocket.grim', allow_pickle=False))
    kept['elevations'] = np.array([-20., 0., 20.])
    with open(D / 'finned.grim', 'wb') as file:
        np.savez(file, **kept)
    panel.clear_all(); settle()
    name = f"mesh_{drawn.replace(' ', '_')}.stl"
    stl(name, np.concatenate([hull, sheet_fins(drawn)]) if mesh is None else mesh)
    drop(['finned.grim'])
    browse(panel.surface_picker, name)
    choose(panel.surface_units, 'inches'); choose(panel.coordinate_units, 'inches')


def quiet_drop(function):
    """Without what drop() prints."""
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        return function()


def add_piece(csv, response, name, mirror=False):
    """+ Add part > 3-D part. The reason for a refusal, or ''."""
    said = []

    def answer(dialog):
        dialog.pickers['response'].set_path(str(D / response)); dialog.pickers['response'].editing_finished.emit()
        dialog.csv.set_path(str(D / csv)); dialog.csv.editing_finished.emit()
        dialog.name_edit.setText(name)
        if mirror:
            dialog.mirror.box.setChecked(True)
            dialog.mirror.axes[mirror].click()
        dialog.accept()
        if not dialog.result():
            said.append(dialog.problem.text())
            dialog.reject()
        return dialog.result()
    kept = p.on_dialog['SolidDialog']
    p.on_dialog['SolidDialog'] = answer
    panel.add_part_actions['piece'].trigger(); settle()
    p.on_dialog['SolidDialog'] = kept
    return said[0] if said else ''


number_built = [0]


def built(name):
    """The field of the vehicle, or None and what GRIM says. Each build gets a name of its own: build() reads the first dataset of a name."""
    number_built[0] += 1
    try:
        field = quiet_drop(lambda: build(name.replace('.grim', f'_{number_built[0]}.grim')))
    except Exception as problem:                        # build() of the probe raises where the build stops
        settle()
        return None, ' '.join(f'{panel.status_label.text()} {problem}'.split())
    return field, ' '.join(panel.status_label.text().split())


def mirrored(field, axis):
    """What a field looks like from the mirrored directions. Azimuth counts from +x toward +y, elevation up."""
    azimuths = np.asarray(np.load(D / 'finned.grim', allow_pickle=False)['azimuths'], float)
    order = {'x': lambda: 180. - azimuths, 'y': lambda: -azimuths, 'z': lambda: azimuths}[axis]() % 360.
    index = np.array([np.flatnonzero(np.isclose(azimuths % 360., each))[0] for each in order])
    turned = field[index]
    if axis == 'z':
        turned = turned[:, ::-1]
    channels = [str(each).upper() for each in np.load(D / 'finned.grim', allow_pickle=False)['polarizations']]
    return turned * np.array([-1. if each in ('HV', 'VH') else 1. for each in channels])


# A place on each fin, half out and in the middle of it: (axis of its plane, how to turn a point of the upper fin, name)
FINS = {'the upper fin, across x': ('x', 0), 'the fin at +x, across z': ('z', 1), 'the lower fin, across x': ('x', 2)}
SEAM, SPOT = [(0., -45., 5.), (0., -51., 10.)], (0., -48., 7.5)


def on_fin(turn, points, side):
    """Points and the direction out of that side, turned from the upper fin to another."""
    points = np.array(points, float).reshape(-1, 3)
    way = np.tile([side, 0., 0.], (len(points), 1))
    return np.concatenate([spun(points, turn * np.pi / 2), spun(way, turn * np.pi / 2)], axis=1).round(6) + 0.


def seam_csv(name, turn, *sides, given=True):
    # The other way on the other side: the right of the 2-D drawing is then toward the same edge of the fin.
    rows = [(f's{n}', *row[:6 if given else 3]) for n, side in enumerate(sides) for row in on_fin(turn, SEAM, side)[::int(side)]]
    table(name, rows, 'line,x,y,z' + (',nx,ny,nz' if given else ''))


def spot_csv(name, turn, *sides, given=True):
    rows = []
    for side in sides:
        row = on_fin(turn, SPOT, side)[0]
        rows.append((*row[:6 if given else 3], 0., 1., 0.))
    table(name, rows, 'x,y,z' + (',nx,ny,nz' if given else '') + ',roll_x,roll_y,roll_z')


def fins():
    reference = {}
    for drawn in ('one side', 'the other', 'both sides'):
        for what, (axis, turn) in FINS.items():
            for kind in ('seam', 'latch'):
                def vehicle(csv, mirror=False):
                    quiet_drop(lambda: body(drawn))
                    if kind == 'seam':
                        return add(csv, 'joint.grim', mirror=mirror)
                    if csv != 'two.csv':
                        return add_piece(csv, 'latch.grim', 'Latch', mirror)
                    return add_piece('one.csv', 'latch.grim', 'Latch') or add_piece('behind.csv', 'latch.grim', 'Latch behind')      # a part for each side
                make = seam_csv if kind == 'seam' else spot_csv
                make('one.csv', turn, 1.), make('two.csv', turn, 1., -1.), make('behind.csv', turn, -1.)
                quiet_drop(lambda: body(drawn))
                alone, _ = built('alone.grim')
                out = []
                for csv, mirror in (('one.csv', False), ('one.csv', axis), ('two.csv', False)):
                    said = vehicle(csv, mirror)
                    field, status = built('built.grim')
                    placed = ' + '.join(each[0] for each in names().values())
                    if said or field is None:
                        say(False, f'{drawn}, {what}, {kind}: {said or status}')
                        break
                    out.append((field - alone, placed, [text for text in to_check() if 'twice' in text]))
                if len(out) < 3:
                    continue
                (one, placed_one, _), (pair, placed_pair, asked), (both, placed_both, _) = out
                size = np.abs(one).max()
                image = pair - one
                print(f'      {drawn}, {what}, {kind}: {placed_one} | mirrored {placed_pair} | both sides in the CSV {placed_both}; the image adds up to {np.abs(image).max() / size:.2f} of what one side adds, asked: {asked}')
                say(placed_one != placed_pair and not asked, 'the image is counted, and GRIM asks nothing')
                # The latch itself is not quite the same on both sides, and an image is turned over while a second part is not.
                say(np.abs(pair - both).max() < (1e-4 if kind == 'seam' else .1) * size, f'its field is that of both sides one by one: {np.abs(pair - both).max() / size:.1e} off')
                say(np.abs(image - mirrored(one, axis)).max() < 1e-4 * size, f'the image adds the mirror image of the field: {np.abs(image - mirrored(one, axis)).max() / size:.1e} off')
                first = reference.setdefault((what, kind), pair)
                say(np.abs(first - pair).max() < 1e-4 * size, f'the same however the fin is drawn: {np.abs(first - pair).max() / size:.1e} off')


def direction(kind):
    """The directions out of the skin of the first part of a kind, as the build and the 3-D view have them."""
    preview = next(value for value in vars(panel).values() if hasattr(value, 'line_endpoint_normals_cad'))
    if kind == 'seam':
        return np.concatenate([np.asarray(each).reshape(-1, 3) for group in preview.line_endpoint_normals_cad.values() for each in group.values()])
    return np.concatenate([np.asarray(each).reshape(-1, 3) for each in preview.point_normals_cad.values()])


def given():
    for kind, make in (('seam', seam_csv), ('latch', spot_csv)):
        fields_ = {}
        for drawn in ('one side', 'the other', 'both sides'):
            for side in (1., -1., None):
                make('given.csv', 0, side or 1., given=side is not None)
                quiet_drop(lambda: body(drawn))
                said = add('given.csv', 'joint.grim') if kind == 'seam' else add_piece('given.csv', 'latch.grim', 'Latch')
                field, status = built('built.grim')
                if said or field is None:
                    say(False, f'{kind}, fin drawn from {drawn}, side {side}: {said or status}')
                    continue
                fields_[drawn, side] = field
        size = np.abs(fields_['both sides', 1.] - fields_['both sides', -1.]).max()
        for side in (1., -1.):
            off = max(np.abs(fields_[drawn, side] - fields_['both sides', side]).max() for drawn in ('one side', 'the other') if (drawn, side) in fields_)
            say(off < 1e-4 * size, f'{kind}: the CSV gives side {side:+.0f}, and the field is the same however the fin is drawn: {off / size:.1e} of the difference between the sides')
        if kind == 'seam':          # without a direction the points keep their order, on whichever side the seam is
            table('given.csv', [(*row[:3], *(-row[3:6])) for row in on_fin(0, SEAM, 1.)], 'x,y,z,nx,ny,nz')
            quiet_drop(lambda: body())
            add('given.csv', 'joint.grim')
            fields_['both sides', -1.] = built('built.grim')[0]
        free = {drawn: [side for side in (1., -1.) if np.abs(fields_[drawn, None] - fields_['both sides', side]).max() < 1e-4 * size] for drawn in ('one side', 'the other', 'both sides') if (drawn, None) in fields_}
        print(f'      {kind} without a direction in the CSV: on side {free}')
        say(len(free.get('one side', [])) == len(free.get('the other', [])) == 1 and free['one side'] != free['the other'], f'{kind}: without it, the side that is drawn')


def root():
    """A seam where a fin meets the tube, x = 0 and z = the radius. The CSV says: on the side of the fin, or out of the tube."""
    radius = 3.93701
    for way in ((1, 0, 0), (-1, 0, 0), (0, 0, 1)):
        fields_ = {}
        for drawn in ('one side', 'the other', 'both sides'):
            table('root.csv', [(0., y, radius, *way) for y in (-40., -46.)], 'x,y,z,nx,ny,nz')
            quiet_drop(lambda: body(drawn))
            said = add('root.csv', 'joint.grim')
            field, status = built('root.grim')
            fields_[drawn] = field
            if said or field is None:
                print('     ', drawn, said or status)
        if any(field is None for field in fields_.values()):
            say(False, f'root, {way}: not built')
            continue
        quiet_drop(lambda: body())
        alone, _ = built('alone.grim')
        size = np.abs(fields_['both sides'] - alone).max()
        off = {drawn: float(np.abs(field - fields_['both sides']).max() / size) for drawn, field in fields_.items()}
        say(max(off.values()) < .05, f'a seam along the root of a fin, the CSV says {way}: differs by {({key: round(value, 3) for key, value in off.items()})} of what it adds')


def wall():
    """A block whose flat side lies at x = 0, y = 0 or z = 0: its mirror image would be inside it."""
    low = {'x': (0, -20, -5), 'y': (-5, 0, -5), 'z': (-5, -20, 0)}
    high = {'x': (8, 20, 5), 'y': (5, 40, 5), 'z': (5, 20, 8)}
    sys.path.insert(1, str(HERE_153))
    corners_ = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    for axis in 'xyz':
        x, y, z = zip(low[axis], high[axis])
        at = np.array([[a, b, c] for a in x for b in y for c in z], float)
        block = np.array([at[list(t)] for a, b, c, d in corners_ for t in ((a, b, c), (a, c, d))])
        out = -np.eye(3)['xyz'.index(axis)]
        along = {'x': [(0, -9, 1), (0, 9, 1)], 'y': [(-3, 0, 1), (3, 0, 1)], 'z': [(1, -9, 0), (1, 9, 0)]}[axis]
        roll = {'x': (0, 1, 0), 'y': (0, 0, 1), 'z': (0, 1, 0)}[axis]
        table('wall_line.csv', along)
        table('wall_point.csv', [(*along[0], *roll)], 'x,y,z,roll_x,roll_y,roll_z')
        for kind in ('seam', 'latch'):
            quiet_drop(lambda: body(mesh=block))
            said = add('wall_line.csv', 'joint.grim', mirror=axis) if kind == 'seam' else add_piece('wall_point.csv', 'latch.grim', 'Latch', axis)
            before = panel.next_step_label.text()
            field, status = built('wall.grim')
            print(f'      {kind} on the side at {axis} = 0, mirrored across {axis}: added {said or names()} | before the build: {before} | built {field is not None}: {status[:400]}')
            say(field is None and 'uncheck Mirror' in status or 'Mirror' in said, f'{kind}: GRIM says to uncheck Mirror')


def cracks():
    def side(across, along, corner, u, v):
        corner, u, v = (np.array(each, float) for each in (corner, u, v))
        s, t = np.meshgrid(np.linspace(0, 1, across + 1), np.linspace(0, 1, along + 1), indexing='ij')
        at = corner + s[..., None] * u + t[..., None] * v
        a, b, c, d = at[:-1, :-1], at[1:, :-1], at[1:, 1:], at[:-1, 1:]
        return np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([a, c, d], 2).reshape(-1, 3, 3)])
    low, x, y, z = np.array([-5., -20., -5.]), np.array([10., 0, 0]), np.array([0, 40., 0]), np.array([0, 0, 10.])
    cracked = np.concatenate([side(3, 4, low + z, x, y), side(2, 5, low, y, x), side(5, 3, low + x, y, z), side(4, 2, low, z, y), side(2, 3, low + y, z, x), side(3, 5, low, x, z)])
    joined = np.concatenate([side(2, 2, low + z, x, y), side(2, 2, low, y, x), side(2, 2, low + x, y, z), side(2, 2, low, z, y), side(2, 2, low + y, z, x), side(2, 2, low, x, z)])
    for name, mesh in (('a block', joined), ('a block whose sides are divided differently', cracked)):
        for way in (1, -1):
            table('up.csv', [(1., -9., 5., 0, 0, way), (1., 9., 5., 0, 0, way)], 'x,y,z,nx,ny,nz')
            quiet_drop(lambda: body(mesh=mesh))
            said = add('up.csv', 'joint.grim')
            field, status = built('cracks.grim')
            print(f'      {name}, the CSV points {"out of" if way > 0 else "into"} it: added {said or names()}, built {field is not None}: {status[:300]}')
            if way > 0:
                first = field
            else:
                say(field is None or np.abs(field - first).max() < 1e-6 * np.abs(first).max(), f'{name}: no seam is counted on its inside')
            table('up_latch.csv', [(1., -9., 5., 0, 0, way, 0, 1, 0)], 'x,y,z,nx,ny,nz,roll_x,roll_y,roll_z')
            quiet_drop(lambda: body(mesh=mesh))
            said = add_piece('up_latch.csv', 'latch.grim', 'Latch')
            field, status = built('cracks.grim')
            print(f'      {name}, a 3-D part, the CSV points {"out of" if way > 0 else "into"} it: added {said or names()}, built {field is not None}: {status[-230:]}')
            say((field is not None) == (way > 0), f'{name}: a 3-D part {"is counted" if way > 0 else "is not counted on its inside, and GRIM says so"}')


def together():
    for kind, make in (('seam', seam_csv), ('latch', spot_csv)):
        make('both.csv', 0, 1., -1.)
        quiet_drop(lambda: body())
        said = add('both.csv', 'joint.grim') if kind == 'seam' else add_piece('both.csv', 'latch.grim', 'Latch')
        say(not said, f'{kind}: a CSV with both sides of a fin: {said or names()}')


for part_153 in mine_153:
    print('##', part_153)
    with p.step(part_153):
        {'fins': fins, 'given': given, 'root': root, 'wall': wall, 'cracks': cracks, 'together': together}[part_153]()
for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'], problem.get('trace', '')[-900:])
print(f'{wrong} WRONG, {len(p.problems)} problems')
sys.stdout.flush()
panel._recipe_dirty = False
window._confirm_python_script_close = lambda *_: True
from probe_kit import leave
leave(1 if wrong or p.problems else 0)
