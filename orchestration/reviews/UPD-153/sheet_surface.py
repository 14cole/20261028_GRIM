"""UPD-153: the surface of a mesh that has sheets, such as fins without thickness. No window.

    python sheet_surface.py CHECKOUT [PART ...]

nearest=N  N random meshes against a calculation of my own: flat, bent and folded sheets drawn from one side, from the other, from both
           or any way, alone, beside a body and with their root on it. Which side a direction from the CSV gives, also where faces meet
cracks     bodies whose faces do not share their corners: the inside is no side of a sheet
open       bodies with a hole, cut in half or open at the back: their inside is no side of a sheet
root       a line along the root of a fin, where it meets the body, and along a fold: the same however the fin is drawn
rounded    outward directions on a bent fin against the exact ones, drawn from above, from below and from both sides
time       a line of 10,000 points on the side that is not drawn, on a mesh with 500,000 triangles
"""
import os
import sys
import time
from pathlib import Path

import numpy as np

tree = Path(sys.argv[1]).resolve()
sys.path[1:1] = [str(tree), str(tree / 'tools/GHOST'), str(Path(__file__).resolve().parents[1] / 'UPD-093')]
from GRIM_Backend.assembly.line_points import Skin
from GRIM_Backend.geometry.surface import TriangleSurface
from rocket import rocket

parts, wrong = sys.argv[2:] or ['nearest=300', 'cracks', 'open', 'root', 'rounded', 'time'], 0


def say(right, text):
    global wrong
    wrong += not right
    print('right' if right else 'WRONG', text, flush=True)


def grid(across, along, place):
    """Triangles of a sheet with across x along cells, where place(u, v) gives its points."""
    u, v = np.meshgrid(np.linspace(0, 1, across + 1), np.linspace(0, 1, along + 1), indexing='ij')
    at = place(u, v)
    a, b, c, d = at[:-1, :-1], at[1:, :-1], at[1:, 1:], at[:-1, 1:]
    return np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([a, c, d], 2).reshape(-1, 3, 3)])


def box(low, high):
    x, y, z = zip(low, high)
    corners = np.array([[a, b, c] for a in x for b in y for c in z], float)
    sides = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array([corners[list(t)] for a, b, c, d in sides for t in ((a, b, c), (a, c, d))])


def feet(point, mesh):
    """The nearest place on each triangle: inside it, or on one of its sides."""
    a, b, c = mesh[:, 0], mesh[:, 1], mesh[:, 2]
    normal = np.cross(b - a, c - a)
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    flat = point - np.einsum('ij,ij->i', point - a, normal)[:, None] * normal
    inside = np.all([np.einsum('ij,ij->i', np.cross(q - p, flat - p), normal) >= 0 for p, q in ((a, b), (b, c), (c, a))], axis=0)
    best, place = np.where(inside, np.linalg.norm(point - flat, axis=1), np.inf), flat.copy()
    for p, q in ((a, b), (b, c), (c, a)):
        way = q - p
        on = p + np.clip(np.einsum('ij,ij->i', point - p, way) / np.einsum('ij,ij->i', way, way), 0, 1)[:, None] * way
        off = np.linalg.norm(point - on, axis=1)
        nearer = off < best
        best[nearer], place[nearer] = off[nearer], on[nearer]
    return best, place, normal


def turned(rng):
    q = np.linalg.qr(rng.normal(size=(3, 3)))[0]
    return q * np.sign(np.linalg.det(q))


