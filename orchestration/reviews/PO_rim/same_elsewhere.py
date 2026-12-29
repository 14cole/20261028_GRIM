"""Which bodies an update of the edges changes, and by how much: same_elsewhere.py OLD_CHECKOUT NEW_CHECKOUT [body=NAME;NAME]

Bodies with flat faces, straight strips, roundings, sheets, single triangles, blocks and coatings, all around in steps of 1.5 degrees at
elevations 0, 10 and 40, and in steps of 0.02 degrees within half a degree of the axes, where looks run along the faces. Said are the largest change
as a share of the body's strongest return, the largest change in dB where the return is within 40 dB of the strongest one, and the time.
"""
import math
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
import numpy as np

INCH = .0254


def quad(a, b, c, d, across=1, along=1):
    """A flat four-sided face of 2 * across * along triangles, counterclockwise seen from outside."""
    a, b, c, d = (np.array(p, float) for p in (a, b, c, d))
    at = lambda s, t: (a + (b - a) * s) * (1 - t) + (d + (c - d) * s) * t
    out = []
    for i in range(across):
        for j in range(along):
            p, q, r, s = at(i / across, j / along), at((i + 1) / across, j / along), at((i + 1) / across, (j + 1) / along), at(i / across, (j + 1) / along)
            out += [(p, q, r), (p, r, s)]
    return np.array(out)


def box(size, cuts=1, middle=(0, 0, 0)):
    x, y, z = np.array(size) / 2
    p = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return np.concatenate([quad(*(p[i] for i in face), cuts, cuts) for face in faces]) + np.array(middle, float)


def prism(outline, low, high, along=1):
    """Straight walls over an outline that runs counterclockwise, with ends as fans around its middle."""
    outline = np.asarray(outline, float)
    ahead = np.roll(outline, -1, 0)
    point = lambda p, z: np.array([*p, z])
    walls = [quad(point(a, low), point(b, low), point(b, high), point(a, high), 1, along) for a, b in zip(outline, ahead)]
    middle = outline.mean(0)
    ends = [[point(middle, high), point(a, high), point(b, high)] for a, b in zip(outline, ahead)]
    ends += [[point(middle, low), point(b, low), point(a, low)] for a, b in zip(outline, ahead)]
    return np.concatenate([*walls, np.array(ends)])


def tetrahedron(size):
    p = np.array([(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)], float) * size
    return p[[(0, 1, 2), (0, 3, 1), (0, 2, 3), (1, 3, 2)]]


def rounded(width, height, radius, step):
    """Outline of a bar with rounded corners: walls between roundings of bends of STEP degrees."""
    turn = np.radians(np.arange(0, 90 + step / 2, step))
    out = []
    for number, (x, y) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        out += [(x * (width / 2 - radius) + radius * math.cos(t + number * math.pi / 2), y * (height / 2 - radius) + radius * math.sin(t + number * math.pi / 2)) for t in turn]
    return np.array(out)


def airfoil(chord, thick, count=14):
    """A symmetrical wing section with a round front edge and a sharp rear edge, counterclockwise."""
    s = (1 - np.cos(np.linspace(0, np.pi, count))) / 2
    half = 5 * thick * chord * (.2969 * np.sqrt(s) - .126 * s - .3516 * s ** 2 + .2843 * s ** 3 - .1036 * s ** 4)
    x = chord * (.5 - s)
    upper, lower = np.stack([x, half], 1), np.stack([x, -half], 1)
    return np.concatenate([upper[::1], lower[-2:0:-1]])


def both_sides(sheet):
    return np.concatenate([sheet, sheet[:, ::-1]])


