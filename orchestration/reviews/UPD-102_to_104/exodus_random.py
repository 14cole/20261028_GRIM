"""Random Exodus meshes whose skin is known: cells of a grid as hexes, wedges or tets, some left out, with shells on some
faces (one quad, two triangles over either diagonal, or two triangles in two blocks), and nodes numbered at random.
Right: every side of a cell that touches no other cell counts once, for the block of its shell or else of its cell.

    exodus_random.py [MESHES] [SEED]
"""
import itertools, os, sys, tempfile
from collections import Counter
from pathlib import Path
sys.path.insert(0, os.path.join(os.environ['TREE'], 'tools', 'GHOST'))
import numpy as np
from tests.test_assembly_surface_files import write_exodus
from ghost_backend.geometry.surface import read_surface_blocks
count, seed = int(sys.argv[1]) if len(sys.argv) > 1 else 300, int(sys.argv[2]) if len(sys.argv) > 2 else 1
rng = np.random.default_rng(seed); folder = Path(tempfile.mkdtemp())
CUBE = np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]])
FACES = {(0,0,-1): (0,3,2,1), (0,0,1): (4,5,6,7), (0,-1,0): (0,1,5,4), (1,0,0): (1,2,6,5), (0,1,0): (2,3,7,6), (-1,0,0): (3,0,4,7)}


def tets(cell):
    """Six tets around the diagonal from corner 0 to 6; every face is cut from its corner that is nearest to 0 or 6."""
    return [[cell[0], cell[a], cell[b], cell[6]] for a, b in ((1, 2), (2, 3), (3, 7), (7, 4), (4, 5), (5, 1))]


def cut_of_tets(face):
    """The diagonal that these tets have on a face, as places in its node list: it goes through corner 0 or 6."""
    return next(k for k, node in enumerate(face) if node in (0, 6))


wrong, kinds = [], Counter()
for number in range(count):
    size = rng.integers(1, 4, 3); there = rng.random(size) < rng.uniform(.5, 1.)
    if not there.any(): there[0, 0, 0] = True
    shape = size + 1; at = lambda p: int(np.ravel_multi_index(tuple(p), shape))
    corners = np.array(list(np.ndindex(*shape)), float); order = rng.permutation(len(corners)); nodes = corners[np.argsort(order)]
    only = str(rng.choice(['mixed', 'HEX8', 'TETRA4', 'WEDGE6'], p=[.4, .3, .2, .1])); blocks, wanted = {}, Counter()
    kind_of = {}
    for cell in map(tuple, np.argwhere(there)): kind_of[cell] = str(rng.choice(['HEX8', 'WEDGE6', 'TETRA4'])) if only == 'mixed' else only
    # each kind of cell in one or two blocks
    name_of = {cell: f'{kind} {rng.integers(2)}' for cell, kind in kind_of.items()}
    for cell, kind in kind_of.items():
        c = [order[at(np.array(cell)+k)] for k in CUBE]
        blocks.setdefault(name_of[cell], (kind, []))[1].extend({'HEX8': [c], 'WEDGE6': [[c[0], c[1], c[2], c[4], c[5], c[6]], [c[0], c[2], c[3], c[4], c[6], c[7]]], 'TETRA4': tets(c)}[kind])
    share = rng.uniform(0, .7)
    for cell in kind_of:
        for way, face in FACES.items():
            beside = tuple(np.array(cell) + way); inner = beside in kind_of
            if inner and (cell > beside or rng.random() > .1):
                continue                                        # a shell between two solids now and then: no skin either
            block = name_of[cell]; quad = [order[at(np.array(cell)+CUBE[k])] for k in face]
            if rng.random() < share or inner:
                # what the cell itself has on this face: a quad, or triangles over one diagonal
                kind = kind_of[cell]; cut = kind == 'TETRA4' or kind == 'WEDGE6' and way[2]
                k = cut_of_tets(face) if kind == 'TETRA4' else next((i for i, node in enumerate(face) if node in (0, 4)), 0) if cut else int(rng.integers(2))
                if inner and (cut or (kind_of[beside] == 'TETRA4' or kind_of[beside] == 'WEDGE6' and way[2])): k = None        # its other side can be cut the other way
                halves = None if k is None else [[quad[(k+i) % 4] for i in (0, 1, 2)], [quad[(k+i) % 4] for i in (0, 2, 3)]]
                choice = 'quad' if halves is None else str(rng.choice(['quad', 'two triangles', 'two blocks']))
                kinds[f'{choice} on {kind}{" inside" if inner else ""}'] += 1
                if choice == 'quad':
                    block = f'S {rng.integers(2)}'; blocks.setdefault(block, ('SHELL4', []))[1].append(quad)
                    if not inner: wanted[block] += 1.
                elif choice == 'two triangles':
                    block = f'T {rng.integers(2)}'; blocks.setdefault(block, ('TRISHELL3', []))[1].extend(halves)
                    if not inner: wanted[block] += 1.
                else:
                    for k, half in enumerate(halves):
                        blocks.setdefault(f'T {k}', ('TRISHELL3', []))[1].append(half)
                        if not inner: wanted[f'T {k}'] += .5
            elif not inner:
                wanted[block] += 1.
    names = list(blocks); path = folder/f'{number}.exo'
    write_exodus(str(path), nodes, [(k+1, blocks[n][0], np.array(blocks[n][1])) for k, n in enumerate(names)], names)
    try:
        t, b, found = read_surface_blocks(str(path)); size = np.linalg.norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]), axis=1)/2
        got = {n: round(float(size[b == k].sum()), 6) for k, n in enumerate(found)}
        volume = abs(np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum()/6)
    except Exception as e: got, volume = f'{type(e).__name__}: {str(e)[-120:]}', None
    want = {n: round(v, 6) for n, v in wanted.items() if v}
    if got != want: wrong.append((number, only, want, got))
    path.unlink()
print(f'{count} meshes, {len(wrong)} wrong'); print('shells:', dict(kinds))
print('wrong by kind:', Counter(w[1] for w in wrong))
for w in wrong[:4]: print('  ', w)