def nearest_(number):
    rng = np.random.default_rng(int(os.environ.get('SEED', '1')))
    faults, asked, on_edges, count = {}, 0, 0, {}
    for turn in range(number):
        shape = str(rng.choice(['flat', 'bent', 'folded']))
        bend = {'flat': lambda u: 0 * u, 'bent': lambda u: .12 * np.sin(2.5 * u), 'folded': lambda u: .5 * np.maximum(u - .5, 0)}[shape]
        sheet = grid(int(rng.integers(1, 5)) * 2, int(rng.integers(1, 5)), lambda u, v: np.stack([u - .5, 1.4 * v - .7, bend(u)], -1))
        drawn = str(rng.choice(['one side', 'the other', 'both sides', 'any way']))
        if drawn == 'the other':
            sheet = sheet[:, ::-1]
        elif drawn == 'both sides':
            sheet = np.concatenate([sheet, sheet[:, ::-1]])
        elif drawn == 'any way':
            back = rng.random(len(sheet)) < .4
            sheet[back] = sheet[back][:, ::-1]
        beside = str(rng.choice(['alone', 'a body beside it', 'its root on a body']))
        body = {'alone': np.zeros((0, 3, 3)), 'a body beside it': box((-.5, -.7, -1.6), (.5, .7, -.9)),
                'its root on a body': box((-1.2, -.7, -.6), (-.5, .7, .6))}[beside]
        way, size, shift = turned(rng), float(rng.choice([.01, 1., 40.])), rng.normal(size=3)
        mesh = np.concatenate([sheet, body]) @ way.T * size + shift * size
        order = rng.permutation(len(mesh))
        is_body = (np.arange(len(mesh)) >= len(sheet))[order]
        mesh = mesh[order]
        surface = TriangleSurface(mesh)
        # Points on a face, on a side that two faces share, at the root, and above or below them.
        corners = mesh[rng.integers(len(mesh), size=40)]
        weight = rng.dirichlet(np.ones(3), size=40)
        weight[:15, 2] = 0.
        points = np.einsum('ij,ijk->ik', weight / weight.sum(axis=1)[:, None], corners)
        points += (rng.random(40) < .5)[:, None] * rng.normal(size=(40, 3)) * .01 * size
        hints = rng.normal(size=(40, 3))
        own = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        own /= np.linalg.norm(own, axis=1)[:, None]
        near_normal = rng.random(40) < .7
        hints[near_normal] = (own * rng.choice([-1., 1.], size=40)[:, None] + .3 * hints)[near_normal]
        off, places, facing, _faces = surface.nearest(points, normal_hints=hints)
        for index, point in enumerate(points):
            best, place, normal = feet(point, mesh)
            tied = np.flatnonzero(best <= best.min() + 1e-9 * size)
            hint = hints[index] / np.linalg.norm(hints[index])
            seen = [normal[k] for k in tied] + [-normal[k] for k in tied if not is_body[k]]       # both sides of a sheet are out
            kind = 'faces meet' if len({tuple(np.round(n * np.sign(n @ np.array([1, .3, .1])), 6)) for n in seen}) > 1 else 'one face'
            count[kind] = count.get(kind, 0) + 1
            wanted = max(n @ hint for n in seen)
            asked += 1
            if ((best > best.min() + 1e-14 * size) & (best <= best.min() + 1e-9 * size)).any():
                continue                        # nearly as near, but not quite: the nearest face alone counts, or both
            right = (abs(off[index] - best.min()) < 1e-9 * size and np.linalg.norm(places[index] - point) < best.min() + 1e-9 * size
                     and max(n @ facing[index] for n in seen) > 1 - 1e-6 and facing[index] @ hint > wanted - 1e-6)
            if not right:
                key = (kind, drawn, beside, shape)
                faults.setdefault(key, []).append((turn, round(float(facing[index] @ hint), 3), round(float(wanted), 3)))
    say(not faults, f'{number} random meshes, {asked} places {count}: {sum(map(len, faults.values()))} told wrong')
    for key, found in sorted(faults.items(), key=lambda item: -len(item[1]))[:14]:
        print('     ', *key, len(found), 'for example mesh, alignment with the CSV, best alignment:', found[0])


