"""company.py CHECKOUT KIT: does a frequency give the same alone as in a run with others, and do levels jump along a sweep?

Frequencies within 5% of the highest one of their group share its triangles. The example rocket at 1 GHz alone and together
with 1.04 GHz; and at 21 frequencies from 0.9 to 1.1 GHz, whose triangles change on the way: how far each one lies
from the straight line between its two neighbors, where the triangles change and elsewhere. Then the ball far from the
origin of its mesh, against its exact series.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "../../checks/full_wave")]
from known import db, solved, tree                       # reads the arguments, too

import numpy as np


def main():
    from bodies import ball_field, ball_mesh, looks_of, write_stl
    rocket = tree + "/GRIM_Backend/po/example/rocket.exo"
    az, el = np.arange(0.0, 360.0, 2.0), [0.0, 10.0]
    alone = solved(rocket, [1.0], az, el, units="in")[0]
    beside = solved(rocket, [1.0, 1.04], az, el, units="in")[0]
    a, b = alone[:, :, 0, :2], beside[:, :, 0, :2]
    off, top = np.abs(db(a) - db(b)), db(a).max()
    print(f"rocket at 1 GHz alone and beside 1.04 GHz: within 0.5 dB {100 * (off < 0.5).mean():.1f}%, 1 dB {100 * (off < 1).mean():.1f}%, most {off.max():.1f} dB "
          f"({db(a)[np.unravel_index(off.argmax(), off.shape)] - top:.0f} dB from the peak); rms of the difference {20 * np.log10(np.sqrt((np.abs(a - b) ** 2).mean() / (np.abs(a) ** 2).mean())):.0f} dB below the field", flush=True)
    ghz = [round(0.9 + 0.01 * i, 4) for i in range(21)]
    field = solved(rocket, ghz, az, el, units="in")[0][..., :2]
    top = 1.1
    borders = []
    for one in reversed(ghz):
        if one < 0.95 * top:
            borders.append(ghz.index(one))                     # this one and the next higher have different triangles
            top = one
    bend = np.abs(field[:, :, 1:-1] - (field[:, :, 2:] + field[:, :, :-2]) / 2)
    rms = np.sqrt((bend ** 2).mean(axis=(0, 1, 3)) / (np.abs(field) ** 2).mean())
    near = {i - 1 for i in borders} | set(borders)
    print("21 frequencies: triangles change above", [ghz[i] for i in borders], "GHz; out of the line of the neighbors, of the field (rms):",
          " ".join(f"{ghz[i + 1]:g}:{100 * value:.1f}%{'*' if i in near else ''}" for i, value in enumerate(rms)), flush=True)
    folder = tempfile.mkdtemp()
    for shift in ((0, 0, 0), (30, -50, 80), (1000, 0, 0)):
        path = os.path.join(folder, "ball.stl")
        write_stl(path, ball_mesh(0.1, 4) + np.array(shift, float))
        looks = np.arange(0.0, 180.0, 7.0)
        try:
            found = solved(path, [1.5], looks, [0.0, 30.0], units="m")[0][:, :, 0, :2]
        except ValueError as exc:
            print(f"ball at {shift} m: refused: {exc}")
            continue
        r = np.array([[looks_of(np.array([x]), np.array([y]))[0][0] for y in (0.0, 30.0)] for x in looks])
        exact = ball_field(0.1, 1.5)
        for sign in (1, -1):
            turn = np.exp(sign * 2j * (2 * np.pi * 1.5e9 / 299792458.0) * (r @ np.array(shift, float)))[..., None]
            wrong = np.degrees(np.angle(found / (exact * turn)))
            if np.abs(wrong).max() < 90 or sign == -1:
                break
        print(f"ball at {shift} m: level within {np.abs(db(found) - db(exact * np.ones(2))).max():.3f} dB, phase within {np.abs(wrong).max():.2f} deg", flush=True)


if __name__ == "__main__":
    main()
