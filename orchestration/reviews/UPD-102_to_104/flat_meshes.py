"""Which meshes the new check for an area refuses: real ones of any size and place, thin ones, and ones without an area."""
import os, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.path.join(os.environ['TREE'], 'tools', 'GHOST'))
import numpy as np
from tests.test_assembly_features import write_stl, box
from ghost_backend.geometry.surface import read_surface_blocks
d = Path(tempfile.mkdtemp()); b = np.asarray(box(), float); rng = np.random.default_rng(1)
turn = np.linalg.qr(rng.normal(size=(3, 3)))[0]
needle = b*[1e-3, 100., 1e-3]
def fine(length, wide, n):       # a strip of n x 1 squares, each cut in two
    y = np.linspace(0, length, n+1); a = np.stack([np.zeros(n), y[:-1], np.zeros(n)], 1); c = np.stack([np.full(n, wide), y[:-1], np.zeros(n)], 1); e = a + [0, length/n, 0]; f = c + [0, length/n, 0]
    return np.concatenate([np.stack([a, c, f], 1), np.stack([a, f, e], 1)])
for name, t, ok in (('box', b, True), ('box of 1 micrometer', b*1e-6, True), ('box of 10 km', b*1e4, True), ('box 1000 km from the origin', b+1e6, True), ('needle 0.4 mm wide, 100 m long', needle, True),
                    ('strip 1 mm wide, 100 m long, 100,000 squares', fine(100., 1e-3, 100_000), True), ('wire strip 1 micrometer wide, 10 m long, 50,000 squares', fine(10., 1e-6, 50_000), True),
                    ('one flat plate', b[:2], True), ('one good triangle among lines', np.concatenate([b*[1., 0., 0.], b[:1]]), True),
                    ('only lines along x', b*[1., 0., 0.], False), ('only lines, turned', b*[1., 0., 0.] @ turn, False), ('only lines, turned and moved', b*[0., 3., 0.] @ turn + [5., 7., 11.], False), ('only points', b*0+1., False)):
    write_stl(d/'x.stl', t)
    try: got = f'read, {len(read_surface_blocks(str(d/"x.stl"))[0])} triangles'; right = ok
    except ValueError as e: got = 'refused: ' + str(e).split(': ', 1)[-1][:80]; right = not ok
    print('right' if right else 'WRONG', name, '|', got, flush=True)