def cracks_():
    """A box whose sides are divided differently, so that they have no corners in common along them."""
    def side(across, along, corner, u, v):
        corner, u, v = (np.array(each, float) for each in (corner, u, v))
        return grid(across, along, lambda s, t: corner + s[..., None] * u + t[..., None] * v)
    cracked = np.concatenate([
        side(3, 4, (-.5, -.5, .5), (1, 0, 0), (0, 1, 0)), side(2, 5, (-.5, -.5, -.5), (0, 1, 0), (1, 0, 0)),
        side(5, 3, (.5, -.5, -.5), (0, 1, 0), (0, 0, 1)), side(4, 2, (-.5, -.5, -.5), (0, 0, 1), (0, 1, 0)),
        side(2, 3, (-.5, .5, -.5), (0, 0, 1), (1, 0, 0)), side(3, 5, (-.5, -.5, -.5), (1, 0, 0), (0, 0, 1))])
    whole = box((-.5, -.5, -.5), (.5, .5, .5))
    hull = np.concatenate([value for key, value in rocket(.5).items() if key in ('nose', 'tube')])
    middle = hull.mean(axis=1)
    # The tube of a rocket in two pieces whose rings do not meet: 1e-3 of the radius apart.
    split = np.concatenate([hull[middle[:, 1] > .2], hull[middle[:, 1] <= .2] * [.999, 1., .999]])
    for name, mesh, spot, out in (('a closed box', whole, (.1, .2, .5), (0, 0, 1)), ('a box whose sides are divided differently', cracked, (.1, .2, .5), (0, 0, 1)),
                                  ('a rocket in two pieces with a small step between them', split, (.1, .5, 0.), (1, 0, 0))):
        surface, out = TriangleSurface(mesh), np.array(out, float)
        spot = surface.nearest(np.array([spot]))[1]
        given = [surface.nearest(spot, normal_hints=np.array([way * out]))[2][0] @ out for way in (1., -1.)]
        report = surface.open_piece if hasattr(surface, 'open_piece') else None
        print(f'      {name}: {len(mesh)} triangles, {0 if report is None else len(set(report[report >= 0].tolist()))} open pieces, '
              f'the direction out of the surface times the one from outside, for a CSV that points out and one that points in: {given[0]:.3f} {given[1]:.3f}')
        say(min(given) > .9, f'{name}: its inside is not a side')


def open_():
    parts_ = rocket(.5)
    hull = np.concatenate([parts_['nose'], parts_['tube']])
    middle = hull.mean(axis=1)
    side = np.linalg.norm(middle[:, [0, 2]], axis=1)
    tube = hull[(middle[:, 1] < .9) & (middle[:, 1] > -1.2) & (side > .095)]
    for name, mesh, inside in (('a rocket without its back', hull[middle[:, 1] > -1.2], False), ('its nose alone', hull[middle[:, 1] > .95], False),
                               ('the half at x > 0', hull[middle[:, 0] > 0], False), ('its tube, open at both ends', tube, False),
                               ('a rocket with a door missing', hull[~((middle[:, 0] > .05) & (abs(middle[:, 1]) < .12))], False),
                               ('a ring as long as a tenth of its diameter', grid(24, 1, lambda u, v: np.stack([np.cos(2 * np.pi * u), .2 * v, np.sin(2 * np.pi * u)], -1)), None),
                               ('a dish a tenth as deep as it is wide', grid(12, 12, lambda u, v: np.stack([2 * u - 1, 2 * v - 1, .1 * ((2 * u - 1) ** 2 + (2 * v - 1) ** 2)], -1)), None)):
        spots = np.random.default_rng(2).choice(len(mesh), 60)
        spread = np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0])
        spread /= np.linalg.norm(spread, axis=1)[:, None]
        surface = TriangleSurface(mesh)
        into = np.einsum('ij,ij->i', surface.nearest(mesh[spots].mean(axis=1), normal_hints=-spread[spots])[2], spread[spots])
        both = float((into < 0).mean())
        if inside is None:
            print(f'      {name}: its other side counts at {both:.0%} of the places')
        else:
            say(both == 0, f'{name}: a CSV that points into it is not followed ({both:.0%} of the places on the inside)')


