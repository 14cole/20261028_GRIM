"""UPD-154: does the 3-D view show the normals that the calculation uses?

    PYTHONPATH=orchestration/checks python normals.py CHECKOUT [PART ...]        SEED=…

same=N     N random meshes (closed bodies, bodies with holes, sheets, thin fins, boxes that touch; drawn from outside, from inside or any way):
           each triangle of the view has the normal that Assembly's surface and the PO solver have there, flipped or not
pixels=N   N of them drawn by the real view from random directions: blue where the solver's normal points to the viewer, red where it points away
arrows=N   the arrows stand on the skin, along the solver's normals; they point to the viewer, and none is hidden
large      meshes with far more triangles than the view draws
time       how long a view with 28,000 triangles takes with and without normals
"""
import os
import sys
import time
from pathlib import Path

import numpy as np

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
tree = Path(sys.argv[1]).resolve()
sys.path[1:1] = [str(tree), str(tree / 'tools/GHOST'), str(Path(__file__).resolve().parents[1] / 'UPD-093')]
from GRIM_Backend.assembly.skin_view import for_the_view, normal_arrows, solid_skin
from GRIM_Backend.geometry.surface import TriangleSurface
from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
from rocket import rocket, turned_body

parts, wrong = sys.argv[2:] or ['same=300', 'pixels=60', 'arrows=40', 'large', 'time'], 0
SEED = int(os.environ.get('SEED', '1'))


def say(right, text):
    global wrong
    wrong += not right
    print('right' if right else 'WRONG', text, flush=True)


def box(low, high):
    x, y, z = zip(low, high)
    corners = np.array([[a, b, c] for a in x for b in y for c in z], float)
    sides = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array([corners[list(t)] for a, b, c, d in sides for t in ((a, b, c), (a, c, d))])


def finer(mesh, times):
    for _ in range(times):
        a, b, c = np.moveaxis(mesh, 1, 0)
        ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        mesh = np.concatenate([np.stack(each, 1) for each in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
    return mesh


def turned(rng):
    q = np.linalg.qr(rng.normal(size=(3, 3)))[0]
    return q * np.sign(np.linalg.det(q))


def piece(rng, kind):
    if kind in ('box', 'open box', 'thin box'):
        size = rng.uniform(.4, 1.2, 3) * (1, 1, .03 if kind == 'thin box' else 1)
        mesh = box(-size / 2, size / 2)
        if kind == 'open box':
            mesh = np.delete(mesh, np.s_[2 * (side := int(rng.integers(6))):2 * side + 2], axis=0)
        return finer(mesh, int(rng.integers(0, 3)))
    if kind in ('ball', 'open ball'):
        around, t = 2 * int(rng.integers(4, 9)), np.linspace(0, np.pi, int(rng.integers(6, 12)))
        ball = turned_body([(max(0., .5 * np.sin(a)), -.5 * np.cos(a)) for a in t], around)
        return ball[ball.mean(axis=1)[:, 1] < rng.uniform(.1, .4)] if kind == 'open ball' else ball
    u, v = np.meshgrid(np.linspace(0, 1, 5), np.linspace(0, 1, 6), indexing='ij')     # a sheet
    at = np.stack([u - .5, 1.3 * v - .65, .15 * np.sin(3 * u)], -1)
    a, b, c, d = at[:-1, :-1], at[1:, :-1], at[1:, 1:], at[:-1, 1:]
    return np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([a, c, d], 2).reshape(-1, 3, 3)])


def mesh_of(rng, several=True):
    """A random mesh, and what is in it."""
    kinds, meshes = [], []
    if several and rng.random() < .12:                  # two solids with a face in common, which both draw
        meshes = [box((0, 0, 0), (1, 1, 1)), box((1, 0, 0), (1.7, 1, 1))]
        kinds = ['two boxes that touch']
        if rng.random() < .4:
            meshes[1] = meshes[1][:, ::-1]
            kinds = ['two boxes that touch, one drawn from inside']
    else:
        for at in range(int(rng.integers(1, 4)) if several else 1):
            kind = str(rng.choice(['box', 'open box', 'thin box', 'ball', 'open ball', 'sheet']))
            mesh = piece(rng, kind) @ turned(rng).T + (2.2 * at, 0, 0) + rng.normal(size=3) * .1
            drawn = str(rng.choice(['as is', 'from the other side', 'any way', 'both sides']))
            if drawn == 'from the other side':
                mesh = mesh[:, ::-1]
            elif drawn == 'any way':
                back = rng.random(len(mesh)) < rng.uniform(.1, .9)
                mesh = mesh.copy()
                mesh[back] = mesh[back][:, ::-1]
            elif drawn == 'both sides':
                if kind == 'sheet':
                    mesh = np.concatenate([mesh, mesh[:, ::-1]])
                else:
                    drawn = 'as is'
            kinds.append(f'{kind}, {drawn}')
            meshes.append(mesh)
    mesh = np.concatenate(meshes) @ turned(rng).T * rng.choice([.01, 1., 30.])
    return mesh[rng.permutation(len(mesh))], ' + '.join(kinds)


