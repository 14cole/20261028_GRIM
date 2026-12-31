"""narrow_strips.py CHECKOUT x [ghz=1.5] [solve=1]: coatings on narrow strips and small patches.

A plate, 0.3 m long (y), 0.2 m wide (x) and 6 mm thick, with a coated strip along its front edge (+y) on both faces and the edge
itself, 2 to 40 mm wide, or a square patch of 2 to 40 mm in the middle of the upper face. Told: how much coated skin GRIM's
even triangles have against the drawn one, and with solve=1 the field against that of triangles with half the side.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "../UPD-274"), os.path.join(HERE, "../../checks/full_wave")]
from known import db, option

X, Y, Z = 0.2, 0.3, 0.006


def cut_box(xs, ys, z):
    """A box around the origin whose faces are cut at these x and y, triangles facing outward."""
    import numpy as np
    out = []

    def quad(a, b, c, d):
        out.extend(([a, b, c], [a, c, d]))

    for x0, x1 in zip(xs, xs[1:]):
        for y0, y1 in zip(ys, ys[1:]):
            quad((x0, y0, z / 2), (x1, y0, z / 2), (x1, y1, z / 2), (x0, y1, z / 2))
            quad((x0, y0, -z / 2), (x0, y1, -z / 2), (x1, y1, -z / 2), (x1, y0, -z / 2))
    for x0, x1 in zip(xs, xs[1:]):
        quad((x0, ys[0], -z / 2), (x1, ys[0], -z / 2), (x1, ys[0], z / 2), (x0, ys[0], z / 2))
        quad((x1, ys[-1], -z / 2), (x0, ys[-1], -z / 2), (x0, ys[-1], z / 2), (x1, ys[-1], z / 2))
    for y0, y1 in zip(ys, ys[1:]):
        quad((xs[-1], y0, -z / 2), (xs[-1], y1, -z / 2), (xs[-1], y1, z / 2), (xs[-1], y0, z / 2))
        quad((xs[0], y1, -z / 2), (xs[0], y0, -z / 2), (xs[0], y0, z / 2), (xs[0], y1, z / 2))
    return np.array(out, float)


def main():
    import numpy as np
    from by_sides import C0, ETA0, solved_with
    from coated_round import ohms
    from GRIM_Backend.po.calculation import full_wave as fw
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
    ghz = float(option.get("ghz", 1.5))
    for kind in ("strip", "patch"):
        for wide in (0.002, 0.005, 0.01, 0.02, 0.04):
            xs, ys = [-X / 2, X / 2], [-Y / 2, Y / 2]
            if kind == "strip":
                ys = [-Y / 2, Y / 2 - wide, Y / 2]
            else:
                xs, ys = [-X / 2, -wide / 2, wide / 2, X / 2], [-Y / 2, -wide / 2, wide / 2, Y / 2]
            mesh = cut_box(xs, ys, Z)
            middle = mesh.mean(axis=1)
            coat = middle[:, 1] > Y / 2 - wide - 1e-9 if kind == "strip" else (np.abs(middle[:, :2]) < wide / 2).all(axis=1) & (middle[:, 2] > Z / 2 - 1e-9)
            shape = MeshShape(mesh)
            skin = fw.skin_of(shape)
            assert len(skin.faces) == len(mesh), "triangles left out"
            value = ohms("magnetic", ghz)
            plan = fw.Plan(fw.Size.of(shape, shape.area[coat].sum() / shape.area.sum()), [ghz], 724, np.array([[value / ETA0]]))
            side = plan.largest()[1]
            made = fw.even(skin._replace(coat=coat.astype(np.int32)), side)
            t = made.triangles
            area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2
            said = (f"{kind} {1000 * wide:g} mm wide, triangles with sides of {1000 * side:.0f} mm: {len(t)} of them, {(made.coat > 0).sum()} coated, "
                    f"coated skin {area[made.coat > 0].sum() / shape.area[coat].sum():.4f} of the drawn one, all skin {area.sum() / shape.area.sum():.4f}, thinnest triangle {(2 * area / np.linalg.norm(t - np.roll(t, 1, axis=1), axis=2).max(axis=1)).min() * 1000:.2f} mm high")
            if option.get("solve") == "1":
                wave = C0 / ghz / 1e9
                coarse = solved_with(mesh, coat, [value], ghz, side / wave)[0]
                fine = solved_with(mesh, coat, [value], ghz, side / wave / 2)[0]
                bare = solved_with(mesh, np.zeros(len(mesh)), [], ghz, side / wave / 2)[0]
                right = db(fine)
                near = right > right.max(axis=0) - 30
                said += (f"; field against half the side within 30 dB of the peak at most {np.abs(db(coarse) - right)[near].max():.2f} dB, 3 dB at {100 * np.mean(np.abs(db(coarse) - right) < 3):.1f}% of all looks"
                         f"; what the coating changes: up to {np.abs(db(bare) - right)[near].max():.1f} dB")
            print(said, flush=True)


if __name__ == "__main__":
    main()
