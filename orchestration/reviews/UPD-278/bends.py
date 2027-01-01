"""bends.py CHECKOUT [CHECKOUT…]: does a bend of 25, 35 or 50 degrees need finer triangles? Against GHOST's exact solution.

A tube of 0.1 m radius, 0.3 m long, that narrows with this bend to 0.06 m and ends there in a flat lid, both ends alike, at 1.5
and 3 GHz, 361 looks from end to end. For each checkout: unknowns, the error of the whole field, and how far levels within 40 dB of
the strongest one are off.
"""
import os
import subprocess
import sys

import numpy as np


def solve(tree):
    sys.path[:0] = [tree, tree + '/tools/GHOST']
    from GRIM_Backend.po.calculation import full_wave, round_body
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
    from GRIM_Backend.tests.test_assembly_mesh import round_mesh
    from GRIM_Backend.tests.test_po_full_wave import toward_radar
    looks = toward_radar(*np.arange(0., 180.5, .5))
    for bend in (25, 35, 50):
        down = .04 / np.tan(np.radians(bend))
        line = np.array([(0, .15 + down), (.06, .15 + down), (.1, .15), (.1, -.15), (.06, -.15 - down), (0, -.15 - down)])
        body = round_body.RoundBody(np.array([0., 0., 1.]), np.zeros(3), line, np.zeros(5, int), 1., 0., 180)
        shape = MeshShape(round_mesh(line, 144))
        for ghz in (1.5, 3.0):
            exact = round_body.solved_fields(body, looks, np.array([ghz]))
            field, unknowns = full_wave.solved_fields(shape, looks, np.array([ghz]))
            level, right = (20 * np.log10(np.abs(each[:, 0, :2]) + 1e-30) for each in (field, exact))
            off = np.abs(level - right)[right > right.max() - 40]
            print(f"bend of {bend} deg, {ghz} GHz: {unknowns[0]:6,d} unknowns, {100 * np.linalg.norm(field - exact) / np.linalg.norm(exact):.2f}% of the whole, "
                  f"most {off.max():.2f} dB, 95% of the looks within {np.percentile(off, 95):.2f} dB", flush=True)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[2] == 'one':
        solve(os.path.abspath(sys.argv[1]))
    else:
        for each in sys.argv[1:]:
            print('==', os.path.basename(os.path.abspath(each)), flush=True)
            subprocess.run([sys.executable, '-W', 'ignore', os.path.abspath(__file__), each, 'one'], check=True)
