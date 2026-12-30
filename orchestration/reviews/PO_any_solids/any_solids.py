"""any_solids.py CHECKOUT SEED COUNT CSG=FOLDER [ONLY=KIND[,KIND]] [GHZ=1.5,4] [bounces] [show=NUMBER] [FROM=0]: random vehicles drawn as several solids that go into each other or touch, against the exact union of the same solids. PO alone should return the same for both.
A tube of one or two sections with a pointed, blunt or ogival nose and a flat, tapered or flared rear, and on it one of these KINDs:
  plain     nothing                                             fins     3 or 4 fins on the tube, their roots inside of it
  across    fins across the joint of tube and rear              behind   fins that go on behind the rear face
  wing      one wing through the tube, at any height            fairing  a box along the tube, across a joint
  pod       a wing with a pod on a pylon at each side           nozzle   a pipe that begins inside the rear and ends behind it
FOLDER holds the library that forms the union: pip install --no-deps --target FOLDER manifold3d (used by this check only, not part of GRIM).
Printed: levels within 30 dB of the peak that are more than 3 dB apart, by kind, and the bodies that are furthest off. The last column is the largest difference of the two fields, in dB below the peak."""
import sys, time, warnings; warnings.simplefilter('ignore')
import numpy as np
opt = dict(a.split('=', 1) for a in sys.argv[4:] if '=' in a); tree, seed, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); sys.path[:0] = [tree, tree + '/tools/GHOST', opt['CSG']]
import manifold3d as m3
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
KINDS = ['plain', 'fins', 'across', 'behind', 'wing', 'fairing', 'pod', 'nozzle']; kinds = opt.get('ONLY', ','.join(KINDS)).split(','); GHZ = [float(x) for x in opt.get('GHZ', '1.5,4').split(',')]
bounces = None if 'bounces' in sys.argv else 1
def closed(t):
    t = t[np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-14]
    return t if np.einsum('ij,ij->i', t[:, 0] - t.mean((0, 1)), np.cross(t[:, 1] - t.mean((0, 1)), t[:, 2] - t.mean((0, 1)))).sum() > 0 else t[:, ::-1]
def turned(line, n, at):
    """A closed solid of revolution about z from (radius, z)."""
    b = 2 * np.pi * np.arange(n) / n + at; rings = [np.stack([r * np.cos(b), r * np.sin(b), np.full(n, z)], 1) for r, z in line]; j = np.roll(np.arange(n), -1)
    return closed(np.concatenate([x for one, two in zip(rings[:-1], rings[1:]) for x in (np.stack([one, one[j], two[j]], 1), np.stack([one, two[j], two], 1))]))
def prism(outline, normal, thick, middle=0.):
    """A plate: a convex outline (corner, xyz) and its thickness along normal."""
    p = np.asarray(outline, float); a, b = p + (middle - thick / 2) * normal, p + (middle + thick / 2) * normal; k = len(p); j = np.roll(np.arange(k), -1)
    return closed(np.concatenate([[[a[0], a[i], a[i + 1]] for i in range(1, k - 1)], [[b[0], b[i + 1], b[i]] for i in range(1, k - 1)], np.stack([a, b, b[j]], 1), np.stack([a, b[j], a[j]], 1)]))
def solid(t):
    v, at = np.unique(np.round(t.reshape(-1, 3), 12), axis=0, return_inverse=True); s = m3.Manifold(m3.Mesh64(vert_properties=v, tri_verts=at.reshape(-1, 3).astype(np.uint64))); assert s.status() == m3.Error.NoError and s.volume() > 0, s.status(); return s
def corners(s):
    m = s.to_mesh64(); return np.asarray(m.vert_properties)[:, :3][np.asarray(m.tri_verts).astype(int)]