def directions(mesh):
    spread = np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0])
    size = np.linalg.norm(spread, axis=1)
    return spread / np.maximum(size, 1e-300)[:, None], size


def solver(mesh, flip):
    """The skins that count: their triangles and the normals, from Assembly's surface and from the PO solver."""
    surface = TriangleSurface(mesh, flip_normals=flip)
    found = [(surface.triangles, surface.face_normals)]
    shape = MeshShape(mesh, flip_normals=flip)
    found.append((shape.triangles, shape.normals))
    return found


def on(place, mesh, normals, tolerance):
    """The normals of the triangles that this place lies on."""
    a, b, c = np.moveaxis(mesh, 1, 0)
    level = np.abs(np.einsum('ij,ij->i', place - a, normals)) < tolerance
    if not level.any():
        return normals[:0]
    a, b, c, n = a[level], b[level], c[level], normals[level]
    sides = np.stack([np.einsum('ij,ij->i', np.cross(q - p, place - p), n) for p, q in ((a, b), (b, c), (c, a))])
    whole = np.einsum('ij,ij->i', np.cross(b - a, c - a), n)
    return n[np.all(sides * np.sign(whole) > -1e-9 * np.abs(whole), axis=0)]


def same(number):
    rng = np.random.default_rng(SEED)
    looked, faults, flips = 0, [], 0
    for turn in range(number):
        mesh, what = mesh_of(rng)
        extent = np.ptp(mesh.reshape(-1, 3), axis=0).max()
        for blocks in (1, 2):                           # Assembly's view, and the PO tab's with two blocks
            if blocks == 1:
                shown = [solid_skin(mesh)]
            else:
                shown = for_the_view(mesh, (np.arange(len(mesh)) * 7 % 2), 2)
            triangles, closed, normal = (np.concatenate(each) for each in zip(*shown))
            out = directions(triangles)[0] * np.sign(normal)[:, None]
            chosen = rng.permutation(len(triangles))[:40]
            for flip in (False, True):
                want = out * np.where(flip & (np.abs(normal) == 2), -1., 1.)[:, None]
                for who, (skin, normals) in zip(('Assembly', 'PO'), solver(mesh, flip)):
                    for one in chosen:
                        here = on(triangles[one].mean(axis=0), skin, normals, 1e-7 * extent)
                        if not len(here):               # a face between two solids, which the PO solver leaves out
                            continue
                        looked += 1
                        level = here @ want[one]
                        if 'touch' in what and (np.abs(level) > .99).sum() > 1:
                            continue                    # the face that both solids draw
                        if not (level > .99).any():
                            faults.append((turn, what, who, flip, blocks))
            flips += bool((np.abs(normal) == 2).any())
    say(not faults, f'{number} meshes, {looked} places: the normals of the view are those of Assembly and of the PO solver, flipped or not; {flips} of the views have some that a flip turns; faults: {len(faults)} in {len({fault[0] for fault in faults})} meshes {sorted({fault[1:] for fault in faults})[:6]}')


def canvas_of(size=(900, 700)):
    global application
    from PySide6.QtWidgets import QApplication
    application = QApplication.instance() or QApplication([])
    from GRIM_Backend.assembly.workspace import AssemblySceneCanvas
    canvas = AssemblySceneCanvas()
    canvas.resize(*size)
    canvas.show()
    application.processEvents()
    return canvas


def put(canvas, mesh):
    canvas.model.clear()
    canvas.begin_scene_updates()
    canvas.model.add_body_triangles('body', mesh, solid=True, max_triangles=None, alpha=1.)
    canvas.end_scene_updates()
    canvas.fit_visible()


def viewer(axes):
    el, az = np.radians(axes.elev), np.radians(axes.azim)
    return np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])


