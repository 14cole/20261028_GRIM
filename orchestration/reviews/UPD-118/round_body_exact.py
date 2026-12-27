"""UPD-118: "Solve the round body with GHOST" against my own exact series of a sphere that sits off the origin.

    PYTHONPATH=TREE:TREE/tools/GHOST python round_body_exact.py axis|file

axis: the solution of the outline itself, for a tilted axis, any looks, bare metal and an impedance.
file: the whole step of the PO Solver from an STL to the saved file, bare and coated.
"""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
from scipy import special as sp

C, ETA = 299792458., 376.730313668


def exact(radius, ghz, z=0.):
    """F of a sphere at the origin, sigma = 4 pi |F|^2, e^{+jwt}, surface impedance z over free space."""
    k = 2 * np.pi * ghz * 1e9 / C
    x = k * radius
    n = np.arange(1, int(x + 4.05 * x ** (1 / 3) + 25))
    j, y, jm, ym = sp.spherical_jn(n, x), sp.spherical_yn(n, x), sp.spherical_jn(n - 1, x), sp.spherical_yn(n - 1, x)
    psi, dpsi = x * j, x * jm - n * j
    xi, dxi = x * (j - 1j * y), x * (jm - 1j * ym) - n * (j - 1j * y)
    a = (dpsi - 1j * z * psi) / (dxi - 1j * z * xi)           # E_theta = -Z H_phi
    b = (psi + 1j * z * dpsi) / (xi + 1j * z * dxi)           # E_phi = Z H_theta
    return 1j / (2 * k) * np.sum((-1.) ** n * (2 * n + 1) * (a - b))


def turned_ball(radius, center, axis, rings=180, sides=96):
    """Triangles of a sphere of rings and sides around an axis."""
    axis = np.array(axis, float) / np.linalg.norm(axis)
    one = np.cross(axis, [.3, .5, .8]); one /= np.linalg.norm(one)
    two = np.cross(axis, one)
    t, p = np.linspace(0, np.pi, rings + 1), 2 * np.pi * np.arange(sides + 1) / sides
    at = lambda i, k: (np.sin(t[i])[..., None] * (np.cos(p[k])[..., None] * one + np.sin(p[k])[..., None] * two)
                       + np.cos(t[i])[..., None] * axis)
    i, k = (a.ravel() for a in np.meshgrid(np.arange(rings), np.arange(sides), indexing='ij'))
    faces = np.concatenate([np.stack([at(i, k), at(i + 1, k), at(i + 1, k + 1)], 1),
                            np.stack([at(i, k), at(i + 1, k + 1), at(i, k + 1)], 1)])
    size = np.linalg.norm(np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0]), axis=1)
    return np.array(center) + radius * faces[size > 1e-12]


def told(name, found, truth, scale):
    off = np.abs(found - truth).max() / scale
    print(f'  {name}: farthest off {off:.1e} of the amplitude ({20 * np.log10(1 + off):.3f} dB)', flush=True)


radius, center = .15, np.array([.21, -.13, .34])
if sys.argv[1] == 'axis':
    from ghost_backend.assembly import round_body as rb
    rng = np.random.default_rng(4)
    d = rng.normal(size=(300, 3)); d /= np.linalg.norm(d, axis=1)[:, None]
    for axis in ((0, 0, 1), (1, 0, 0), (.3, -.5, .7)):
        start = time.time()
        body = rb.find_round_body(turned_ball(radius, center, axis))
        print('axis', axis, '-> found', np.round(body.axis, 4), 'foot', np.round(body.foot, 4), 'shown', round(body.shown, 4),
              'sides', body.sides, f'{time.time() - start:.1f} s')
        f = [1., 2.5]
        z = np.array([[0, 0], [.4 + .7j, .2 - .3j]])
        for word, impedance, skin in (('metal', None, 0), ('impedance', z, 1)):
            shell = body._replace(skin=np.full(len(body.skin), skin))
            got = rb.solved_fields(shell, d, f, impedance=impedance)
            for i, ghz in enumerate(f):
                k = 2 * np.pi * ghz * 1e9 / C
                truth = exact(radius, ghz, 0. if impedance is None else impedance[1, i]) * np.exp(2j * k * (d @ center))
                sign = np.sign((got[0, i, 0] / truth[0]).real)
                told(f'{word}, {ghz} GHz, sign {sign:+.0f}, VV', got[:, i, 0], sign * truth, abs(truth[0]))
                told(f'{word}, {ghz} GHz, HH', got[:, i, 1], sign * truth, abs(truth[0]))
                told(f'{word}, {ghz} GHz, VH', got[:, i, 2], 0 * truth, abs(truth[0]))
else:
    sys.path.insert(0, os.path.join(os.environ['TREE'], 'tools', 'GHOST'))
    from ghost_backend.assembly import mesh_estimate as m
    from GRIM_Backend.datasets.grid import RcsGrid
    import struct
    work = Path(tempfile.mkdtemp())
    faces = turned_ball(radius, center, (0, 1, 0))
    with open(work / 'ball.stl', 'wb') as out:
        out.write(bytes(80) + struct.pack('<I', len(faces)))
        for corners in faces / .0254:
            out.write(np.concatenate([np.zeros(3), corners.ravel()]).astype('<f4').tobytes() + bytes(2))
    az, el, f = np.arange(0., 360., 24.), np.array([-35., 0., 20.]), (1., 2.)
    a, e = np.meshgrid(np.radians(az), np.radians(el), indexing='ij')
    d = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], -1)
    ways = {'metal': ({}, [0., 0.])}
    (work / 'coat.csv').write_text('frequency_hz,resistance_ohm,reactance_ohm\n' + ''.join(f'{x},150,-80\n' for x in ('5e8', '3e9')))
    ways['coated'] = (dict(coating=str(work / 'coat.csv')), [(150 - 80j) / ETA] * 2)
    for word, (options, z) in [(word, ways[word]) for word in sys.argv[2:] or ways]:
        for ghost in (False, True):
            start = time.time()
            try:
                r = m.estimate_body_from_mesh(mesh=str(work / 'ball.stl'), units='inches', frequencies_ghz=f, azimuths_deg=az,
                                              elevations_deg=el, output_grim=str(work / f'{word}{ghost}.grim'), round_body=ghost, **options)
            except Exception as refused:
                print(word, 'with GHOST' if ghost else 'PO alone', type(refused).__name__, refused)
                continue
            g = RcsGrid.load(r['output'])
            pol = [str(p) for p in g.polarizations]
            print(word, 'with GHOST' if ghost else 'PO alone', f'{time.time() - start:.0f} s', pol, r['warnings'])
            for i, ghz in enumerate(f):
                k = 2 * np.pi * ghz * 1e9 / C
                truth = exact(radius, ghz, z[i]) * np.exp(2j * k * (d @ center))
                got = np.asarray(g.rcs)[:, :, i] / np.sqrt(4 * np.pi)
                sign = np.sign((got[0, 0, pol.index('VV')] / truth[0, 0]).real)
                for p in ('VV', 'HH', 'VH'):
                    told(f'{ghz} GHz, sign {sign:+.0f}, {p}', got[..., pol.index(p)], sign * truth * (p != 'VH'), abs(truth[0, 0]))
    print(json.loads(str(np.load(r['output'])['mesh_estimate_json']))['limits'] if 'mesh_estimate_json' in np.load(r['output']) else '')
