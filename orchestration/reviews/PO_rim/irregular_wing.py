"""A swept wing in meshes of irregular triangles against the same wing in straight strips: irregular_wing.py CHECKOUT [GHZ] [sweep=DEGREES] [seeds=N]

The wing has a section with a round front edge and a sharp rear edge, 16 in from front to rear, 24 in span, and flat ends in the plane of the flight. Its skin
is straight along the span, so that strips from end to end are exact, and at both rims the triangles of an irregular mesh lean from the skin. The points
lie on the true skin; both meshes have the same rims. The meshes differ by a few degrees at single edges inside, as real ones do. Said is how far the estimate
of the irregular ones is from that of the strips, near the nose (azimuth 0, +x) and all around, at elevations 0, 3 and 10, where the return is within
40 dB of the strongest one. Without bounces.
"""
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
root = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(root / 'tools/GHOST'), str(root)]
import numpy as np
from scipy.spatial import Delaunay

GHZ = next((float(part) for part in sys.argv[2:] if '=' not in part), 3.)
given = dict(part.split('=') for part in sys.argv[2:] if '=' in part)
SWEEP, SEEDS = math.radians(float(given.get('sweep', 35))), int(given.get('seeds', 3))
INCH, CHORD, SPAN = .0254, 16., 24.
ALONG = np.array([-math.sin(SWEEP), math.cos(SWEEP), 0.])
LENGTH = SPAN / math.cos(SWEEP)


def section(s):
    """Points of the section for s from 0 (rear edge, over the top, front at 1) to 2 (rear edge again, below)."""
    s = np.asarray(s, float)
    c = np.abs(1 - s) ** 2                                                            # from front to rear, finer at the front
    half = 5 * .12 * CHORD * (.2969 * np.sqrt(c) - .126 * c - .3516 * c ** 2 + .2843 * c ** 3 - .1036 * c ** 4)
    return np.stack([CHORD * (.5 - c), 0 * c, np.where(s <= 1, half, -half)], -1)


def nodes():
    """Values of s at the rims: bends of at most 7.5 degrees, sides of at most 0.8 in."""
    fine = np.linspace(0, 1, 4001)
    p = section(fine)
    step = np.diff(p, axis=0)
    long = np.concatenate([[0], np.cumsum(np.linalg.norm(step, axis=1))])
    way = np.unwrap(np.arctan2(step[:, 2], step[:, 0]))
    turn = np.concatenate([[0], np.cumsum(np.abs(np.diff(way, prepend=way[0])))])
    measure = np.concatenate([[0], np.cumsum(np.maximum(np.diff(long) / .8, np.diff(turn) / math.radians(7.5)))])
    count = math.ceil(measure[-1])
    half = np.interp(np.linspace(0, measure[-1], count + 1), measure, fine)
    return np.concatenate([half, 2 - half[-2::-1]])


def caps(rim, turned):
    """A flat end between the upper and the lower side; the rear edge is the first and the last point."""
    n = len(rim) // 2
    upper, lower, out = rim[:n + 1], rim[:n - 1:-1], []
    for i in range(n):
        out += [(upper[i], upper[i + 1], lower[i + 1]), (upper[i], lower[i + 1], lower[i])]
    out = np.array([t for t in out if np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) > 1e-9])
    return out[:, ::-1] if turned else out


def strips():
    rim = section(nodes())
    far = rim + LENGTH * ALONG
    skin = [t for i in range(len(rim) - 1) for t in ((rim[i], rim[i + 1], far[i + 1]), (rim[i], far[i + 1], far[i]))]
    return np.concatenate([np.array(skin), caps(rim, False)[:, ::-1], caps(far, False)])


