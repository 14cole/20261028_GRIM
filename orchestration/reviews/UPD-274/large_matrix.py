"""large_matrix.py CHECKOUT x [ghz=12]: are the numbers of a matrix right that is too large for this computer?

The even triangles of the example rocket at a high frequency. Some of them far apart in the list, and their neighbors, are taken
out as a mesh of their own. What GRIM adds to the matrix for them must be the same, whether they are tested as
part of the whole body (only their rows are made, which takes little memory) or alone.
"""
import os
import sys
import time

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from known import option, tree                          # reads the arguments, too


def main():
    import numpy as np
    from GRIM_Backend.geometry.surface import read_surface_blocks
    from GRIM_Backend.po.calculation import full_wave as fw
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape, to_axis_frame
    ghz = float(option.get("ghz", 12))
    shape = MeshShape(to_axis_frame(read_surface_blocks(tree + "/GRIM_Backend/po/example/rocket.exo")[0]) * 0.0254)
    size, begun = fw.Size.of(shape), time.time()
    skin = fw.even(fw.skin_of(shape), size.side(ghz))
    whole = fw.System(skin, ghz)
    print(f"{ghz:g} GHz: {len(skin.faces):,} triangles, {whole.size:,} unknowns, whose matrix has {whole.size ** 2 / 2 ** 31:.1f} times 2^31 numbers "
          f"({8 * whole.size ** 2 / 1e9:.0f} GB); triangles in {time.time() - begun:.0f} s", flush=True)
    count, chosen = len(skin.faces), set()
    owners = {}
    for number, sides in enumerate(np.abs(whole.electric)):
        for side in sides:
            owners.setdefault(int(side), []).append(number)
    for seed in np.linspace(0, count - 1, 12).astype(int):      # each with its neighbors and theirs
        near = {int(seed)}
        for _ in range(3):
            near |= {other for one in near for side in np.abs(whole.electric[one]) for other in owners[int(side)]}
        chosen |= near
    some = np.array(sorted(chosen))
    alone = fw.System(fw.Skin(skin.points, skin.faces[some], skin.part[some], skin.coat[some]), ghz)
    # The numbers of the same sides in both, and whether their signs agree.
    pairs = {}
    for i, one in enumerate(some):
        for a, b in zip(whole.electric[one], alone.electric[i]):
            pairs[abs(int(b))] = (abs(int(a)), np.sign(a) * np.sign(b))
    inner = [b for b, (a, _s) in pairs.items() if all(owner in chosen for owner in owners[a])]
    small = np.zeros((alone.size, alone.size), complex)
    for first in range(0, len(some), 48):
        rows, found = alone.rows(np.arange(first, min(first + 48, len(some))))
        small[rows] += found
    large, begun = {}, time.time()
    for first in range(0, len(some), 48):
        rows, found = whole.rows(some[first:first + 48])
        for row, numbers in zip(rows, found):
            large[int(row) + 1] = large.get(int(row) + 1, 0) + numbers
    a = np.array([pairs[b][0] for b in inner])
    s = np.array([pairs[b][1] for b in inner])
    b = np.array(inner)
    here = np.array([large[each][a - 1] for each in a]) * s[:, None] * s
    there = small[np.ix_(b - 1, b - 1)]
    print(f"{len(some)} triangles from number {some[0]:,} to {some[-1]:,}, {len(b)} sides between them, numbered up to {a.max():,}: largest difference "
          f"{np.abs(here - there).max() / np.abs(there).max():.1e} of the largest number ({time.time() - begun:.0f} s)", flush=True)


if __name__ == "__main__":
    main()
