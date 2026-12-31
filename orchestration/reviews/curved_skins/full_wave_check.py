"""full_wave_check.py CHECKOUT RWG_FOLDER [RADIUS=.03] [ANGLE=15] [GHZ=10] [B=.003] [SIZE=.0036] [AT=.5,-1]

The exact answers of exact_round.py for a small part on a cone and on the tube behind it, held against a full-wave solution that shares nothing with them: the whole body with a real metal half sphere of
the radius B (0.1 wavelengths) less the same mesh without it, by the moment method of orchestration/cross_review/results/fifth_round/scripts/po (mom.py, rwg.c; RWG functions, electric field equation).
RWG_FOLDER holds mom.py with rwg.so. The cone has this half angle, the tube is 2.5 wavelengths long and flat at its end. AT: a share of the cone from its tip, or, negative, wavelengths behind the bend.
SIZE: side of a triangle. About a minute for each place with 8,000 unknowns."""
import os, sys, time
import numpy as np
from scipy.spatial import Delaunay
tree = os.path.abspath(sys.argv[1]); opt = dict(a.split('=') for a in sys.argv[3:] if '=' in a); here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [tree, tree + '/tools/GHOST', here, here + '/../UPD-264', os.path.abspath(sys.argv[2])]; sys.dont_write_bytecode = True
from exact import half_sphere
from exact_round import currents, panels, small_part
from mom import Mom
from ghost_backend.assembly.line_expansion import _pol_unit_vectors
R, lean, ghz, b, size = float(opt.get('RADIUS', .03)), np.radians(float(opt.get('ANGLE', 15))), float(opt.get('GHZ', 10)), float(opt.get('B', .003)), float(opt.get('SIZE', .0036))
wave = .299792458 / ghz; k0 = 2 * np.pi / wave; slant, tall, low = R / np.sin(lean), R / np.tan(lean), -2.5 * wave; dice = np.random.default_rng(1)


def around(centre, inner=7):
    """Corners in the unrolled skin around the part: in its circle, on it, and in rings that grow coarser away from it."""
    step = b * np.pi / 2 / inner; out = [np.zeros((1, 2))]; r, grow = b, step
    for i in range(1, inner + 1): n = max(6, int(round(2 * np.pi * b * np.sin(np.pi / 2 * i / inner) / step))); a = 2 * np.pi * (np.arange(n) + .5 * (i % 2)) / n; out.append(b * i / inner * np.c_[np.cos(a), np.sin(a)])
    while grow < size: grow = min(size, 1.25 * grow); r += grow * .87; n = int(round(2 * np.pi * r / grow)); a = 2 * np.pi * (np.arange(n) + dice.random()) / n; out.append(r * np.c_[np.cos(a), np.sin(a)])
    return np.concatenate(out) + centre, r


def fill(points, images, keep):
    """Triangles between points of a plane that repeats itself: ``images`` move the points to the neighboring periods, ``keep`` takes one period by the middles."""
    copies = np.concatenate([move(points) for move in images]); t = Delaunay(copies).simplices; t = t[keep(copies[t].mean(1))]; return t % len(points)


