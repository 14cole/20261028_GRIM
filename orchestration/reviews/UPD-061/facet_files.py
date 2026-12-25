"""Facet files that start with FACET FILE, as CAD programs write them: parts, materials, quads, and what is wrong with a broken one.

    facet_files.py CHECKOUT

A box of six sides with a material number for each facet, in one part or several, with three or four corners, with and without the usual
extra columns, and with a mirror line. Then every line of a file taken away or damaged in turn. A few seconds.
"""
import sys
import tempfile
from pathlib import Path

root = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(root), str(root / 'tools/GHOST')]
import numpy as np
from ghost_backend.geometry.surface import read_surface_blocks

P = [(x * 2., y * 3., z * 1.) for z in (0, 1) for x, y in ((0, 0), (1, 0), (1, 1), (0, 1))]
SIDES = {'bottom': (4, 3, 2, 1), 'top': (5, 6, 7, 8), 'front': (1, 2, 6, 5), 'right': (2, 3, 7, 6), 'back': (3, 4, 8, 7), 'left': (4, 1, 5, 8)}
AREA = {'bottom': 6., 'top': 6., 'front': 2., 'back': 2., 'left': 3., 'right': 3.}
MATERIAL = {'bottom': 0, 'top': 7, 'front': 0, 'back': 0, 'left': 12, 'right': 12}
wrong = 0


def text(parts, corners, material=MATERIAL, extra='', mirror='0', head='FACET FILE V3.0  exported by a CAD program'):
    """parts: per part its pieces, each a (name, sides)."""
    lines = [head, str(len(parts))]
    for number, pieces in enumerate(parts, 1):
        lines += [f'Part number {number}', mirror, str(len(P))] + [' '.join(f'{v:.6E}' for v in p) for p in P] + [str(len(pieces))]
        for name, sides in pieces:
            rows = [(*SIDES[s], material[s]) for s in sides] if corners == 4 else [
                row for s in sides for row in ((*SIDES[s][:3], material[s]), (SIDES[s][0], SIDES[s][2], SIDES[s][3], material[s]))]
            lines += [name, f'{len(rows)} {corners}' + (' 0 0 0 0 0' if extra else '')] + [' '.join(map(str, row)) + extra.replace('#', str(i)) for i, row in enumerate(rows, 1)]
    return '\n'.join(lines) + '\n'


def check(name, content, want):
    global wrong
    path.write_text(content, encoding='utf-8')
    triangles, block, names = read_surface_blocks(path)
    size = .5 * np.linalg.norm(np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]), axis=1)
    found = {n: round(float(size[block == i].sum()), 9) for i, n in enumerate(names)}
    volume = np.einsum('ij,ij->', triangles[:, 0], np.cross(triangles[:, 1], triangles[:, 2])) / 6
    right = found == want and abs(volume - 6) < 1e-9
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {name}: {found}" + ('' if right else f', meant {want}, volume {volume}'))


with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / 'body.facet'
    every, by_material = list(SIDES), {'Material 0': 10., 'Material 7': 6., 'Material 12': 6.}
    check('one part, triangles', text([[('skin', every)]], 3), by_material)
    check('one part, quads, extra columns', text([[('skin', every)]], 4, extra=' 0001 #'), by_material)
    check('three pieces in two parts', text([[('one', every[:2]), ('two', every[2:3])], [('three', every[3:])]], 3, extra=' 1 #'), by_material)
    check('a mirror line with a plane, not used', text([[('skin', every)]], 3, mirror='0 0.0 1.0 0.0 0.0'), by_material)
    check('Windows line ends and a mark at the start', '\ufeff' + text([[('skin', every)]], 3).replace('\n', '\r\n'), by_material)
    check('one material: the pieces are the blocks', text([[('nose', every[:2]), ('rest', every[2:])]], 3, material=dict.fromkeys(SIDES, 3)), {'nose': 12., 'rest': 10.})
    good = text([[('one', every[:2]), ('two', every[2:3])], [('three', every[3:])]], 3).splitlines()
    ends = {'message': 0, 'read': 0}
    for number in range(1, len(good)):
        for lines in (good[:number], good[:number] + good[number + 1:], good[:number] + ['x y z'] + good[number + 1:], good[:number] + ['-5 1e9 nan 3'] + good[number + 1:]):
            path.write_text('\n'.join(lines))
            try:
                read_surface_blocks(path); ends['read'] += 1
            except ValueError as error:
                ends['message'] += 1
                if str(path) not in str(error):
                    wrong += 1; print('WRONG the message does not name the file:', error)
            except Exception as error:
                wrong += 1; print(f'WRONG line {number}: {type(error).__name__}: {error}')
    print(f"broken files: {ends['message']} explained, {ends['read']} still readable")
    path.write_text(text([[('half', every)]], 3, mirror='1 1.0 0.0 0.0 0.0'))
    try:
        read_surface_blocks(path); wrong += 1; print('WRONG: a half that is to be mirrored was read as it is')
    except ValueError as error:
        print('right a half that is to be mirrored:', str(error).split(': ', 1)[1])
print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
sys.exit(bool(wrong))