def bodies(root):
    """name: (triangles in meters, options of MeshShape, frequencies in GHz, options of fields)"""
    from GRIM_Backend.geometry.surface import read_surface_mesh
    half = lambda mesh: (mesh.mean(1)[:, 0] > 0).astype(int)
    lossy = dict(impedance=np.array([(120 + 150j) / 376.730313668]))
    turned = np.array([[.36, .48, -.8], [-.8, .6, 0], [.48, .64, .6]])
    found = {
        'box': (box((10, 20, 30)), {}, [3.], {}),
        'box, fine': (box((10, 20, 30), 12), {}, [3.], {}),
        'box, turned askew': (box((10, 20, 30), 3) @ turned.T, {}, [3.], {}),
        'thin plate': (box((20, 12, .06), 6), {}, [6.], {}),
        'sheet from both sides': (both_sides(quad((-10, -6, 0), (10, -6, 0), (10, 6, 0), (-10, 6, 0), 5, 4)), {}, [6.], {}),
        'sheet from one side': (quad((-10, -6, 0), (10, -6, 0), (10, 6, 0), (-10, 6, 0), 5, 4), {}, [6.], {}),
        'tetrahedron': (tetrahedron(8), {}, [3.], {}),
        'wedge of 40 degrees': (prism([(0, 0), (-20, 7.28), (-20, -7.28)], -12, 12, 6), {}, [3.], {}),
        'inner corner': (prism([(0, 0), (12, 0), (12, 3), (3, 3), (3, 12), (0, 12)], -8, 8, 4), {}, [3.], {}),
        'bar, rounded by 9 degrees': (prism(rounded(20, 8, 2, 9), -15, 15, 8), {}, [3.], {}),
        'bar, rounded by 22.5 degrees': (prism(rounded(20, 8, 2, 22.5), -15, 15, 8), {}, [3.], {}),
        'wing': (prism(airfoil(16, .12), -20, 20, 10), {}, [3.], {}),
        'wing, upright': (prism(airfoil(16, .12), -20, 20, 10)[..., [0, 2, 1]][:, ::-1], {}, [3.], {}),
        'round tube of strips': (prism(np.stack([np.cos(np.radians(np.arange(0, 360, 10))), np.sin(np.radians(np.arange(0, 360, 10)))], 1) * 4, -20, 20, 10), {}, [3.], {}),
        'box, half coated': (box((10, 20, 30), 4), 'half', [3.], lossy),
        'round tube, half coated': (prism(np.stack([np.cos(np.radians(np.arange(0, 360, 10))), np.sin(np.radians(np.arange(0, 360, 10)))], 1) * 4, -20, 20, 10), 'half', [3.], lossy),
        'two boxes, one behind': (np.concatenate([box((10, 10, 10), 3), box((6, 6, 6), 3, (14, 1, 0))]), {}, [3.], {}),
    }
    for name, (mesh, options, ghz, more) in list(found.items()):
        found[name] = mesh * INCH, dict(skin=half(mesh)) if options == 'half' else options, ghz, more
    example = root / 'GRIM_Backend/po/example/rocket.exo'
    found['example rocket'] = np.asarray(read_surface_mesh(str(example)), float) * INCH, {}, [3.], {}
    # As a file in single precision holds it, 100 inches from the origin, with triangles as small as for a full-wave solver.
    fine = prism(rounded(4, 2, .5, 15), 0, 6, 60) + np.array([100., -80., 60.])
    found['fine bar in single precision, off center'] = fine.astype(np.float32).astype(float) * INCH - np.array([100., -80., 60.]) * INCH, {}, [10.], {}
    found['the same bar in double precision'] = fine * INCH - np.array([100., -80., 60.]) * INCH, {}, [10.], {}
    # Wings, fins and facets as long triangles, from the script beside this one.
    text = Path(__file__).with_name('same_surface.py').read_text(encoding='utf-8')
    kit = dict(np=np, math=math)
    exec(text[text.index('\ndef faces('):text.index('\ndef closed(')], kit)
    found |= {name: (mesh * INCH, {}, [3.], {}) for name, mesh in kit['bodies']().items()}
    return found