def mesh(place):
    """Triangles of the body, which of its corners lie in the part's circle, and the part's middle and normal."""
    n = int(round(2 * np.pi * R / size)); turn = 2 * np.pi * np.arange(n) / n; on_cone = place > 0; spot = np.array([place * slant, 0.]) if on_cone else np.array([-place * wave, 0.]); near, reach = around(spot)
    wide = np.sin(lean); rows = [np.zeros((1, 2))]; r = slant
    rim = slant * np.c_[np.cos(turn * wide), np.sin(turn * wide)]; count = int(round(slant / (size * .87)))
    for i in range(1, count): r = slant * i / count; m = max(5, int(round(2 * np.pi * r * wide / size))); a = 2 * np.pi * (np.arange(m) + dice.random()) / m * wide; rows.append(r * np.c_[np.cos(a), np.sin(a)])
    cone = np.concatenate(rows); a = np.arctan2(cone[:, 1], cone[:, 0]); there = np.hypot(cone[:, 0], cone[:, 1])
    def away(p, period): return np.min([np.linalg.norm(p - spot, axis=1), *[np.linalg.norm(move(p) - spot, axis=1) for move in period]], axis=0) > reach + .55 * size
    spin = lambda q: (lambda p: p @ np.array([[np.cos(q), np.sin(q)], [-np.sin(q), np.cos(q)]])); period = [spin(2 * np.pi * wide), spin(-2 * np.pi * wide)]
    if on_cone: cone = cone[(away(cone, period)) | (there == 0)]
    cone = np.concatenate([rim, cone, *([near] if on_cone else [])]); centre = np.pi * wide if not on_cone else 0.
    def in_cone(p): q = np.arctan2(p[:, 1], p[:, 0]); return (q >= -np.pi * wide + 1e-9) & (q < np.pi * wide + 1e-9)
    t_cone = fill(cone, [spin(-2 * np.pi * wide), lambda p: p, spin(2 * np.pi * wide)], in_cone)
    lift = lambda p: (lambda r, f: np.c_[r * wide * np.cos(f), r * wide * np.sin(f), tall - r * np.cos(lean)])(np.hypot(p[:, 0], p[:, 1]), np.arctan2(p[:, 1], p[:, 0]) / wide)
    long = -low; count = int(round(long / (size * .87))); rows = []
    for i in range(1, count): rows.append(np.c_[np.full(n, long * i / count), R * (turn + dice.random() * 2 * np.pi / n)])
    tube = np.concatenate(rows); shift = [lambda p: p + [0, 2 * np.pi * R], lambda p: p - [0, 2 * np.pi * R]]
    if not on_cone: tube = tube[away(tube, shift)]
    ends = [np.c_[np.full(n, x), R * turn] for x in (0., long)]; tube = np.concatenate([*ends, tube, *([near] if not on_cone else [])]); t_tube = fill(tube, [lambda p: p, *shift], lambda p: (p[:, 1] >= -np.pi * R + 1e-9) & (p[:, 1] < np.pi * R + 1e-9))
    round_ = lambda p: np.c_[R * np.cos(p[:, 1] / R), R * np.sin(p[:, 1] / R), -p[:, 0]]
    rows = [R * np.c_[np.cos(turn), np.sin(turn)], np.zeros((1, 2))]; count = int(round(R / (size * .87)))
    for i in range(1, count): m = max(5, int(round(2 * np.pi * R * i / count / size))); a = 2 * np.pi * (np.arange(m) + dice.random()) / m; rows.append(R * i / count * np.c_[np.cos(a), np.sin(a)])
    disc = np.concatenate(rows); t_disc = Delaunay(disc).simplices
    pieces = [(lift(cone), t_cone), (round_(tube), t_tube), (np.c_[disc, np.full(len(disc), low)], t_disc)]
    skin, plane, t = (lift, cone, t_cone) if on_cone else (round_, tube, t_tube); normal = np.array([np.cos(lean), 0, np.sin(lean)]) if on_cone else np.array([1., 0, 0]); middle = skin(spot[None])[0]; along = np.array([np.sin(lean), 0, -np.cos(lean)]) if on_cone else np.array([0, 0, -1.])
    start = len(plane) - len(near); inside = np.linalg.norm(near - spot, axis=1) < b * (1 - 1e-6); dome = pieces[0 if on_cone else 1][0].copy(); q = near[inside] - spot; r = np.hypot(q[:, 0], q[:, 1]); up = np.pi / 2 * r / b; flat = q / np.maximum(r, 1e-30)[:, None]
    dome[start + np.flatnonzero(inside)] = middle + b * (np.sin(up)[:, None] * (flat[:, :1] * along + flat[:, 1:] * np.array([0, 1., 0])) + np.cos(up)[:, None] * normal); answer = []
    def outward(i, plain):
        """Which triangles have to be turned so that they face out."""
        away = np.tile([0, 0, -1.], (len(plain), 1)) if i == 2 else plain.mean(1) * [1, 1, 0]
        return np.einsum('ij,ij->i', np.cross(plain[:, 1] - plain[:, 0], plain[:, 2] - plain[:, 0]), away) < 0
    for own in (None, dome):
        both = []
        for i, (p, t) in enumerate(pieces):
            turned = outward(i, p[t]); s = (own if own is not None and i == (0 if on_cone else 1) else p)[t]; s[turned] = s[turned][:, ::-1]; both.append(s)
        answer.append(np.concatenate(both))
    return *answer, middle, normal


