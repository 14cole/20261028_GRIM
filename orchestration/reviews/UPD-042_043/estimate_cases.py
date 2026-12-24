"""The body estimate on meshes that CAD programs write, and nose-on against exact solutions of round bodies.

    estimate_cases.py CHECKOUT

Levels are averages over a sector, VV/HH in dB. About 40 seconds.
"""
from concurrent.futures import ProcessPoolExecutor
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
root = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(root), str(root / "tools/GHOST")]
import numpy as np

from ghost_backend.assembly.mesh_estimate import MeshBody, MeshShape, _shape_warnings
from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
from ghost_backend.runs.inputs import load_geometry_snapshot

C0, bad = 299792458.0, 0


def looks(theta, roll=0.0):
    theta, roll = np.radians(np.asarray(theta, float)), np.radians(roll)
    return np.stack([np.sin(theta) * np.cos(roll), np.sin(theta) * np.sin(roll), np.cos(theta)], 1)


def level(field):
    """VV and HH, dBsm."""
    return 10.0 * np.log10(4.0 * np.pi * np.mean(np.abs(field[:, :2]) ** 2, axis=0) + 1e-30)


def estimate(mesh, ghz, theta, roll=0.0):
    return MeshBody(MeshShape(mesh)).fields(looks(theta, roll), [ghz])[:, 0]


def told(mesh, ghz):
    return _shape_warnings(MeshShape(mesh), np.array([ghz]))


def turned(profile, sides):
    """A round body as an STL file holds it."""
    angle = np.linspace(0.0, 2.0 * np.pi, sides + 1)
    angle[-1] = 0.0
    radius, axis = np.asarray(profile, float).T
    ring = np.stack([radius[:, None] * np.cos(angle), radius[:, None] * np.sin(angle), np.repeat(axis[:, None], sides + 1, 1)], -1)
    a, b, c, d = ring[:-1, :-1], ring[1:, :-1], ring[1:, 1:], ring[:-1, 1:]
    mesh = np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([a, c, d], 2).reshape(-1, 3, 3)])
    return mesh[np.linalg.norm(np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0]), axis=1) > 1e-12]


def box(w, h, l):
    corners = np.array([[x, y, z] for x in (-w / 2, w / 2) for y in (-h / 2, h / 2) for z in (-l / 2, l / 2)])
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array([corners[[f[0], f[i], f[i + 1]]] for f in faces for i in (1, 2)])


def flat_triangles(mesh, height):
    """The same body: on each diagonal one side has a corner in the middle, the gap is closed by a triangle ``height`` high."""
    rng, out, done = np.random.default_rng(0), [], set()
    normal = np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0])
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    for i, tri in enumerate(mesh):
        for side in range(3):
            a, b, c = tri[side], tri[(side + 1) % 3], tri[(side + 2) % 3]
            key = tuple(np.round((a + b) / 2, 9))
            across = [j for j in range(len(mesh)) if j != i and sum(any(np.array_equal(p, q) for q in mesh[j]) for p in (a, b)) == 2]
            if across and normal[i] @ normal[across[0]] > 0.9 and key not in done:
                done.add(key)
                across_side = np.cross(normal[i], b - a) / np.linalg.norm(b - a)
                middle = 0.5 * (a + b) + height * (rng.uniform(-1, 1) * normal[i] + rng.uniform(-1, 1) * across_side)
                out += [[a, middle, c], [middle, b, c], [a, b, middle]]
                break
        else:
            out.append(tri)
    return np.array(out)


def exact(profile, ghz, theta):
    text = "title: b\nsegment: body 2\nproperties: 2 -20 0 0 0\n" + "".join(
        f"{a:.9g} {b:.9g} {c:.9g} {d:.9g}\n" for (a, b), (c, d) in zip(profile, profile[1:]))
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "body.geo")
        Path(path).write_text(text)
        found = load_geometry_snapshot(path, {})
    solved = solve_monostatic_rcs_bor(found[0] if isinstance(found, tuple) else found, [ghz], list(theta), geometry_units="meters", workers=1)
    return np.array([[complex(r["rcs_amp_real"], r["rcs_amp_imag"]) for r in solved["co_solved_samples"][name]] for name in ("VV", "HH")]).T


def nose(length, radius):
    """An ogive's half, from the tip to its full radius."""
    along = np.linspace(length, 0.0, 40)
    big = (radius ** 2 + length ** 2) / (2.0 * radius)
    across = np.sqrt(np.maximum(big ** 2 - along ** 2, 0.0)) + radius - big
    across[0] = 0.0
    return along, across


WAVE = C0 / 6e9
along, across = nose(4 * WAVE, 0.8 * WAVE)
front = [(r, z + 2 * WAVE) for r, z in zip(across, along)]
long, wide = nose(5 * WAVE, WAVE)
ROUND = {"pointed nose, cylinder, flat base, 12 wavelengths": front + [(0.8 * WAVE, -6 * WAVE), (0.0, -6 * WAVE)],
         "the same with a boat tail": front + [(0.8 * WAVE, -2 * WAVE), (0.45 * WAVE, -6 * WAVE), (0.0, -6 * WAVE)],
         "pointed at both ends, 10 wavelengths": list(zip(wide, long)) + [(r, -z) for r, z in zip(wide[::-1][1:], long[::-1][1:])]}