def looks():
    """Unit directions; the last ones in fine steps across the planes of the faces."""
    toward = lambda az, el: np.stack([np.cos(np.radians(el)) * np.cos(np.radians(az)), np.cos(np.radians(el)) * np.sin(np.radians(az)), np.sin(np.radians(el)) * np.ones_like(az)], -1)
    wide = [toward(np.arange(0, 360, 1.5), el) for el in (0., 10., 40.)]
    fine = np.arange(-.5, .5001, .02)
    narrow = [toward(about + fine, 0.) for about in (0., 90., 180., 270.)] + [toward(np.zeros_like(fine) + 30., 90. - np.abs(fine) * 0 + fine)]
    return np.concatenate(wide + narrow)


def one(job):
    root, name = job
    sys.path[:0] = [str(Path(root) / 'tools/GHOST'), str(root)]
    from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
    mesh, options, ghz, more = bodies(Path(root))[name]
    began = time.perf_counter()
    body = MeshBody(MeshShape(mesh, **options), bounces=1 if name.startswith('swept wing') else None)      # many bounces along a skin with a washout: slow
    built = time.perf_counter() - began
    began = time.perf_counter()
    field = np.asarray(body.fields(looks(), ghz, workers=1, **more))
    return name, field, built, time.perf_counter() - began, len(mesh), len(getattr(body, '_edge_length', body.shape.edges))


if __name__ == '__main__':
    if sys.argv[1] == '--run':
        root, out, wanted = sys.argv[2:5]
        sys.path[:0] = [str(Path(root) / 'tools/GHOST'), root]
        names = [name for name in bodies(Path(root)) if not wanted or name in wanted.split(';')]
        with ProcessPoolExecutor(2) as pool:
            done = list(pool.map(one, [(root, name) for name in names]))
        np.savez(out, names=[row[0] for row in done], times=[row[2:6] for row in done], **{f'f{number}': row[1] for number, row in enumerate(done)})
        raise SystemExit
    wanted = next((part[5:] for part in sys.argv[3:] if part.startswith('body=')), '')
    with tempfile.TemporaryDirectory() as folder:
        running = [subprocess.Popen([sys.executable, '-W', 'ignore', __file__, '--run', str(Path(root).resolve()), f'{folder}/{number}.npz', wanted]) for number, root in enumerate(sys.argv[1:3])]
        if any([job.wait() for job in running]):
            raise SystemExit('failed')
        old, new = (np.load(f'{folder}/{number}.npz') for number in (0, 1))
        for number, name in enumerate(old['names']):
            a, b = old[f'f{number}'], new[f'f{number}']
            most = np.abs(a[:, 0, :2]).max()
            change = np.abs(a - b).max() / most
            strong = (np.abs(a[:, 0, :2]) > most / 100) | (np.abs(b[:, 0, :2]) > most / 100)
            moved = np.abs(20 * np.log10(np.maximum(np.abs(b[:, 0, :2]), 1e-30) / np.maximum(np.abs(a[:, 0, :2]), 1e-30)))
            moved[~strong] = 0
            where = np.unravel_index(moved.argmax(), moved.shape)
            look = looks()[where[0]]
            az, el = math.degrees(math.atan2(look[1], look[0])) % 360, math.degrees(math.asin(np.clip(look[2], -1, 1)))
            level = 20 * np.log10(np.maximum(np.abs(a[where[0], 0, where[1]]), 1e-30) / most)
            t, u = old['times'][number], new['times'][number]
            print(f'{name:42s} {int(t[2]):6d} triangles, {int(t[3]):5d} edges: ' + ('the same to rounding' if change < 1e-11 else
                  f'largest change {change:.2e} of the strongest return; {moved.max():6.3f} dB at azimuth {az:.2f}, elevation {el:.2f}, {"VH"[where[1]] * 2}, {level:.0f} dB')
                  + f' | {t[0] + t[1]:.1f} s, now {u[0] + u[1]:.1f} s')
