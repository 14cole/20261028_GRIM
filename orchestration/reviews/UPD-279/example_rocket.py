"""example_rocket.py CHECKOUT [bare|magnetic_100mil.csv] [save=FILE.npz]: GRIM's example rocket in Full wave against a finer one.

The rocket is solved by the tab's own path at 1.5 GHz, 181 azimuths from the nose to the tail at each of the elevations 0,
10, 20 and 30. example_rocket_bare.npz and example_rocket_coated.npz beside this file hold much finer solutions: sides of
0.08 wavelengths, each triangle at an edge or a tip cut twice, the electric equation alone on bare skin. They come from
../accuracy_goal/mirrored.py and aren't part of GRIM. "F" is the field in meters, (look, [VV, HH]), elevation first.

Bare takes half a minute and 1.3 GB, coated all over one and a half minutes and 4.2 GB (4 cores).
"""
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


def level(field):
    return 20 * np.log10(np.maximum(np.abs(field), 1e-30)) + 10 * np.log10(4 * np.pi)


def solved(tree, coating):
    from GRIM_Backend.datasets.grid import RcsGrid
    from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh

    example = tree / "GRIM_Backend/po/example"
    with tempfile.TemporaryDirectory() as folder:
        said = estimate_body_from_mesh(
            str(example / "rocket.exo"), units="inches", output_grim=str(Path(folder) / "rocket.grim"),
            frequencies_ghz=[1.5], azimuths_deg=list(np.arange(-90., 91.)), elevations_deg=[0., 10., 20., 30.],
            full_wave=True, block_coatings=dict.fromkeys(("nose", "body", "fins"), coating and str(example / coating)))
        grid = RcsGrid.load(said["output"])
        root = np.asarray(grid.rcs)[::-1, :, 0, :2]         # sqrt(sigma) by azimuth, elevation, [VV, HH]. The nose is at +y
    assert list(grid.polarizations)[:2] == ["VV", "HH"]
    return np.transpose(root, (1, 0, 2)).reshape(-1, 2) / np.sqrt(4 * np.pi)


def main():
    tree = Path(sys.argv[1]).resolve()
    sys.path[:0] = [str(tree), str(tree / "tools/GHOST")]
    more = sys.argv[2:]
    save = next((each[5:] for each in more if each.startswith("save=")), None)
    coating = next((each for each in more if "=" not in each and each != "bare"), None)
    field = solved(tree, coating)
    if save:
        np.savez(save, F=field)
    mine, known = level(field), level(np.load(HERE / f"example_rocket_{'coated' if coating else 'bare'}.npz")["F"])
    up, off = known >= -40, np.abs(mine - known)
    print(f"{tree.name}, {coating or 'bare'}: {up.sum():,} looks above -40 dBsm, within 3 dB {100 * np.mean(off[up] < 3):.2f}%, "
          f"within 1 dB {100 * np.mean(off[up] < 1):.1f}%, largest miss {off[up].max():.1f} dB")
    for look, pol in np.argwhere(up & (off >= 3)):
        print(f"   elevation {10 * (look // 181):2d}, {look % 181:3d} degrees off the nose, {('VV', 'HH')[pol]}: "
              f"{mine[look, pol]:.1f} dBsm, finer {known[look, pol]:.1f}")


if __name__ == "__main__":
    main()
