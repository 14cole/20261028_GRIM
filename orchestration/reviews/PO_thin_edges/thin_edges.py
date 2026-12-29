"""Thin round front edges: when does the PO solver see an edge, and how far is it off? thin_edges.py CHECKOUT PART [OUT.npz]

facets    a long fin 12 in deep, seen from the front: HH and VV by the number of flat facets around its half-round front edge
airfoils  long wings with an airfoil section, by the number of points that draw it, and with the front edge drawn sharp
plate     a thin round plate in 3-D, whose rim is seen at every slant: rim meshed finely, coarsely, square, sharp, and coarsely with the edge's
          return only for the field along it (a trial, not in GRIM)
fin       one swept fin in 3-D over the azimuth: round front edge meshed finely, coarsely, and cut square
curves    what the picture shows: the fin of "facets" at 3 GHz over the angle from its plane

The exact answers are GHOST's: its 2-D solver for long wings, its solver for round bodies for the plate. Bare metal, PO without bounces. HH has its
field along the front edge, VV square to the fin. Each part takes less than a minute.
"""
import math
import sys
import warnings
from pathlib import Path

HERE = Path(__file__).resolve().parent
warnings.simplefilter('ignore')


def base(name):
    """The functions of an earlier script, without its main part."""
    path = HERE.parent / 'PO_rim' / name
    text = path.read_text(encoding='utf-8').split("\nif __name__ == '__main__':")[0]
    space = {'__file__': str(path), '__name__': 'base'}
    exec(compile(text, str(path), 'exec'), space)
    return space


wings = base('unswept_wing.py')
import numpy as np
from GRIM_Backend.po.calculation import mesh_estimate
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape

INCH, SPAN = .0254, wings['SPAN']
ANGLES = np.arange(0., 61.)
wings['ANGLES'] = ANGLES.tolist()
WAVE = 11.80285                                                             # inches at 1 GHz
up = np.radians(ANGLES)
LOOKS = np.stack([np.cos(up), 0 * up, np.sin(up)], 1)


def fin_section(chord, thick, facets, rear=2.):
    """Half-round front edge in flat facets (1 is cut square), sharp rear edge."""
    h, x, a = thick / 2, chord / 2, np.radians(np.linspace(90, -90, facets + 1))
    front = np.stack([x - h + h * np.cos(a), h * np.sin(a)], 1) if facets > 1 else np.array([[x, h], [x, -h]])
    return np.concatenate([[[-x, 0.], [-x + rear * thick, h]], front, [[-x + rear * thick, -h], [-x, 0.]]])


def level(section, ghz):
    """PO, in dBsm for 1 m of span: VV, HH."""
    field = np.abs(MeshBody(MeshShape(wings['wing'](section)), bounces=1).fields(LOOKS, [ghz], workers=1)[:, 0, :2])
    return (20 * np.log10(np.maximum(field, 1e-9) / SPAN) + 10 * math.log10(4 * math.pi)).T


def told(off):
    low = ANGLES <= 30
    return f'{off[low].mean():+6.1f} {100 * np.mean(np.abs(off) <= 3):3.0f}%'


def facets():
    many = (1, 2, 3, 4, 5, 6, 8, 12, 24)
    print('PO less exact, mean from 0 to 30 degrees from the plane of the fin in dB, and share of looks from 0 to 60 degrees within 3 dB')
    for pol, name in ((1, 'HH'), (0, 'VV')):
        print(f'{name}: facets around the front edge {many}')
        for thick in (.25, .5, 1.):
            for ghz in (1.5, 3., 6., 10.):
                right = wings['exact'](fin_section(12, thick, 24), ghz)[pol]
                print(f'  {thick:4g} in thick, {ghz:4g} GHz, radius {thick / 2 * ghz / WAVE:.3f} wavelength: '
                      + ' '.join(told(level(fin_section(12, thick, n), ghz)[pol] - right) for n in many), flush=True)


def airfoils():
    many = (8, 12, 16, 24, 40, 60)
    print('PO less exact in HH, as before. Points on each side of the section, then the front edge drawn sharp from 0.1 wavelength behind it')
    for thick in (.06, .12):
        for ghz in (1.5, 3., 6., 10.):
            fine = wings['airfoil'](16, thick, 60)
            right = wings['exact'](fine, ghz)[1]
            row = [told(level(wings['airfoil'](16, thick, n), ghz)[1] - right) for n in many]
            sharp = told(level(wings['sharp'](fine, 16, .1 * WAVE / ghz / 16), ghz)[1] - right)
            print(f'  16 in deep, {thick:.0%} thick, {ghz:4g} GHz: ' + '  '.join(f'{n}: {r}' for n, r in zip(many, row)) + f'  sharp: {sharp}', flush=True)


