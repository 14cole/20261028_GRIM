"""signs.py CHECKOUT KIT rwg=FOLDER: complex signs of VV, HH and VH in "Full wave".

box: a flat box seen straight on from its six sides, also from straight above and below at three azimuths: field over
that of physical optics, which is right there. Results of the two are added up in Assembly and Plotting.
tetrahedron: an irregular one without any symmetry against the moment-method solver of the reviews (mom.py; its
compiled library lies in FOLDER), which only knows the return in the direction that is sent. With the direction halfway
between V and H its answer is (VV + HH)/2 + VH, and so VH comes out.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "../../checks/full_wave")]
from known import db, option, solved                    # reads the arguments, too


def cut(t, times):
    import numpy as np
    for _ in range(times):
        a, b, c = t[:, 0], t[:, 1], t[:, 2]
        d, e, f = (a + b) / 2, (b + c) / 2, (c + a) / 2
        t = np.concatenate([np.stack(q, 1) for q in ((a, d, f), (d, b, e), (f, e, c), (d, e, f))])
    return t


def main():
    import tempfile
    import numpy as np
    from bodies import box, looks_of, volume, write_stl
    sys.path.insert(0, option["rwg"])
    from mom import Mom
    folder = tempfile.mkdtemp()
    mesh = os.path.join(folder, "box.stl")
    write_stl(mesh, box((-0.25, -0.15, -0.025), (0.25, 0.15, 0.025)))
    az, el = [0.0, 30.0, 90.0, 180.0, 270.0], [-90.0, 0.0, 90.0]
    full, _record, _made = solved(mesh, [3.0], az, el)
    plain, _record, _made = solved(mesh, [3.0], az, el, full_wave=False)
    for a, e in ((0, 0), (90, 0), (180, 0), (270, 0), (0, 90), (30, 90), (90, 90), (0, -90), (30, -90), (90, -90)):
        one, two = full[az.index(a), el.index(e), 0], plain[az.index(a), el.index(e), 0]
        ratio = one[:2] / two[:2]
        print(f"box, azimuth {a:3d}, elevation {e:3d}: full wave over PO: VV {20 * np.log10(abs(ratio[0])):+.2f} dB {np.degrees(np.angle(ratio[0])):+.1f} deg, "
              f"HH {20 * np.log10(abs(ratio[1])):+.2f} dB {np.degrees(np.angle(ratio[1])):+.1f} deg; VH {db(one[2]):.0f} and {db(two[2]):.0f} dBsm at {db(one[0]):.1f} dBsm in VV")
    p = np.array([(0, 0, 0), (0.4, 0, 0), (0.1, 0.3, 0), (0.15, 0.1, 0.25)]) - [0.16, 0.1, 0.06]
    t = p[np.array([(0, 2, 1), (0, 1, 3), (1, 2, 3), (2, 0, 3)])]
    assert volume(t) > 0
    write_stl(mesh, t)
    az, el = np.arange(0.0, 360.0, 6.0), np.arange(-90.0, 91.0, 15.0)
    full, record, _made = solved(mesh, [1.0, 1.5], az, el)
    a, e = (each.ravel() for each in np.meshgrid(az, el, indexing="ij"))
    r, v, h = looks_of(a, e)
    for f, ghz in enumerate((1.0, 1.5)):
        body = Mom(cut(t, 5), ghz, threads=2)
        straight, slant = body.fields(r, v, h), body.fields(r, (v + h) / np.sqrt(2), (h - v) / np.sqrt(2))
        cross = slant[:, 0] - (straight[:, 0] + straight[:, 1]) / 2
        right = np.stack([straight[:, 0], straight[:, 1], cross], 1)
        mine = full[:, :, f].reshape(-1, 3)
        words = []
        for column, name in enumerate(("VV", "HH", "VH")):
            level = db(right[:, column])
            strong = level > db(right).max() - 30
            off = np.abs(db(mine[:, column]) - level)
            turn = np.degrees(np.angle(mine[:, column] / right[:, column]))
            words.append(f"{name} within 1 dB {100 * np.mean(off < 1):.1f}%, 3 dB {100 * np.mean(off < 3):.1f}%, most {off.max():.1f} dB ({level[off.argmax()] - db(right).max():.0f} dB from the peak), "
                         f"phase up to {np.abs(turn[strong]).max():.1f} deg, peak {level.max():.1f} dBsm")
        print(f"tetrahedron, {ghz:g} GHz, {len(a)} looks all around, {record['unknowns']:,} unknowns here at most, {body.N:,} in the reference:\n   " + "\n   ".join(words), flush=True)


if __name__ == "__main__":
    main()
