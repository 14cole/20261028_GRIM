"""scatter.py CHECKOUT [times=8]: how much does the partly coated body of GRIM's test scatter with its triangles?

The mesh is the test's, each time with its corners moved by about 1e-12 m. Another computer's rounding does as much.
For each: unknowns, error of the whole, the largest miss, and the miss at the look that failed on Windows.
"""
import sys
import numpy as np
tree = sys.argv[1]
times = int(dict(each.split('=') for each in sys.argv[2:]).get('times', 8))
sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.tests import test_po_full_wave as T


def main():
    ghz, looks = np.array([2.0]), T.toward_radar(*np.arange(0.0, 181.0, 7.5))
    mesh, segments = T.round_mesh(T.OUTLINE, 90), len(T.OUTLINE) - 1
    front = mesh[:, :, 2].mean(axis=1) > T.OUTLINE[segments - 2, 1]
    coatings, rest = np.array([[0.16 + 0.45j], [0.9 + 0.2j]]), 2
    exact = T.round_body.solved_fields(T.by_hand(skin=[1] * (segments - 2) + [rest] * 2), looks, ghz, impedance=np.concatenate([[[0.0]], coatings]))
    points, number = np.unique(np.round(mesh.reshape(-1, 3), 9), axis=0, return_inverse=True)
    most = []
    for again in range(times):
        rng = np.random.default_rng(again)
        moved = points + (rng.normal(size=points.shape) * 1e-12 if again else 0.0)
        field, unknowns = T.solved_fields(T.MeshShape(moved[number.ravel()].reshape(-1, 3, 3), skin=np.where(front, 1, rest)), looks, ghz, impedance=coatings)
        off = T.level(field[..., :2]) - T.level(exact[..., :2])
        up = T.level(exact[..., :2]) > T.level(exact[..., :2]).max() - 30
        most.append(np.abs(off).max())
        print(f"{again}: {unknowns[0]} unknowns, error {np.linalg.norm(field - exact) / np.linalg.norm(exact):.4f}, most {np.abs(off).max():.2f} dB at look {np.unravel_index(np.abs(off).argmax(), off.shape)[0] * 7.5:g} deg, "
              f"VV at 127.5 deg {off[17, 0, 0]:+.2f} dB; within 30 dB of the strongest look {np.abs(off)[up].max():.2f} dB", flush=True)
    print(f"most: {min(most):.2f} to {max(most):.2f} dB", flush=True)


if __name__ == '__main__':
    main()
