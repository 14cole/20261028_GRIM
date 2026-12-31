"""plate_faces.py CHECKOUT x GHZ SKIN [size=0.3,0.2,0.004] [what=faces|all|edges|front] [side=0.22;0.11] [fine=0.045]: a coated plate whose edges are bare.

A plate, meters: length along y, width along x, thickness along z. what=faces coats the two large faces, edges the four narrow ones,
front one narrow one (at +y), all everything. GRIM's solver on triangles with these sides in wavelengths (0.22 is what a large
vehicle gets, 0.11 a small one), against itself on fine ones, VV and HH from nose to tail at the elevations 0, 10, 20 and 30.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "../UPD-274"), os.path.join(HERE, "../../checks/full_wave")]
from known import db, option


def main():
    import numpy as np
    from bodies import box
    from by_sides import solved_with
    from coated_round import ohms
    ghz, skin = float(sys.argv[3]), sys.argv[4]
    y, x, z = map(float, option.get("size", "0.3,0.2,0.004").split(","))
    mesh = box((-x / 2, -y / 2, -z / 2), (x / 2, y / 2, z / 2))
    normal = np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0])
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    flat = np.abs(normal[:, 2]) > 0.5
    value = ohms(skin, ghz)

    for what in option.get("what", "faces").split(";"):
        coat = {"faces": flat, "edges": ~flat, "front": normal[:, 1] > 0.5, "all": np.ones(len(mesh), bool)}[what]
        right, count, took = solved_with(mesh, coat, [value], ghz, float(option.get("fine", 0.045)))
        level = db(right) - db(right).max(axis=0)
        print(f"== plate {y} x {x} x {z} m at {ghz:g} GHz, {value:.3g} ohm on {what}; the fine one has {count:,} unknowns ({took:.0f} s), peaks {db(right).max(axis=0).round(1)}")
        for side in map(float, option.get("side", "0.22;0.11").split(";")):
            field, count, took = solved_with(mesh, coat, [value], ghz, side)
            off = db(field) - db(right)
            print(f"   sides of {side:g} wavelengths, {count:,} unknowns: " + " | ".join(
                f"{label} within 1 dB {100 * np.mean(np.abs(off[:, p]) < 1):5.1f}%, 3 dB {100 * np.mean(np.abs(off[:, p]) < 3):5.1f}%, most {np.abs(off[:, p]).max():5.2f}, "
                f"within 20 dB of the peak {np.abs(off[level[:, p] > -20, p]).max():4.2f}, mean {off[level[:, p] > -30, p].mean():+.2f}" for p, label in enumerate(("VV", "HH"))), flush=True)


if __name__ == "__main__":
    main()
