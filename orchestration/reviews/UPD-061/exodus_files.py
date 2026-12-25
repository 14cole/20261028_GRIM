"""Exodus files drawn by lot against what their bodies must have: volume, area of each block, and a closed skin.

    exodus_files.py CHECKOUT [HOW MANY [SEED]]

Bodies of small cubes, some of them missing, bent by a random linear map. Their cubes are cut into hexes, wedges, tetrahedra or pyramids, with
straight or curved elements, every element with its nodes turned by lot. Solid blocks by lot, and blocks of shells on some outer sides, on
some sides between two solids (which must not count), or on all outer sides without any solid. The files are written by SciPy, and by the
netCDF library in its five forms where Python has it. Then files that are broken or of another kind. Half a minute.
"""
import itertools
import sys
import tempfile
from pathlib import Path

root = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(root), str(root / 'tools/GHOST')]
import numpy as np
from ghost_backend.geometry.exodus import read_exodus

try:
    import netCDF4
except ImportError:
    netCDF4 = None
try:
    import h5py
except ImportError:
    h5py = None

# Node positions from the figures of the Exodus manual: corners, then the middles of these edges, then of these sides, all from 1.
CUBE = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]
HEX = CUBE, [(1, 2), (2, 3), (3, 4), (4, 1), (1, 5), (2, 6), (3, 7), (4, 8), (5, 6), (6, 7), (7, 8), (8, 5)], \
    [(1, 2, 3, 4, 5, 6, 7, 8), (1, 2, 3, 4), (5, 6, 7, 8), (1, 4, 5, 8), (2, 3, 6, 7), (1, 2, 5, 6), (3, 4, 7, 8)]
WEDGE = None, [(1, 2), (2, 3), (3, 1), (1, 4), (2, 5), (3, 6), (4, 5), (5, 6), (6, 4)], []
TET = None, [(1, 2), (2, 3), (3, 1), (1, 4), (2, 4), (3, 4)], []
PYRAMID = None, [(1, 2), (2, 3), (3, 4), (4, 1), (1, 5), (2, 5), (3, 5), (4, 5)], []
# (names, nodes) of each kind. Other programs write other names for the same element.
KINDS = {'hex': (HEX, 8, ((('HEX', 'HEX8', 'hex'), 8), (('HEX20', 'HEX'), 20), (('HEX27',), 27))),
         'wedge': (WEDGE, 6, ((('WEDGE', 'WEDGE6'), 6), (('WEDGE15', 'WEDGE'), 15))),
         'tet': (TET, 4, ((('TETRA', 'TETRA4', 'TET4'), 4), (('TETRA10', 'TETRA'), 10))),
         'pyramid': (PYRAMID, 5, ((('PYRAMID', 'PYRAMID5'), 5), (('PYRAMID13',), 13)))}
SHELLS = {3: ((('TRI', 'TRI3', 'TRISHELL3', 'TRISHELL', 'SHELL3'), 3), (('TRISHELL6', 'TRI6'), 6)),
          4: ((('SHELL4', 'SHELL', 'QUAD4', 'QUAD'), 4), (('SHELL8', 'QUAD8'), 8), (('SHELL9', 'QUAD9'), 9))}


def turns(kind):
    """Orders of the corners that leave the element the same: rotations, no mirror images."""
    corner = {'hex': np.array(CUBE), 'wedge': np.array([(0, 0, 0), (1, 0, 0), (.5, .75 ** .5, 0), (0, 0, 1), (1, 0, 1), (.5, .75 ** .5, 1)]),
              'tet': np.array([(0, 0, 0), (1, 1, 0), (1, 0, 1), (0, 1, 1)]), 'pyramid': np.array([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (.5, .5, .5)])}[kind].astype(float)
    corner = corner - corner.mean(0)
    pairs = np.linalg.norm(corner[:, None] - corner[None], axis=-1)
    volume = lambda order: np.linalg.det(corner[list(order)][[1, 2, 3]] - corner[order[0]]) if kind != 'hex' and kind != 'pyramid' else np.linalg.det(
        corner[list(order)][[1, 3, 4]] - corner[order[0]])
    good = [order for order in itertools.permutations(range(len(corner))) if np.allclose(pairs[np.ix_(order, order)], pairs)] if len(corner) < 7 else []
    if kind == 'hex':
        for axes in itertools.permutations(range(3)):
            for signs in itertools.product((1, -1), repeat=3):
                turn = np.zeros((3, 3)); turn[range(3), axes] = signs
                if np.linalg.det(turn) > 0:
                    good.append(tuple(int(np.argmin(np.linalg.norm(corner - turn @ c, axis=1))) for c in corner))
    return [order for order in good if volume(order) * volume(tuple(range(len(corner)))) > 0]


