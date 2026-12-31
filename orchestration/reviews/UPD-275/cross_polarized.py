"""cross_polarized.py CHECKOUT x [ghz=1.5] [skin=60+90j]: VH of coated bodies, with its sign.

An irregular box with a cut corner, one block bare and one coated, is seen from one direction and then rolled about the line of
sight by 20, 45, 90 and 160 degrees. The field of the rolled body follows exactly from VV, HH and VH of the first one; so VH
has to be right, with its sign and phase, for all of them to agree. Told: the largest difference per the largest field.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "../UPD-274"), os.path.join(HERE, "../../checks/full_wave")]
from known import option, solved, tree  # noqa: F401  (puts the checkout on the path)


def body():
    """A wedge-like solid without any symmetry: six corners of a box are moved."""
    import numpy as np
    corners = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], float)
    corners += np.array([[0, 0, 0], [.1, .2, 0], [-.2, .15, .1], [0, 0, .2], [.3, .1, -.2], [0, -.1, .1], [-.35, -.3, -.1], [.1, 0, 0]])
    corners = (corners - corners.mean(axis=0)) * [0.16, 0.24, 0.1]
    quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    t = np.array([[corners[q[i]] for i in three] for q in quads for three in ((0, 1, 2), (0, 2, 3))])
    volume = np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6
    assert volume > 0
    return t, np.repeat([0, 1, 1, 0, 1, 0], 2)


def main():
    import numpy as np
    from coated_round import coating, write_blocks
    from ghost_backend.assembly.fields import radar_frame_basis
    ghz, work = float(option.get("ghz", 1.5)), tempfile.mkdtemp()
    ram = coating(work, option.get("skin", "60+90j"))
    t, block = body()
    az, el = 25.0, 15.0
    basis = radar_frame_basis([az], [el])
    print("basis:", [np.round(np.asarray(each)[0], 3).tolist() for each in (basis if isinstance(basis, tuple) else (basis,))][:3])

    def frame():
        a, e = np.radians([az, el])
        r = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
        h = np.array([-np.sin(a), np.cos(a), 0.0])
        return r, np.cross(h, r), h

    r, v, h = frame()

    def field(mesh, name, **more):
        path = os.path.join(work, name + ".exo")
        write_blocks(path, mesh, block, ["bare", "coated"])
        return solved(path, [ghz], [az], [el], units="m", **more)[0][0, 0, 0]

    def tensor(f):
        vv, hh, vh = f
        return vv * np.outer(v, v) + hh * np.outer(h, h) + vh * (np.outer(v, h) + np.outer(h, v))

    for what, more in (("bare", {}), ("one block coated", dict(block_coatings={"bare": None, "coated": ram})),
                       ("both coated", dict(block_coatings={"bare": ram, "coated": ram}))):
        first = field(t, "first", **more)
        print(f"{what}: VV {first[0]:.5f}, HH {first[1]:.5f}, VH {first[2]:.5f} m")
        for roll in (20.0, 45.0, 90.0, 160.0):
            c, s = np.cos(np.radians(roll)), np.sin(np.radians(roll))
            k = np.array([[0, -r[2], r[1]], [r[2], 0, -r[0]], [-r[1], r[0], 0]])
            turn = np.eye(3) + s * k + (1 - c) * k @ k
            rolled = field(t @ turn.T, "rolled", **more)
            right = turn @ tensor(first) @ turn.T
            right = np.array([v @ right @ v, h @ right @ h, v @ right @ h])
            most = np.abs(first).max()
            wrong = np.array([right[0], right[1], -right[2]])
            print(f"   rolled by {roll:3.0f} degrees: VV, HH, VH off by {', '.join(f'{x:.2%}' for x in np.abs(rolled - right) / most)} of the largest field"
                  f" | VH {rolled[2]:.5f}, right {right[2]:.5f}; with VH's sign turned around it would be {np.abs(rolled - wrong).max() / most:.0%}", flush=True)


if __name__ == "__main__":
    main()