def vehicle(rng, kind):
    """The solids, and what they are."""
    L, n, at = rng.uniform(1.2, 2.4), int(rng.choice([24, 36, 48])), rng.uniform(0, 2 * np.pi); R = L * rng.uniform(.035, .07); rear = str(rng.choice(['flat', 'tail', 'flare'])) if kind != 'across' else str(rng.choice(['tail', 'flare', 'tube']))
    low = L * rng.uniform(.12, .25); r0 = {'flat': R, 'tube': R, 'tail': R * rng.uniform(.5, .85), 'flare': R * rng.uniform(1.15, 1.5)}[rear]; high = L * rng.uniform(.75, .85); nose = str(rng.choice(['cone', 'ogive', 'blunt'])); parts, said = [], [f'{L:.2f} m long, {2e3 * R:.0f} mm across, {n} sides, rear {rear}' + (f' to {2e3 * r0:.0f} mm' if rear in ('tail', 'flare') else '') + f', nose {nose}']
    if rear != 'flat': parts += [[(0., 0.), (r0, 0.), (R, low), (0., low)]]
    begin = low if rear != 'flat' else 0.
    parts += [[(0., begin), (R, begin), (R, high), (0., high)]]
    if nose == 'cone': line = [(R, high), (0., L)]
    elif nose == 'blunt': line = [(R, high), (.3 * R, high + .8 * (L - high)), (0., high + .8 * (L - high) + .1 * R)]
    else: rho = (R * R + (L - high) ** 2) / (2 * R); line = [(np.sqrt(max(rho ** 2 - (z - high) ** 2, 0.)) - rho + R, z) for z in np.linspace(high, L, 9)]; line[-1] = (0., L)
    parts += [[(0., high), *line]]; parts = [turned(p, n, at) for p in parts]; radius = lambda z: np.interp(z, [0., low], [r0, R]) if rear != 'flat' else R
    a0 = rng.uniform(0, 2 * np.pi); thick = R * rng.uniform(.04, .15); span = R * rng.uniform(.8, 2.); chord = R * rng.uniform(1.2, 3.); inside = .55 * R
    def fin(turn, z0, z1, t0, t1, root=inside, tip=None, thick=thick):
        w = np.array([np.cos(turn), np.sin(turn), 0.]); side = np.array([-np.sin(turn), np.cos(turn), 0.]); up = np.array([0., 0., 1.]); tip = R + span if tip is None else tip; return prism([root * w + z0 * up, tip * w + t0 * up, tip * w + t1 * up, root * w + z1 * up], side, thick)
    if kind in ('fins', 'across', 'behind'):
        many = int(rng.choice([3, 4])); z0 = {'fins': begin + .3 * R + rng.uniform(0, 1) * .3 * (high - begin - chord - .3 * R), 'across': low - chord * rng.uniform(.25, .75), 'behind': -chord * rng.uniform(.1, .6)}[kind]
        t0, t1 = z0 + chord * rng.uniform(-.3, .3), z0 + chord * rng.uniform(.45, 1.); inside = min(.55 * R, .6 * min(r0, R)); parts += [fin(a0 + 2 * np.pi * k / many, z0, z0 + chord, t0, t1, inside, max(R, r0) + span) for k in range(many)]; said.append(f'{many} fins {1e3 * thick:.1f} mm thick, roots from {1e3 * z0:.0f} to {1e3 * (z0 + chord):.0f} mm')
    if kind in ('wing', 'pod'):
        z0 = begin + rng.uniform(.25, .45) * (high - begin); half = R + 2 * span; off = 0. if rng.random() < .3 else R * rng.uniform(-.6, .6); w, up = np.array([np.cos(a0), np.sin(a0), 0.]), np.array([-np.sin(a0), np.cos(a0), 0.]); z = np.array([0., 0., 1.]); back = chord * rng.uniform(0., .8)
        for s in (1, -1): parts.append(prism([0 * w + z0 * z, s * half * w + (z0 - back) * z, s * half * w + (z0 - back + .5 * chord) * z, 0 * w + (z0 + chord) * z], up, thick, off))
        said.append(f'a wing {1e3 * thick:.1f} mm thick, {1e3 * off:.0f} mm beside the axis')
        if kind == 'pod':
            rp, lp = R * rng.uniform(.25, .4), 1.6 * chord; far = .6 * half; zp = z0 - .6 * back - .3 * chord; down = off - thick / 2 - rp * rng.uniform(1.3, 2.2)
            for s in (1, -1):
                pod = turned([(0., 0.), (rp, 0.), (rp, .8 * lp), (0., lp)], 24, at) + s * far * w + down * up + zp * z; parts.append(pod)
                parts.append(prism([s * far * w + off * up + (zp + .35 * lp) * z, s * far * w + down * up + (zp + .25 * lp) * z, s * far * w + down * up + (zp + .65 * lp) * z, s * far * w + off * up + (zp + .6 * lp) * z], w, .6 * thick))
            said.append(f'pods {2e3 * rp:.0f} mm across')
    if kind == 'fairing':
        h, wide = R * rng.uniform(.05, .3), R * rng.uniform(.2, .6); z0, z1 = (low * .5 if rear != 'flat' else .2 * high), high - R * rng.uniform(.2, 1.); parts.append(fin(a0, z0, z1, z0 + h * rng.uniform(0, 2), z1 - h * rng.uniform(0, 2), .5 * min(R, r0), max(R, r0) + h, wide)); said.append(f'a fairing {1e3 * h:.0f} mm high and {1e3 * wide:.0f} mm wide')
    if kind == 'nozzle':
        ro = min(r0, R) * rng.uniform(.4, .85); wall = ro * rng.uniform(.03, .15); long = R * rng.uniform(.5, 1.5); into = R * rng.uniform(.1, .5); parts.append(turned([(ro - wall, -long), (ro, -long), (ro, into), (ro - wall, into), (ro - wall, -long)], n, at)); said.append(f'a pipe {2e3 * ro:.0f} mm across with a wall of {1e3 * wall:.1f} mm')
    return parts, ', '.join(said)