def root_():
    """A line where faces meet, with the direction of one of them in the CSV."""
    import tempfile
    from GRIM_Backend.assembly.line_points import lay_line, read_lines
    folder = Path(tempfile.mkdtemp())
    body = box((-.5, -1., -.5), (.5, 1., 0.))
    upright = grid(2, 4, lambda u, v: np.stack([0 * u, v - .5, .4 * u], -1))
    into = grid(2, 4, lambda u, v: np.stack([0 * u, v - .5, .5 * u - .1], -1))                  # its root is inside the body
    bent = grid(2, 4, lambda u, v: np.stack([np.where(u > .5, 1.732 * (u - .5), 0.), v - .5, np.where(u > .5, .5 + (u - .5), u)], -1))      # 60 deg from upright
    for name, fin, solid, at, ways in (
            ('the root of a fin on a body', upright, body, (0., 0.), ((1, 0, 0), (-1, 0, 0), (0, 0, 1))),
            ('the root of a fin that goes into a body', into, body, (0., 0.), ((1, 0, 0), (-1, 0, 0), (0, 0, 1))),
            ('a fold of 60 deg', bent, body[:0], (0., .5), ((1, 0, 0), (-1, 0, 0), (.5, 0, -.866), (-.5, 0, .866)))):
        for way in ways:
            (folder / 'line.csv').write_text('x,y,z,nx,ny,nz\n' + ''.join(f'{at[0]},{y},{at[1]},{way[0]},{way[1]},{way[2]}\n' for y in (-.4, 0., .4)))
            found = {}
            for drawn, mesh in (('one side', fin), ('the other', fin[:, ::-1]), ('both sides', np.concatenate([fin, fin[:, ::-1]]))):
                laid = lay_line(read_lines(folder / 'line.csv')[0], Skin(TriangleSurface(np.concatenate([mesh, solid]))), scale=1., limit=.01)
                found[drawn] = np.unique(laid.outward.reshape(-1, 3).round(3) + 0., axis=0).tolist()
            say(len({str(each) for each in found.values()}) == 1, f'{name}, the CSV says {way}: ' + ', '.join(f'drawn from {key} {each}' for key, each in found.items()))


def rounded_():
    """A bent fin, x across it and y along it, and the exact directions out of the round shape."""
    height, slope = lambda x: .1 * np.sin(.5 * np.pi * x), lambda x: .05 * np.pi * np.cos(.5 * np.pi * x)
    fin = grid(12, 1, lambda u, v: np.stack([2 * u, v, height(2 * u)], -1))
    rng = np.random.default_rng(3)
    x, y = rng.uniform(.2, 1.8, 400), rng.uniform(.1, .9, 400)
    points = np.stack([x, y, height(x)], 1)
    up = np.stack([-slope(x), 0 * x, 1 + 0 * x], 1)
    up /= np.linalg.norm(up, axis=1)[:, None]
    found = {}
    for name, mesh in (('above', fin), ('below', fin[:, ::-1]), ('both sides', np.concatenate([fin, fin[:, ::-1]])), ('both, back first', np.concatenate([fin[:, ::-1], fin]))):
        for side in (1., -1.):
            skin = Skin(TriangleSurface(mesh))
            out = skin.outward(points, side * up, limit=.01)
            found[name, side] = np.degrees(np.arccos(np.clip(np.einsum('ij,ij->i', out, side * up), -1, 1)))
            flat = np.degrees(np.arccos(np.clip(np.einsum('ij,ij->i', skin.nearest(points, side * up)[1], side * up), -1, 1)))
            print(f'      drawn from {name}, the CSV points {"up" if side > 0 else "down"}: off by {found[name, side].mean():.3f} deg on average, up to {found[name, side].max():.3f}; '
                  f'the flat triangles are off by {flat.mean():.3f}, up to {flat.max():.3f}')
    say(max(each.max() for each in found.values()) < 3., 'always on the side that the CSV gives')
    say(max(each.max() for each in found.values()) < 1.2 * found['above', 1.].max() + .05, 'as good however it is drawn')


def time_():
    fin = grid(500, 500, lambda u, v: np.stack([0 * u, v, u], -1))
    tick = time.perf_counter()
    surface = TriangleSurface(fin)
    made = time.perf_counter() - tick
    points = np.stack([np.zeros(10000), np.linspace(.01, .99, 10000), np.full(10000, .5)], 1)
    for side in (1., -1.):
        tick = time.perf_counter()
        out = surface.nearest(points, normal_hints=np.tile([side, 0., 0.], (10000, 1)))[2]
        print(f'      {len(fin)} triangles, made in {made:.2f} s: 10,000 places on side {side:+.0f} took {time.perf_counter() - tick:.2f} s')
        say(np.all(out[:, 0] * side > .999), f'the side {side:+.0f} of a large fin')


for part in parts:
    name, _, number = part.partition('=')
    print('##', part)
    {'nearest': lambda: nearest_(int(number or 300)), 'cracks': cracks_, 'open': open_, 'root': root_, 'rounded': rounded_, 'time': time_}[name]()
print(f'{wrong} WRONG')
sys.exit(bool(wrong))