if __name__ == '__main__':
    thetas, turns = np.array([1., 3, 6, 10, 15, 20, 30, 45, 60, 75]), np.array([0., 45, 90]); T, A = np.meshgrid(np.radians(thetas), np.radians(turns), indexing='ij'); looks = np.stack([np.sin(T) * np.cos(A), np.sin(T) * np.sin(A), np.cos(T)], -1).reshape(-1, 3); v, h = _pol_unit_vectors(looks)
    aspects = np.arange(0., 90.1, 1.); real = np.array(half_sphere(b, [], ghz, aspects)[:2]); s = np.sin(np.radians(aspects)); tiny = np.array([2 * s ** 2 + 1, 1 - s ** 2]) * (k0 * b) ** 3 / k0
    print(f'cone of radius {R:g} m ({R / wave:.2g} wavelengths) and {np.degrees(lean):g} degrees, {ghz:g} GHz, half sphere of {b / wave:.2g} wavelengths; a tiny one\'s formula is off by {20 * np.log10(abs(real[0] / tiny[0]).min()):+.1f} to {20 * np.log10(abs(real[0] / tiny[0]).max()):+.1f} dB (VV) at this size, taken into account')
    worst = []
    for place in [float(x) for x in opt.get('AT', '.5,-1').split(',')]:
        start = time.time(); clean, domed, middle, normal = mesh(place); fields = []
        for tri in (clean, domed): m = Mom(tri, ghz, threads=2, most=9500); assert m.open == 0, m.open; fields.append(m.fields(looks, v, h)); unknowns = m.N; del m
        wave_by_wave = fields[1] - fields[0]; r, z = np.hypot(*middle[:2]), middle[2]
        line = panels([(0, tall), (R, 0), (R, low), (0, low)], wave, fine=[(r, z)]); f, _ = currents(line, ghz, thetas, [(r, z)], np.radians(-turns)); exact = small_part(f)[0].reshape(-1, 3)[:, :2] * (k0 * b) ** 3 / k0
        rise = np.degrees(np.arcsin(np.clip(looks @ normal, -1, 1))); size_of = np.interp(90 - rise, aspects, abs(real[0] / tiny[0])); exact = exact * size_of[:, None]; level = lambda x: 20 * np.log10(np.abs(x) + 1e-30) + 10 * np.log10(4 * np.pi)
        print(f'part at {"half" if place == .5 else format(place, "g")} {"of the cone" if place > 0 else "wavelengths (behind the bend)"}: {len(clean)} triangles, {unknowns} unknowns, {time.time() - start:.0f} s; levels in dBsm, full wave / exact_round (difference)')
        for a, turn in enumerate(turns):
            for p, name in enumerate(('E in the plane of look and axis', 'E square to it')):
                x, y = level(wave_by_wave[a::len(turns), p]), level(exact[a::len(turns), p]); print(f'   {turn:2.0f} degrees around, {name:32s}' + ' '.join(f'{t:g}:{i:.1f}/{j:.1f}({i - j:+.1f})' for t, i, j in zip(thetas, x, y)))
                strong = y > level(exact).max() - 20; worst += list(abs(x - y)[strong])
    print(f'looks within 20 dB of the strongest: median difference {np.median(worst):.2f} dB, largest {max(worst):.2f} dB, {np.mean(np.array(worst) < 1):.0%} within 1 dB')