TURNS = {kind: turns(kind) for kind in KINDS}
FACES = [((0, 3, 7, 4), (-1, 0, 0)), ((1, 2, 6, 5), (1, 0, 0)), ((0, 1, 5, 4), (0, -1, 0)), ((3, 2, 6, 7), (0, 1, 0)), ((0, 1, 2, 3), (0, 0, -1)), ((4, 5, 6, 7), (0, 0, 1))]


def pieces(kind):
    """Corners of the elements that one cube is cut into, so that neighboring cubes fit."""
    c = [np.array(p, float) for p in CUBE]
    if kind == 'hex':
        return [c]
    if kind == 'wedge':
        return [[c[0], c[1], c[2], c[4], c[5], c[6]], [c[0], c[2], c[3], c[4], c[6], c[7]]]
    if kind == 'pyramid':
        out, middle = [], np.full(3, .5)
        for quad, normal in FACES:
            base = [c[i] for i in quad]
            if np.dot(np.cross(base[1] - base[0], base[2] - base[0]), middle - base[0]) < 0:
                base = base[::-1]
            out.append(base + [middle])
        return out
    out = []
    for order in itertools.permutations(range(3)):
        steps = np.eye(3)[list(order)]
        tet = [np.zeros(3), steps[0], steps[0] + steps[1], np.ones(3)]
        if np.linalg.det(np.array(tet[1:]) - tet[0]) < 0:
            tet[1], tet[2] = tet[2], tet[1]
        out.append(tet)
    return out


class Mesh:
    def __init__(self):
        self.number, self.nodes = {}, []

    def node(self, place):
        key = tuple(np.round(np.asarray(place) * 1e4).astype(int))
        if key not in self.number:
            self.number[key] = len(self.nodes); self.nodes.append(np.asarray(place, float))
        return self.number[key]

    def element(self, corners, edges, sides, count):
        places = list(corners) + [np.mean([corners[i - 1] for i in group], axis=0) for group in list(edges) + list(sides)]
        return [self.node(place) for place in places[:count]]


