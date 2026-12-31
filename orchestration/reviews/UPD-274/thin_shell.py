"""thin_shell.py CHECKOUT KIT: a cup whose thin wall runs into itself where it is drawn coarsely.

The cup is 0.2 m wide and 0.4 m long, open at its -y end, its wall and its bottom 1 mm thick. The inner and the outer skin have as many sides, once with their corners
beside each other and once shifted by half a side, as two surfaces that CAD divides by themselves: then the inner skin
comes out through the outer one if the sides are few. Full wave against GHOST's solution of the round cup.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "../../checks/full_wave")]
from known import db, option, solved, tree                       # reads the arguments, too

import numpy as np
from bodies import round_field, volume, write_stl

RADIUS, WALL, LONG = 0.1, 0.001, 0.4


def cup(sides, shift, rings=12):
    """The closed skin of the cup along y, its inner corners turned by this part of a side."""
    def ring(radius, turn, y):
        angle = (np.arange(sides) + turn) * 2 * math.pi / sides
        return np.stack([radius * np.cos(angle), np.full(sides, y), radius * np.sin(angle)], 1)

    outer = [ring(RADIUS, 0.0, y) for y in np.linspace(-LONG / 2, LONG / 2, rings + 1)]
    inner = [ring(RADIUS - WALL, shift, y) for y in np.linspace(-LONG / 2, LONG / 2 - WALL, rings + 1)]
    faces = []

    def quad(a, b, c, d):
        faces.extend(([a, b, c], [a, c, d]))

    for i in range(sides):
        j = (i + 1) % sides
        for low, high in zip(range(rings), range(1, rings + 1)):
            quad(outer[low][i], outer[high][i], outer[high][j], outer[low][j])
            quad(inner[low][i], inner[low][j], inner[high][j], inner[high][i])
        quad(outer[0][i], outer[0][j], inner[0][j], inner[0][i])                      # the lip
        faces.append([np.array([0.0, LONG / 2, 0.0]), outer[rings][j], outer[rings][i]])           # the two sides of the bottom
        faces.append([np.array([0.0, LONG / 2 - WALL, 0.0]), inner[rings][i], inner[rings][j]])
    mesh = np.array(faces)
    return mesh if volume(mesh) > 0 else mesh[:, ::-1]


def main():
    az, el = np.arange(-90.0, 90.1, 1.0), np.array([0.0, 20.0])
    line = [(0, LONG / 2), (RADIUS, LONG / 2), (RADIUS, -LONG / 2), (RADIUS - WALL, -LONG / 2), (RADIUS - WALL, LONG / 2 - WALL), (0, LONG / 2 - WALL)]
    folder = os.path.join(sys.argv[2], "thin_shell")
    os.makedirs(folder, exist_ok=True)
    for ghz in (1.0, 2.0):
        looks = [each.ravel() for each in np.meshgrid(az, el, indexing="ij")]
        exact = np.asarray(round_field(line, [ghz], *looks))[:, 0].reshape(len(az), len(el), 2)
        for sides, shift in ((72, 0.0), (72, 0.5), (16, 0.0), (16, 0.5), (12, 0.5)):
            sag = RADIUS * (1 - math.cos(math.pi / sides))
            path = os.path.join(folder, f"cup_{sides}_{shift}.stl")
            write_stl(path, cup(sides, shift))
            try:
                field, record, made = solved(path, [ghz], az, el)
            except ValueError as exc:
                print(f"{ghz} GHz, {sides} sides shifted by {shift}: refused: {exc}")
                continue
            mine, right = db(field[:, :, 0, :2]), db(exact)
            off = np.abs(mine - right)
            strong = right > right.max() - 20
            print(f"{ghz} GHz, {sides} sides, inner skin shifted by {shift} of a side (chords leave the round by {1000 * sag:.2f} mm, wall 1 mm): "
                  f"within 1 dB {100 * (off < 1).mean():.1f}%, 3 dB {100 * (off < 3).mean():.1f}%, most {off.max():.1f} dB, "
                  f"{off[strong].max():.1f} dB within 20 dB of the peak; {record.get('unknowns', '')} unknowns; {made['warnings']}", flush=True)


if __name__ == "__main__":
    main()
