"""One triangle of a shell block over half of a hex's side, and the same over one of two hexes: what skin comes out, and is it closed?"""
import os, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.path.join(os.environ['TREE'], 'tools', 'GHOST'))
import numpy as np
from tests.test_assembly_surface_files import write_exodus, volume, area
from ghost_backend.geometry.surface import read_surface_blocks
CUBE = np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]], float); d = Path(tempfile.mkdtemp())
for name, blocks in (('hex alone', [(1, 'HEX8', [range(8)])]), ('both halves', [(1, 'HEX8', [range(8)]), (2, 'TRI3', [[4, 5, 6], [4, 6, 7]])]), ('one half', [(1, 'HEX8', [range(8)]), (2, 'TRI3', [[4, 5, 6]])]),
                     ('one half, the other way around', [(1, 'HEX8', [range(8)]), (2, 'TRI3', [[6, 5, 4]])]), ('one quad', [(1, 'HEX8', [range(8)]), (2, 'SHELL4', [[4, 5, 6, 7]])])):
    write_exodus(d/'x.exo', CUBE, [(n, k, [list(c) for c in cells]) for n, k, cells in blocks])
    try:
        t, b, names = read_surface_blocks(str(d/'x.exo')); print(f'{name:32} {len(t)} triangles, area {area(t):.2f} (right 6), volume {volume(t):.3f} (right 1), blocks {dict(zip(names, np.bincount(b).tolist()))}')
    except ValueError as e: print(f'{name:32} refused: {str(e)[-150:]}')
