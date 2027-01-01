"""share_margins.py CHECKOUT [times=6]: the new test of the share (a thin closed box on its false resonance) with other
shares, threads and corners moved by about 1e-12 m: how far it is from its limits (above 3 dB without a share, below 0.2 dB with it)."""
import sys
sys.path.insert(0, sys.argv[1])
import numpy as np
from unittest import mock
from GRIM_Backend.po.calculation import full_wave
from GRIM_Backend.po.calculation.full_wave import System, even, skin_of
from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
from GRIM_Backend.tests.test_assembly_features import box
from GRIM_Backend.tests.test_po_full_wave import toward_radar, level

times = int(next((a.split("=")[1] for a in sys.argv if a.startswith("times=")), 6))
random = np.random.default_rng(1)
for again in range(times):
    mesh = np.array(box((0.15, 0.15, 0.0127)), float)
    if again:
        corners, number = np.unique(mesh.reshape(-1, 3), axis=0, return_inverse=True)
        mesh = (corners + random.normal(0.0, 1e-12, corners.shape))[number.ravel()].reshape(-1, 3, 3)
    skin = even(skin_of(MeshShape(mesh)), 0.0233)
    looks = toward_radar(20.0, 50.0, 80.0, 110.0, 140.0)
    threads = 1 + again % 4

    def solved(ghz, share):
        with mock.patch.object(full_wave, "_SHARE", share):
            system = System(skin, ghz, threads)
            system.fill()
            matrix = system.matrix.copy()
            system.factor()
            return matrix, system.fields(looks)[:, :2]

    ghz, steps = 1.4137, []
    for _again in range(2):
        there, slope = solved(ghz, 0.0)[0], (solved(ghz + 2e-4, 0.0)[0] - solved(ghz - 2e-4, 0.0)[0]) / 4e-4
        inverse = np.linalg.eigvals(np.linalg.solve(there.astype(complex), slope))
        ghz -= (1.0 / inverse[np.argmax(np.abs(inverse))]).real
        steps.append(ghz)
    beside = (solved(ghz - 5e-4, 0.0)[1] + solved(ghz + 5e-4, 0.0)[1]) / 2.0
    off = lambda share, away=1e-6: np.abs(level(solved(ghz + away, share)[1]) - level(beside)).max()
    print(f"{again}: {len(skin.faces)} triangles, {threads} threads, resonance {1e3*steps[0]:.5f}, {1e3*steps[1]:.5f} MHz | a kilohertz beside it: "
          + ", ".join(f"share {share:g} {off(share):.3f} dB" for share in (0.0, 0.002, 0.005, 0.01, 0.05))
          + f" | on it: none {off(0.0, 0.0):.1f} dB, .01 {off(0.01, 0.0):.3f} dB", flush=True)
