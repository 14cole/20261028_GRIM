"""UPD-153: closed bodies whose sides share no corners. A CSV that points into them must not be followed, one on a fin must.

    parted_bodies.py CHECKOUT [random=N] [soup]         SEED

random  boxes, prisms, tubes, cones: every side with a mesh of its own, cracks of up to 0.05 percent between them, up to four fins of any
        size drawn either way, turned at random
soup    how long it takes when no triangle shares a corner with another
"""
import os
import sys
import time
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(tree), str(tree / 'tools/GHOST')]
import numpy as np
from GRIM_Backend.geometry.surface import TriangleSurface

rng, wrong = np.random.default_rng(int(os.environ.get('SEED', '1'))), 0


def say(right, text):
    global wrong
    wrong += not right
    print('right' if right else 'WRONG', text, flush=True)


def patch(place, across, along, crack=0.):
    """A mesh of its own on the surface place(u, v), for u and v from 0 to 1; the middle of the surface stays, its rims draw in by crack."""
    u, v = np.meshgrid(np.linspace(crack, 1. - crack, across + 1), np.linspace(crack, 1. - crack, along + 1), indexing='ij')
    p = place(u, v)
    a, b, c, d = p[:-1, :-1], p[1:, :-1], p[1:, 1:], p[:-1, 1:]
    faces = np.concatenate([np.stack([a, b, c], -2).reshape(-1, 3, 3), np.stack([a, c, d], -2).reshape(-1, 3, 3)])
    area = np.linalg.norm(np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0]), axis=1)
    return faces[area > 1e-12 * area.max()]


def outward(mesh, middle):
    """Drawn so that the normals point away from the middle of the (convex) body."""
    normal = np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0])
    back = np.einsum('ij,ij->i', normal, mesh.mean(axis=1) - middle) < 0
    mesh = mesh.copy()
    mesh[back] = mesh[back][:, ::-1]
    return mesh


def body():
    """Its sides, each a mesh of its own, and what it is."""
    some = lambda low=1, high=9: int(rng.integers(low, high))
    kind, high, wide = rng.choice(['box', 'prism', 'tube', 'cone']), rng.uniform(.5, 4.), rng.uniform(.4, 1.5)
    crack = float(rng.choice([0., 0., rng.uniform(0., .0005)]))
    if kind == 'box':
        size = np.array([wide, rng.uniform(.4, 1.5), high])
        sides = []
        for axis in range(3):
            for end in (0., 1.):
                def place(u, v, axis=axis, end=end):
                    p = np.zeros(u.shape + (3,))
                    p[..., axis], p[..., (axis + 1) % 3], p[..., (axis + 2) % 3] = end, u, v
                    return p * size
                sides.append(patch(place, some(), some(), crack))
        middle = size / 2
    else:
        count = {'prism': some(3, 9), 'tube': some(16, 60), 'cone': some(16, 60)}[kind]
        top = .1 * wide if kind == 'cone' else wide
        ring = lambda n, start=0.: 2 * np.pi * np.arange(n + 1) / n + start
        turn = ring(count)
        radius = lambda v: wide + (top - wide) * v

        def wall(first, last):
            def place(u, v):
                at = first + (last - first) * u
                return np.stack([radius(v) * np.cos(at), radius(v) * np.sin(at), high * v], -1)
            return place
        if kind == 'prism':
            sides = [patch(wall(a, b), 1, some(), crack) for a, b in zip(turn[:-1], turn[1:])]
        else:
            parts = some(1, 4)
            cuts = np.unique(np.linspace(0, count, parts + 1).astype(int))
            sides = [patch(wall(turn[a], turn[b]), b - a, some(), crack) for a, b in zip(cuts[:-1], cuts[1:])]
        for level, size in ((0., wide), (high, top)):
            edge = turn if kind == 'prism' or rng.random() < .4 else ring(some(12, 80), rng.uniform(0., .3))
            fan = np.stack([size * np.cos(edge), size * np.sin(edge), np.full(len(edge), level)], -1)
            sides.append(np.stack([fan[:-1], fan[1:], np.broadcast_to([0., 0., level], fan[1:].shape)], 1))
        middle = np.array([0., 0., high * (.3 if kind == 'cone' else .5)])
    return kind, crack, [outward(side, middle) for side in sides], middle