def nose_on(name):
    profile, theta = ROUND[name], np.arange(0.0, 31.0)
    return level(exact(profile, 6.0, theta)), level(estimate(turned(profile, 96), 6.0, theta))


if __name__ == "__main__":
    pair = lambda values: "/".join(f"{value:+.1f}" for value in values)
    with ProcessPoolExecutor(3) as pool:
        rounds = [pool.submit(nose_on, name) for name in ROUND]
        between = np.arange(30.0, 76.0)
        print("Flat box, 10 GHz, 30 to 75 degrees from the end, turned by 25, 155 or 205 degrees, the largest difference to the plain mesh:")
        plain = box(0.4, 0.2, 1.0)
        base = [level(estimate(plain, 10.0, between, roll)) for roll in (25.0, 155.0, 205.0)]
        print(f"  the plain mesh: {pair(base[0])} dBsm")
        for height in (0.0, 1e-7, 1e-6, 1e-5):
            flawed = flat_triangles(plain, height)
            off = max((level(estimate(flawed, 10.0, between, roll)) - true for roll, true in zip((25.0, 155.0, 205.0), base)),
                      key=lambda pair_: np.abs(pair_).max())
            wrong = np.abs(off).max() > 1.0
            bad += wrong
            print(f"  {'WRONG' if wrong else 'right'}  {(len(flawed) - len(plain)) // 2} triangles only {height:g} m high: {pair(off)} dB; says {[t[:60] for t in told(flawed, 10.0)]}")
        fin = np.array([[[0.2, 0, -0.2], [0.2, 0, 0.2], [0.5, 0, 0.2]], [[0.2, 0, -0.2], [0.5, 0, 0.2], [0.5, 0, -0.2]]])
        body, winged = box(0.4, 0.2, 0.6), np.concatenate([box(0.4, 0.2, 0.6), fin, fin[:, ::-1]])
        adds = [abs(MeshBody(MeshShape(winged)).fields(np.array([[0.0, s, 0.0]]), [5.0])[0, 0, 0] - MeshBody(MeshShape(body)).fields(np.array([[0.0, s, 0.0]]), [5.0])[0, 0, 0])
                for s in (1.0, -1.0)]
        one_sided = min(adds) < 0.5 * max(adds)
        bad += one_sided
        print(f"  {'WRONG' if one_sided else 'right'}  a fin drawn as a sheet with two sides returns {adds[0]:.2f} from one side and {adds[1]:.2f} from the other; says {[t[:60] for t in told(winged, 5.0)]}")
        steep = 0.06 / np.tan(np.radians(15.0))
        coarse = told(turned([(0, 0.3), (0.06, 0.3 - steep), (0.06, -0.3), (0, -0.3)], 64), 10.0)
        wedge = np.array([(-0.5, 0.0), (0.0, 0.05), (0.5, 0.0), (0.0, -0.05)])
        ends = [np.c_[wedge[:, 0], np.full(4, y), wedge[:, 1]] for y in (0.0, 2.0)]
        diamond = np.array([t for i in range(4) for t in ([ends[0][i], ends[1][i], ends[1][(i + 1) % 4]], [ends[0][i], ends[1][(i + 1) % 4], ends[0][(i + 1) % 4]])]
                           + [[e[0], e[i], e[i + 1]] for e in ends for i in (1, 2)])
        for name, text in (("a cone on a cylinder, 15 degree crease", coarse), ("a wing with flat sides, 6 degree slopes", told(diamond, 10.0))):
            false = any("too coarse" in t for t in text)
            bad += false
            print(f"  {'WRONG' if false else 'right'}  {name}, drawn exactly: {'is called too coarse' if false else 'no word about a coarse mesh'}")
        few, many = (turned([(0, 0.3), (0.06, 0.3), (0.06, -0.3), (0, -0.3)], sides) for sides in (8, 96))
        off = level(estimate(few, 10.0, np.arange(75.0, 106.0), 3.0)) - level(estimate(many, 10.0, np.arange(75.0, 106.0), 3.0))
        silent = np.abs(off).max() > 3.0 and not told(few, 10.0)
        bad += silent
        print(f"  {'WRONG' if silent else 'right'}  a round cylinder drawn with 8 sides: {pair(off)} dB broadside, {'and not a word' if silent else 'says ' + str([t[:60] for t in told(few, 10.0)])}")
        print("Round metal bodies at 6 GHz, 0 to 30 degrees from the nose (the guide promises about 3 dB):")
        for name, job in zip(ROUND, rounds):
            true, found = job.result()
            print(f"  {name}: exact {pair(true)} dBsm, estimate {pair(found)}, off by {pair(found - true)} dB")
    print("ALL RIGHT apart from the nose-on levels, which are for information" if not bad else f"{bad} WRONG")
    sys.exit(bool(bad))