def body(rng):
    """A mesh by lot: nodes, blocks (id, type, elements), names, and per name the area, and the volume."""
    size = rng.integers(2, 4, 3)
    full = rng.random(size) < .75
    full.flat[rng.integers(full.size)] = True
    kind, mesh = str(rng.choice(list(KINDS))), Mesh()
    (corners, edges, sides), base, forms = KINDS[kind]
    names, count = forms[rng.integers(len(forms))]
    solids_there, owner = rng.random() < .75, rng.integers(0, int(rng.integers(1, 4)), size)
    cells = {}
    for at in map(tuple, np.argwhere(full)):
        for piece in pieces(kind):
            order = TURNS[kind][rng.integers(len(TURNS[kind]))]
            turned = [piece[i] + at for i in order]
            cells.setdefault(int(owner[at]), []).append(mesh.element(turned, edges, sides, count))
    # The square sides of the cubes, cut as the solids are: (where, corners in order, owner on this side, solid beyond)
    shells, area_of, inner = {}, {}, 0
    third = 3 if kind == 'tet' or kind == 'wedge' else 4
    with_shells = 'all' if not solids_there else str(rng.choice(['none', 'some', 'inside too']))
    shell_names = SHELLS[4][rng.integers(3)] if third == 4 else SHELLS[3][rng.integers(2)]
    quad_names = SHELLS[4][rng.integers(3)]
    linear = rng.normal(size=(3, 3)); linear += 2.5 * np.sign(np.linalg.det(linear) or 1) * np.eye(3)
    if np.linalg.det(linear) < 0:
        linear[0] *= -1
    square = lambda normal: np.linalg.norm(np.cross(*[linear @ np.eye(3)[i] for i in range(3) if not normal[i]]))
    for at in map(tuple, np.argwhere(full)):
        for quad, normal in FACES:
            beyond = tuple(np.add(at, normal))
            outside = not (all(0 <= b < s for b, s in zip(beyond, size)) and full[beyond])
            c = [np.array(CUBE[i], float) + at for i in quad]
            if kind == 'tet' or (kind == 'wedge' and normal[2]):              # the diagonal of the solids' own cut
                low, high = int(np.argmin([p.sum() for p in c])), int(np.argmax([p.sum() for p in c]))
                c = c[low:] + c[:low]
                parts = [[c[0], c[1], c[2]], [c[0], c[2], c[3]]]
                assert abs(high - low) == 2
            else:
                parts = [c]
            use = with_shells == 'all' and outside or with_shells != 'none' and rng.random() < .3 and (outside or with_shells == 'inside too' and at < beyond)
            block = 'solid', int(owner[at])
            if use:
                block = 'shell', int(rng.integers(2)), len(parts[0])
                for part in parts:
                    part = part[::-1] if rng.random() < .5 else part
                    shift = rng.integers(len(part)); part = part[shift:] + part[:shift]
                    ring = [(i + 1, (i + 1) % len(part) + 1) for i in range(len(part))]
                    form = shell_names if len(part) == third else quad_names if len(part) == 4 else SHELLS[3][0]
                    shells.setdefault(block, (form, []))[1].append(mesh.element(part, ring, [tuple(range(1, len(part) + 1))], form[1]))
                inner += not outside
            if outside:
                area_of[block] = area_of.get(block, 0.) + square(normal)
    ids, listed, blocks, label = rng.permutation(np.arange(1, 60)), [], [], {}
    entries = ([(('solid', k), names[rng.integers(len(names))], v) for k, v in cells.items()] if solids_there else []) + [
        (k, form[0][rng.integers(len(form[0]))], v) for k, (form, v) in shells.items()]
    entries = [entries[i] for i in rng.permutation(len(entries))]
    named = rng.random() < .6
    for number, (key, form, elements) in enumerate(entries):
        text = f'{key[0]} {"-".join(map(str, key[1:]))}' if named and rng.random() < .8 else ''
        label[key] = text or f'Block {ids[number]}'
        listed.append(text); blocks.append((int(ids[number]), form, np.array(elements)))
    if rng.random() < .3:                                       # an empty block, and one of beams
        blocks.append((98, 'HEX8', np.zeros((0, 8), int))); listed.append('empty')
        blocks.append((99, 'BEAM2', np.array([[0, 1], [1, 2]]))); listed.append('spars')
    nodes = (np.array(mesh.nodes) + rng.normal(size=3)) @ linear.T
    want = {label[key]: area for key, area in area_of.items()}
    what = f'{kind}{count if solids_there else ""} {"solids" if solids_there else "no solids"}, shells {with_shells}' + (f' ({inner} inside)' if inner else '')
    return nodes, blocks, listed if named else None, want, full.sum() * abs(np.linalg.det(linear)), what


def write(path, nodes, blocks, names, form, rng):
    """As the Exodus library lays a file out, with coordinates in one table or three."""
    together = rng.random() < .3
    if form.startswith('scipy'):
        from scipy.io import netcdf_file
        file = netcdf_file(str(path), 'w', version=int(form[-1]))
        dimension, variable = file.createDimension, lambda name, kind, dims: file.createVariable(name, kind, dims)
        letters = lambda rows: np.array(rows, 'S1')
    else:
        file = netCDF4.Dataset(str(path), 'w', format=form)
        dimension, variable = file.createDimension, lambda name, kind, dims: file.createVariable(name, {'c': 'S1', 'i': 'i4', 'd': 'f8', 'f': 'f4'}[kind], dims)
        letters = lambda rows: np.array(rows, 'S1')
    file.title = 'by lot'
    for name, size in (('len_name', 33), ('num_dim', 3), ('num_nodes', len(nodes)), ('num_el_blk', len(blocks))):
        dimension(name, size)
    if together:
        variable('coord', 'd', ('num_dim', 'num_nodes'))[:] = nodes.T
    else:
        for axis, values in zip('xyz', nodes.T):
            variable(f'coord{axis}', 'd', ('num_nodes',))[:] = values
    prop = variable('eb_prop1', 'i', ('num_el_blk',)); prop[:] = [b[0] for b in blocks]
    prop.name_ = 'ID'
    if names is not None:
        variable('eb_names', 'c', ('num_el_blk', 'len_name'))[:] = letters([list(name.ljust(33, '\0')) for name in names])
    for i, (_id, kind, cells) in enumerate(blocks, 1):
        if len(cells):
            dimension(f'num_el_in_blk{i}', len(cells)); dimension(f'num_nod_per_el{i}', cells.shape[1])
            connect = variable(f'connect{i}', 'i', (f'num_el_in_blk{i}', f'num_nod_per_el{i}'))
            connect[:] = cells + 1
            connect.elem_type = kind
    file.close()