def front(place, toward, skin, normals):
    """Whether the nearest skin on the line of sight through a place has a normal to the viewer, how far it is, and how far its sides are."""
    a, b, c = np.moveaxis(skin, 1, 0)
    slope = normals @ toward
    with np.errstate(divide='ignore', invalid='ignore'):
        along = np.einsum('ij,ij->i', a - place, normals) / slope
    at = place + along[:, None] * toward
    sides = np.stack([np.einsum('ij,ij->i', np.cross(q - p, at - p), normals) / np.linalg.norm(q - p, axis=1) for p, q in ((a, b), (b, c), (c, a))])
    way = np.sign(np.einsum('ij,ij->i', np.cross(b - a, c - a), normals))
    inner = np.min(sides * way, axis=0) * np.abs(slope)
    hit = np.flatnonzero((inner > 0) & (np.abs(slope) > .05) & np.isfinite(along))
    if not len(hit):
        return None
    nearest = hit[np.argmax(along[hit])]
    there = hit[along[hit] > along[nearest] - 1e-6 * np.ptp(skin)]         # a sheet can be drawn from both sides
    return bool(np.any(slope[there] > 0)), along[nearest], inner[nearest]


def pixels(number):
    from mpl_toolkits.mplot3d.proj3d import proj_transform
    rng = np.random.default_rng(SEED + 100)
    canvas = canvas_of()
    looked, faults, simple_faults, blues, reds = 0, 0, [], 0, 0
    for turn in range(number):
        alone = turn % 2 == 0
        mesh, what = mesh_of(rng, several=not alone)
        flip = bool(rng.integers(2))
        canvas.show_normals(False)
        put(canvas, mesh)
        canvas.show_normals(True, flip)
        canvas.axes.view_init(elev=float(rng.uniform(-70, 70)), azim=float(rng.uniform(-180, 180)))
        canvas._artists['body'][0].set_visible(False)           # the arrows, which would cover the colors
        canvas.draw()
        picture = np.asarray(canvas.buffer_rgba())[..., :3].astype(int)
        high = picture.shape[0]
        toward = viewer(canvas.axes)
        skin, normals = solver(mesh, flip)[0]
        for one in rng.permutation(len(mesh))[:60]:
            place = rng.dirichlet((2, 2, 2)) @ mesh[one]
            found = front(place, toward, skin, normals)
            if found is None:
                continue
            expect_blue, along, inner = found
            seen = place + along * toward
            x, y, _depth = proj_transform(*seen, canvas.axes.M)
            x, y = canvas.axes.transData.transform((x, y))
            next_x, next_y, _depth = proj_transform(*(seen + inner * np.cross(toward, normals[0] + .123) / np.linalg.norm(np.cross(toward, normals[0] + .123))), canvas.axes.M)
            if np.hypot(*(canvas.axes.transData.transform((next_x, next_y)) - (x, y))) < 5:      # too close to a side
                continue
            red, green, blue = picture[int(high - y), int(x)]
            looked += 1
            is_blue, is_red = blue > red + 40, red > blue + 40
            blues, reds = blues + expect_blue, reds + (not expect_blue)
            if not (is_blue if expect_blue else is_red):
                faults += 1
                if alone:
                    simple_faults.append((turn, what, flip, (int(red), int(green), int(blue)), expect_blue))
    say(not simple_faults and faults <= .01 * looked,
        f'{number} views, {looked} pixels ({blues} to be blue, {reds} to be red): {faults} differ from the solver\'s normals (a view sorts triangles, so a few may, where parts lie close to each other), {len(simple_faults)} with one part {simple_faults[:3]}')
    canvas.close()