def random_(count):
    followed, missed, places, fins_seen, slowest = 0, 0, 0, 0, 0.
    for number in range(count):
        kind, crack, sides, middle = body()
        parts = list(sides)
        fins = []
        for _ in range(int(rng.integers(0, 5))):
            side = sides[int(rng.integers(len(sides)))]
            face = side[int(rng.integers(len(side)))]
            normal = np.cross(face[1] - face[0], face[2] - face[0]); normal /= np.linalg.norm(normal)
            along = face[1] - face[0]; along /= np.linalg.norm(along)
            foot, long, tall = face.mean(axis=0), rng.uniform(.1, 1.), rng.uniform(.15, 1.)
            if any(np.linalg.norm(foot - other[2]) < .4 for other in fins):         # two that nearly touch cover each other
                continue
            fin = patch(lambda u, v: foot + (u[..., None] - .5) * long * along + v[..., None] * tall * normal, int(rng.integers(1, 5)), int(rng.integers(1, 5)))
            fins.append((fin[:, ::-1] if rng.random() < .5 else fin, np.cross(along, normal), foot, along, long, tall, normal))
        mesh = np.concatenate(parts + [fin[0] for fin in fins])
        turn = np.linalg.qr(rng.normal(size=(3, 3)))[0]
        turn *= np.sign(np.linalg.det(turn))
        mesh = mesh[rng.permutation(len(mesh))] @ turn.T
        try:
            surface = TriangleSurface(mesh)
        except ValueError as problem:
            say(False, f'{number} {kind}: {problem}')
            continue
        began = time.perf_counter()
        for side in sides:                                                  # places in the middle of its triangles, not beside a fin's root
            chosen = side[rng.integers(len(side), size=6)]
            at = chosen.mean(axis=1)
            out = np.cross(chosen[:, 1] - chosen[:, 0], chosen[:, 2] - chosen[:, 0]); out /= np.linalg.norm(out, axis=1)[:, None]
            clear = np.all([np.abs((at - fin[2]) @ fin[1]) > 1e-3 for fin in fins], axis=0) if fins else np.ones(len(at), bool)
            for way in (1., -1.):
                _, _, normal, _ = surface.nearest(at @ turn.T, normal_hints=way * out @ turn.T)
                off = np.einsum('ij,ij->i', normal, out @ turn.T) < .99
                followed += int((off & clear).sum())
                if (off & clear).any():
                    print(f'      body {number} ({kind}, cracks {crack:.4f}, {len(sides)} sides, {len(fins)} fins): a CSV that points {"out" if way > 0 else "in"} gives the wrong side at {int((off & clear).sum())} places')
            places += int(clear.sum())
        for fin, across, foot, along, long, tall, normal_ in fins:
            at = foot + rng.uniform(-.4, .4, (6, 1)) * long * along + rng.uniform(.3, .9, (6, 1)) * tall * normal_
            distance, _, _, _ = surface.nearest(at @ turn.T)
            # Not where it goes through the body or another fin.
            inside = np.array([any(np.abs(np.einsum('ij,ij->i', other[0].mean(axis=1) - place, other[0].mean(axis=1) - place)).min() < 1e-4 for other in fins if other[0] is not fin) for place in at])
            hidden = np.array([convex_inside(place, sides) for place in at])
            use = ~inside & ~hidden
            for way in (1., -1.):
                _, _, normal, _ = surface.nearest(at @ turn.T, normal_hints=np.broadcast_to(way * across @ turn.T, at.shape))
                off = (normal @ (turn @ across)) * way < .99
                missed += int((off & use).sum())
                if (off & use).any():
                    print(f'      body {number} ({kind}, cracks {crack:.4f}): side {way:+.0f} of a fin {long:.2f} x {tall:.2f} is not followed at {int((off & use).sum())} places')
            fins_seen += int(use.sum())
        slowest = max(slowest, time.perf_counter() - began)
    say(not followed, f'{count} random bodies whose sides share no corners, {places} places on their skin: {followed} times a CSV gave the inside')
    say(not missed, f'{fins_seen} places on their fins: {missed} times one of the two sides did not count')
    print(f'      the slowest body took {slowest:.2f} s')


def convex_inside(place, sides):
    return all(np.dot(np.cross(side[0, 1] - side[0, 0], side[0, 2] - side[0, 0]), place - side[0, 0]) < 0 for side in sides) if len(sides) < 9 else False


def soup_():
    turn = 2 * np.pi * np.arange(101) / 100
    tube = patch(lambda u, v: np.stack([.1 * np.cos(2 * np.pi * u), .1 * np.sin(2 * np.pi * u), 2. * v], -1), 100, 100)
    ends = [np.stack([edge[:-1], edge[1:], np.broadcast_to([0., 0., level], edge[1:].shape)], 1) for level in (0., 2.) for edge in [np.stack([.1 * np.cos(turn), .1 * np.sin(turn), np.full(101, level)], -1)]]
    whole = outward(np.concatenate([tube, *ends]), np.array([0., 0., 1.]))
    loose = whole.mean(axis=1)[:, None] + (whole - whole.mean(axis=1)[:, None]) * .999
    for name, mesh in (('sharing corners', whole), ('sharing none', loose)):
        began = time.perf_counter()
        surface = TriangleSurface(mesh)
        made = time.perf_counter() - began
        chosen = mesh[rng.integers(len(mesh), size=5000)]
        at, out = chosen.mean(axis=1), np.cross(chosen[:, 1] - chosen[:, 0], chosen[:, 2] - chosen[:, 0])
        out /= np.linalg.norm(out, axis=1)[:, None]
        times, right = [], []
        for way in (1., -1.):
            began = time.perf_counter()
            _, _, normal, _ = surface.nearest(at, normal_hints=way * out)
            times.append(time.perf_counter() - began)
            right.append(float(np.mean(np.einsum('ij,ij->i', normal, out) > .99)))
        say(min(right) == 1. and max(times) < 30., f'{len(mesh)} triangles {name}, {len(np.unique(surface.open_piece)) - 1} open pieces: made in {made:.1f} s, 5,000 places that point out {times[0]:.2f} s, that point in {times[1]:.2f} s; on the skin {right}')


for part in sys.argv[2:] or ['random=300', 'soup']:
    word, _, value = part.partition('=')
    print('##', part, flush=True)
    globals()[word + '_'](*([int(value)] if value else []))
print(wrong, 'WRONG')
sys.exit(bool(wrong))