def main(count, seed):
    wrong = 0
    forms = ['scipy 1', 'scipy 2'] + (['NETCDF3_CLASSIC', 'NETCDF3_64BIT_OFFSET', 'NETCDF3_64BIT_DATA', 'NETCDF4', 'NETCDF4_CLASSIC'] if netCDF4 else [])
    kinds = {}
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'mesh.exo'
        for number in range(count):
            rng = np.random.default_rng([seed, number])
            nodes, blocks, names, want, volume, what = body(rng)
            form = forms[number % len(forms)]
            write(path, nodes, blocks, names, form, rng)
            try:
                triangles, block, found = read_exodus(path)
            except ValueError as error:
                expected = form == 'NETCDF3_64BIT_DATA' and '64bit off' in str(error) or form.startswith('NETCDF4') and not h5py and 'h5py' in str(error)
                wrong += not expected
                kinds[f'{form}: refused with a way out' if expected else 'refused'] = kinds.get(f'{form}: refused with a way out' if expected else 'refused', 0) + 1
                if not expected:
                    print(f'WRONG body {number}, {what}, {form}: refused: {error}')
                continue
            cross = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
            areas = {name: .5 * np.linalg.norm(cross[block == i], axis=1).sum() for i, name in enumerate(found)}
            solid = 'no solids' not in what and 'shells none' in what
            enclosed = np.einsum('ij,ij->', triangles[:, 0], cross) / 6
            right = set(areas) == set(want) and all(abs(areas[k] - want[k]) < 1e-6 * sum(want.values()) for k in want)
            right &= not solid or (abs(enclosed - volume) < 1e-6 * volume and np.abs(cross.sum(0)).max() < 1e-6 * sum(want.values()))
            wrong += not right
            key = what.split(' (')[0]
            kinds[key] = kinds.get(key, 0) + 1
            if not right:
                print(f'WRONG body {number}, {what}, {form}: areas {areas}, meant {want}; volume {enclosed:.6g}, meant {volume:.6g}')
        print(f'{count} files: ' + ', '.join(f'{n} {k}' for k, n in sorted(kinds.items())))

        # Broken files and others that end in .exo. None may end in anything but a message with the name of the file.
        rng = np.random.default_rng(seed)
        nodes, blocks, names, *_ = body(np.random.default_rng([seed, 5]))
        write(path, nodes, blocks, names, 'scipy 2', rng)
        good, bad = path.read_bytes(), 0
        tries = [('empty', b''), ('text', b'solid x\nendsolid x\n'), ('zeros', bytes(5000))]
        tries += [(f'cut at {n}', good[:n]) for n in np.linspace(4, len(good) - 1, 60).astype(int)]
        for n in range(200):
            damaged = bytearray(good)
            for place in rng.integers(4, len(good), int(rng.integers(1, 6))):
                damaged[place] = int(rng.integers(256))
            tries.append((f'damaged {n}', bytes(damaged)))
        refused = 0
        for name, content in tries:
            path.write_bytes(content)
            try:
                read_exodus(path)
            except ValueError as error:
                refused += 1
                if str(path) not in str(error):
                    bad += 1; print(f'WRONG {name}: the message does not name the file: {error}')
            except Exception as error:
                bad += 1; print(f'WRONG {name}: {type(error).__name__}: {str(error)[:150]}')
        print(f'{len(tries)} broken files: {refused} refused, {len(tries) - refused - bad} still readable')
        wrong += bad
    print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
    return wrong


if __name__ == '__main__':
    sys.exit(bool(main(*(int(sys.argv[i]) if len(sys.argv) > i else value for i, value in ((2, 400), (3, 1))))))