def looks_for(rng):
    a, w = np.radians(np.arange(.7, 180., 2.5)), rng.uniform(0, 2 * np.pi, 3); g = np.concatenate([np.stack([np.sin(a) * np.cos(x), np.sin(a) * np.sin(x), np.cos(a)], 1) for x in w]); r = rng.normal(size=(60, 3)); return np.concatenate([g, r / np.linalg.norm(r, axis=1)[:, None]])
def pair(number):
    rng = np.random.default_rng([seed, number]); kind = kinds[number % len(kinds)]; parts, said = vehicle(rng, kind); whole = solid(parts[0])
    for p in parts[1:]: whole = whole + solid(p)
    pieces = [p for p in whole.decompose() if p.volume() > 1e-12]; return kind, corners(whole), np.concatenate(parts), said + ('' if len(pieces) == 1 else f' ({len(pieces)} PIECES)'), looks_for(rng)
def fields(t, looks): return MeshBody(MeshShape(t), bounces=bounces).fields(looks, GHZ, workers=1)[:, :, :2]
if __name__ == '__main__':
    start = time.time(); rows = []; first = int(opt.get('FROM', 0)); wanted = [int(x) for x in opt['show'].split(',')] if 'show' in opt else range(first, first + count)
    for number in wanted:
        kind, one, many, said, looks = pair(number); f, g = fields(one, looks), fields(many, looks); a, b = 20 * np.log10(np.abs(f) + 1e-9), 20 * np.log10(np.abs(g) + 1e-9); top = a.max(axis=(0, 2), keepdims=True); near = np.maximum(a, b) > top - 30; off = np.abs(a - b)
        rows.append((number, kind, int((off[near] > 3).sum()), int(near.sum()), off[near].max(), (20 * np.log10(np.abs(f - g) + 1e-12) - top).max(), said))
    print(f'{tree.rstrip("/").split("/")[-1]}, seed {seed}, {", ".join(f"{x:g}" for x in GHZ)} GHz, {"with" if bounces is None else "without"} bounces: {len(rows)} vehicles, {time.time() - start:.0f} s')
    for k in kinds:
        r = [x for x in rows if x[1] == k]
        if r: print(f'  {k:8s} {len(r):3d} vehicles, levels over 3 dB apart: {sum(x[2] for x in r):4d} of {sum(x[3] for x in r)}; vehicles with more than 2%: {sum(x[2] > .02 * x[3] for x in r)}; largest difference of the fields, median {np.median([x[5] for x in r]):.0f} dB, most {max(x[5] for x in r):.0f} dB below the peak')
    for x in sorted(rows, key=lambda x: -x[2] / x[3])[:12]: print(f'   {x[0]} {x[1]}: {x[2]} of {x[3]} over 3 dB apart, most {x[4]:.1f} dB, fields {x[5]:.0f} dB; {x[6]}')