def irregular(seed):
    draw = np.random.default_rng(seed)
    s = nodes()
    fine = np.linspace(0, 2, 8001)
    p = section(fine)
    step = np.diff(p, axis=0)
    slide = p @ ALONG
    wide = np.concatenate([[0], np.cumsum(np.sqrt(np.maximum((step ** 2).sum(1) - np.diff(slide) ** 2, 0)))])      # the skin rolled out flat
    flat = lambda s, v: np.stack([np.interp(s, fine, wide), v + np.interp(s, fine, slide)], -1)
    rim = section(s)
    side = np.linalg.norm(np.diff(rim, axis=0), axis=1)
    near = np.concatenate([[side[0]], np.minimum(side[1:], side[:-1]) * .5 + np.maximum(side[1:], side[:-1]) * .5, [side[-1]]])
    where, edge = [np.stack([s, np.zeros_like(s)], -1), np.stack([s, np.full_like(s, LENGTH)], -1)], [np.zeros(len(s), int), np.ones(len(s), int)]
    for i in range(len(s)):
        count = max(2, round(LENGTH / (.9 * near[i])))
        v = (np.arange(1, count) + (.5 * (i % 2) if 0 < i < len(s) - 1 else 0) - .25 * (0 < i < len(s) - 1)) * LENGTH / count
        ends = i in (0, len(s) - 1)
        if ends:                                                                      # the rear edge: the same points from above and below
            v = np.arange(1, count) * LENGTH / count
            at = np.full(len(v), s[i])
        else:
            v = v + draw.uniform(-.28, .28, len(v)) * near[i]
            at = s[i] + draw.uniform(-.28, .28, len(v)) * (s[min(i + 1, len(s) - 1)] - s[i - 1]) / 2
        keep = (v > .3 * near[i]) & (v < LENGTH - .3 * near[i])
        where.append(np.stack([at[keep], v[keep]], -1))
        edge.append(np.full(keep.sum(), 2))
    where, edge = np.concatenate(where), np.concatenate(edge)
    corners = Delaunay(flat(where[:, 0], where[:, 1])).simplices
    on = edge[corners]
    corners = corners[~((on == 0).all(1) | (on == 1).all(1))]
    points = section(where[:, 0]) + where[:, 1:] * ALONG
    skin = points[corners]
    plane = flat(where[:, 0], where[:, 1])[corners]
    area = np.cross(plane[:, 1] - plane[:, 0], plane[:, 2] - plane[:, 0])
    skin = np.where(area[:, None, None] > 0, skin, skin[:, ::-1])[np.abs(area) > 1e-9]
    far = rim + LENGTH * ALONG
    return np.concatenate([skin, caps(rim, False)[:, ::-1], caps(far, False)])


def closed(mesh):
    point = np.unique(mesh.reshape(-1, 3).round(5), axis=0, return_inverse=True)[1].reshape(-1, 3)
    sides = np.concatenate([point[:, [0, 1]], point[:, [1, 2]], point[:, [2, 0]]])
    key = lambda pair: pair[:, 0] * (point.max() + 1) + pair[:, 1]
    return len(np.unique(key(sides))) == len(sides) and set(key(sides)) == set(key(sides[:, ::-1])), np.einsum('ij,ij->', mesh[:, 0], np.cross(mesh[:, 1], mesh[:, 2])) / 6


AZIMUTHS, ELEVATIONS = np.concatenate([np.arange(-180, -10, 1.), np.arange(-10, 10.01, .25), np.arange(11, 180, 1.)]), (0., 3., 10.)


def one(job):
    from GRIM_Backend.po.calculation import mesh_estimate as m
    seed, elevation = job
    mesh = (strips() if seed == 0 else irregular(seed)) * INCH
    az, el = np.radians(AZIMUTHS), math.radians(elevation)
    looks = np.stack([math.cos(el) * np.cos(az), math.cos(el) * np.sin(az), math.sin(el) * np.ones_like(az)], 1)
    shape = m.MeshShape(mesh)
    return job, np.abs(m.MeshBody(shape, bounces=1).fields(looks, [GHZ], workers=1)[:, 0, :2]), len(mesh), len(shape.edges)


if __name__ == '__main__':
    for seed in range(SEEDS + 1):
        mesh = strips() if seed == 0 else irregular(seed)
        good, volume = closed(mesh)
        if not good or volume < 0:
            print('mesh', seed, 'is not closed' if not good else 'is inside out', volume)
    jobs = [(seed, el) for el in ELEVATIONS for seed in range(SEEDS + 1)]
    with ProcessPoolExecutor(int(given.get('workers', 4))) as pool:
        done = {row[0]: row[1:] for row in pool.map(one, jobs)}
    level = lambda field: 10 * np.log10(4 * np.pi * np.maximum(field, 1e-9) ** 2)
    nose, shares = np.abs(AZIMUTHS) <= 10, []
    print(f'{GHZ:g} GHz, swept by {math.degrees(SWEEP):g} degrees; irregular triangles less strips in dB, VV and HH together')
    for el in ELEVATIONS:
        right = done[0, el][0]
        for seed in range(1, SEEDS + 1):
            found, count, edges = done[seed, el]
            off = level(found) - level(right)
            strong = np.maximum(found, right) > right.max() / 100
            line = f'elevation {el:4g}, mesh {seed} ({count} triangles, {edges} edges; strips {done[0, el][1]}, {done[0, el][2]}): '
            for name, part in (('near the nose', nose), ('all around', np.ones_like(nose))):
                some = off[part][strong[part]]
                line += f'{name} mean {some.mean():+5.2f}, largest {np.abs(some).max():5.2f}, within 1 dB {100 * (np.abs(some) < 1).mean():3.0f}%, within 3 dB {100 * (np.abs(some) < 3).mean():3.0f}% | '
                shares.append((name, *some))
            print(line[:-3])
    for name in ('near the nose', 'all around'):
        every = np.concatenate([row[1:] for row in shares if row[0] == name])
        print(f'=== {name}: mean {every.mean():+.2f}, within 1 dB {100 * (np.abs(every) < 1).mean():.0f}%, within 3 dB {100 * (np.abs(every) < 3).mean():.0f}%, rms {math.sqrt((every ** 2).mean()):.2f} dB')