def arrows(number):
    from GRIM_Backend.assembly.scene_picking import on_screen
    rng = np.random.default_rng(SEED + 200)
    canvas = canvas_of()
    drawn, faults, least = 0, [], []
    for turn in range(number):
        mesh, what = mesh_of(rng, several=turn % 2 == 1)
        flip = bool(rng.integers(2))
        canvas.show_normals(False)
        put(canvas, mesh)
        canvas.show_normals(True, flip)
        canvas.axes.view_init(elev=float(rng.uniform(-70, 70)), azim=float(rng.uniform(-180, 180)))
        canvas.draw()
        toward = viewer(canvas.axes)
        extent = np.ptp(mesh.reshape(-1, 3), axis=0).max()
        skin, normals = solver(mesh, flip)[0]
        places, ways, turns, length = normal_arrows(*(lambda shown: (shown[0], shown[2]))(solid_skin(mesh)))
        ways = ways * np.where(flip & turns, -1., 1.)[:, None]
        for place, way in zip(places, ways):
            here = on(place, skin, normals, 1e-7 * extent)
            if len(here) and not (here @ way > .99).any() and 'touch' not in what:
                faults.append((turn, what, 'way'))
        segments = canvas._artists['body'][0].get_segments()
        count = len(segments) // 3
        drawn += count
        tails = np.array([segment[0] for segment in segments[:count]]).reshape(-1, 2)
        screen = on_screen(canvas.axes, places)[:, :2]
        for tail in tails:
            one = int(np.argmin(np.linalg.norm(screen - tail, axis=1)))
            near = np.flatnonzero(np.linalg.norm(screen - tail, axis=1) < 1e-6 + np.linalg.norm(screen[one] - tail))
            if not any(ways[each] @ toward > -1e-9 for each in near):
                faults.append((turn, what, 'points away'))
            found = front(places[one], toward, skin, normals)
            if found and found[1] > 2e-2 * extent and len(near) == 1:
                faults.append((turn, what, 'hidden', round(float(found[1] / extent), 3)))
        closed = solid_skin(mesh)[1].all()
        if closed and what.startswith(('box', 'ball')) and '+' not in what:
            least.append(count)
    say(not faults, f'{number} views, {drawn} arrows: on the skin, along the solver\'s normals, to the viewer and not hidden; faults: {len(faults)} {faults[:5]}')
    say(min(least, default=9) >= 5, f'one closed body shows at least 5 arrows: {sorted(least)}')
    canvas.close()


def large():
    body = np.concatenate(list(rocket(4.).values()))
    print(len(body), 'triangles')
    tube = turned_body([(0, 0.), *((.5, y) for y in np.linspace(0, 3, 160)), (0, 3.)], 240)
    half = tube[tube.mean(axis=1)[:, 0] > 0]                                # cut open along its axis
    for name, mesh, opened in (('the rocket', body, False), ('the rocket drawn from inside', body[:, ::-1], False), ('half a tube', half, True), ('half a tube drawn from inside', half[:, ::-1], True)):
        begin = time.perf_counter()
        triangles, closed, normal = solid_skin(mesh)
        took = time.perf_counter() - begin
        for flip in (False, True):
            out = directions(triangles)[0] * (np.sign(normal) * np.where(flip & (np.abs(normal) == 2), -1, 1))[:, None]
            surface = TriangleSurface(mesh, flip_normals=flip)
            size = directions(triangles)[1]
            chosen = np.random.default_rng(3).permutation(len(triangles))[:4000]
            _d, _f, there, _i = surface.nearest(triangles[chosen].mean(axis=1), normal_hints=out[chosen])
            level = np.einsum('ij,ij->i', there, out[chosen])
            bad = float(size[chosen][level < 0].sum() / size[chosen].sum())
            say(bad < .02 and np.any(np.abs(normal) == 2) == opened, f'{name}{", flipped" if flip else ""}: {len(triangles)} triangles drawn in {took:.2f} s, {100 * bad:.2f} % of their area with another normal than the surface; a flip turns {100 * np.mean(np.abs(normal) == 2):.0f} %')


def time_():
    body = np.concatenate(list(rocket(4.).values()))
    canvas = canvas_of((1200, 900))
    put(canvas, body)

    def look():
        took = []
        for turn in range(6):
            canvas.axes.view_init(elev=20, azim=31 * turn)
            begin = time.perf_counter()
            canvas.draw()
            took.append(time.perf_counter() - begin)
        return float(np.median(took))

    plain = look()
    begin = time.perf_counter()
    canvas.show_normals(True)
    canvas.draw()
    first = time.perf_counter() - begin
    shown = look()
    say(shown < 1.6 * plain + .1, f'{len(canvas.model.group("body").geometry)} triangles: a view takes {plain:.3f} s, with normals {shown:.3f} s, the first one {first:.3f} s')
    canvas.close()


for part in parts:
    name, _, count = part.partition('=')
    begin = time.perf_counter()
    {'same': same, 'pixels': pixels, 'arrows': arrows, 'large': large, 'time': time_}[name](*([int(count)] if count else []))
    print(f'--- {part}: {time.perf_counter() - begin:.0f} s', flush=True)
print(f'=== {wrong} WRONG', flush=True)
from probe_kit import leave
leave(bool(wrong))