def plate():
    rims = base('irregular_rims.py')
    rims['ASPECTS'] = np.arange(30., 90.01, 1.)                             # from the axis; 90 is edge-on
    radius, thick = 6., .25

    def outline(kind, wave):
        h = thick / 2
        if kind in ('round', 'coarse'):
            a = np.radians(np.linspace(90, -90, 13 if kind == 'round' else 5))
            middle = [(radius - h + h * np.cos(v), h * np.sin(v)) for v in a]
        else:
            reach = max(.1 * wave, .25)
            middle = [(radius, h), (radius, -h)] if kind == 'square' else [(radius - reach, h), (radius, 0.), (radius - reach, -h)]
        return [(0., h), *middle, (0., -h)]

    def turned(line, sides=180):
        around, out = 2 * np.pi * np.arange(sides + 1) / sides, []
        ring = lambda r, z: np.stack([r * np.cos(around), r * np.sin(around), np.full(sides + 1, z)], 1)
        for (r, z), (s, w) in zip(line, line[1:]):
            a, b = ring(r, z), ring(s, w)
            for i in range(sides):
                if s > 0:
                    out.append((a[i], b[i], b[i + 1]))
                if r > 0:
                    out.append((a[i], b[i + 1], a[i + 1]))
        out = np.array(out)
        inward = np.einsum('ij,ij->i', np.cross(out[:, 1] - out[:, 0], out[:, 2] - out[:, 0]), out.mean(1)) < 0
        out[inward] = out[inward][:, ::-1]
        return out * INCH

    t = np.radians(rims['ASPECTS'])
    looks = np.stack([np.sin(t) * math.cos(.01), np.sin(t) * math.sin(.01), np.cos(t)], 1)
    db = lambda v: 20 * np.log10(np.maximum(np.abs(v), 1e-9)) + 10 * np.log10(4 * np.pi)
    whole = mesh_estimate._fringe

    def along_only(angle, look):
        along, across = whole(angle, look)
        return along, 0 * across

    print('round plate 12 in across, 0.25 in thick, round rim: PO less exact, mean from 0 to 60 degrees from its plane in dB, and share within 3 dB, HH / VV')
    for ghz in (1.5, 3., 6., 10.):
        wave = WAVE / ghz
        right = db(rims['exact'](outline('round', wave), ghz, None))
        row = {}
        for kind in ('round', 'coarse', 'square', 'sharp', 'trial'):
            mesh_estimate._fringe = along_only if kind == 'trial' else whole
            line = outline('coarse' if kind == 'trial' else kind, wave)
            off = db(MeshBody(MeshShape(turned(line)), bounces=1).fields(looks, [ghz], workers=1)[:, 0, :2].T) - right
            row[kind] = f'{kind} ' + ' / '.join(f'{off[pol].mean():+.1f} {100 * np.mean(np.abs(off[pol]) <= 3):.0f}%' for pol in (1, 0))
        mesh_estimate._fringe = whole
        print(f'  {ghz:4g} GHz: ' + ', '.join(row.values()), flush=True)


def swept_fin(facets, thick=.25):
    """In the plane of r and z, front edge from (3.8, -80) to (10, -88) in, sharp rear edge at -95."""
    h, (root, tip, back_tip, back_root) = thick / 2, (np.array(p) for p in ((3.8, -80.), (10., -88.), (10., -95.), (3.8, -95.)))
    along = (tip - root) / np.linalg.norm(tip - root)
    inward = -np.array([along[1], -along[0]]) * np.sign(-along[0])
    a = np.radians(np.linspace(90, -90, facets + 1))
    at = lambda p, side: np.array([p[0], side, p[1]])
    rear = np.array([0, 2 * thick])
    lines = [(at(back_root, 0.), at(back_tip, 0.)), (at(back_root + rear, h), at(back_tip + rear, h))]
    lines += [(at(root + h * inward * (1 - math.cos(v)), h * math.sin(v)), at(tip + h * inward * (1 - math.cos(v)), h * math.sin(v))) for v in a]
    lines += [(at(back_root + rear, -h), at(back_tip + rear, -h)), (at(back_root, 0.), at(back_tip, 0.))]
    faces = []
    for (p, q), (s, u) in zip(lines, lines[1:]):
        faces += [(p, q, u), (p, u, s)]
    for k in (0, 1):
        ring = [line[k] for line in lines[:-1]]
        middle = np.mean(ring, 0)
        faces += [(middle, ring[i], ring[(i + 1) % len(ring)]) for i in range(len(ring))]
    faces = np.array(faces)
    middle = np.mean([p for line in lines for p in line], 0)
    normal = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
    away = np.einsum('ij,ij->i', normal, faces.mean(1) - middle) < 0
    faces[away] = faces[away][:, ::-1]
    faces = faces[np.linalg.norm(normal, axis=1) > 1e-12] * INCH
    return np.stack([faces[..., 0], faces[..., 2], -faces[..., 1]], -1)      # the nose is +y, the fin lies in the plane of elevation 0


def fin():
    azimuth = np.array([0, 10, 20, 30, 40, 45, 50, 52, 55, 60, 70, 80, 90.])
    a = np.radians(90 - azimuth)
    looks = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
    long = math.hypot(6.2, 8.) * INCH
    for ghz in (1.5, 3.):
        square_to_edge = wings['exact'](fin_section(12, .25, 24), ghz)[1][0] + 20 * math.log10(long)
        print(f'{ghz:g} GHz, HH, one swept fin alone, dBsm. Square to its front edge (52 degrees from the nose), the exact 2-D return of an edge this long is {square_to_edge:.1f}')
        print('   from the nose ' + ' '.join(f'{v:6.0f}' for v in azimuth))
        for name, n in (('12 facets', 12), ('4 facets', 4), ('square', 1)):
            field = np.abs(MeshBody(MeshShape(swept_fin(n)), bounces=1).fields(looks, [ghz], workers=1)[:, 0, 1])
            print(f'   {name:13s} ' + ' '.join(f'{v:6.1f}' for v in 20 * np.log10(np.maximum(field, 1e-9)) + 10 * math.log10(4 * math.pi)))


def curves():
    ghz = 3.
    np.savez(sys.argv[3], angles=ANGLES, exact=wings['exact'](fin_section(12, .25, 24), ghz), missed=level(fin_section(12, .25, 12), ghz),
             found=level(fin_section(12, .25, 4), ghz), square=level(fin_section(12, .25, 1), ghz))


if __name__ == '__main__':
    {'facets': facets, 'airfoils': airfoils, 'plate': plate, 'fin': fin, 'curves': curves}[sys.argv[2]]()
