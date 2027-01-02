"""A round body as long as the vehicles (84 in), with an exact answer.

round_body.py make MESH.npy                           closed triangles in meters, nose at +y as in the tab, 120 even sides
round_body.py exact CHECKOUT GHZ OUT.npz [coat=OHM] [per=12]   GHOST's solution of the outline, ``per`` elements per wavelength
round_body.py score EXACT.npz FILE.npz …              the looks of each file against it

The body has an ogive nose, cut flat at 4 mm radius, a tube of 6 in, a boat tail and a flat base. The fields are F (look,
VV HH) in meters, elevations 0, 10, 20 and 30, each with 181 azimuths from the nose to the tail, as in
../accuracy_goal/mirrored.py. A look is missed if it is more than 3 dB off where the right level is -40 dBsm or more, or if
it reaches -40 dBsm where the right level lies below. "Wrong part" is the mean power of the difference between the two fields,
in steps of 30 degrees from the nose.
"""
import os
import sys
import time

import numpy as np

R, L, NOSE = 0.0762, 2.1336, 0.46
SIDES, ETA = 120, 376.730313668


def outline():
    """(radius, y) from the nose to the base."""
    s = np.linspace(0.0, 1.0, 17)[1:]
    rho = (R * R + NOSE * NOSE) / (2.0 * R)                 # a tangent ogive
    ogive = zip(np.sqrt(rho ** 2 - (NOSE * (1.0 - s)) ** 2) + R - rho, L / 2 - NOSE * s)
    return [(0.0, 1.0548), (0.004, 1.0548)] + [p for p in ogive if p[0] > 0.004] + [(R, -0.95), (0.06, -L / 2), (0.0, -L / 2)]


def triangles():
    turn = np.arange(SIDES) * 2.0 * np.pi / SIDES
    made, line = [], outline()
    for (r0, y0), (r1, y1) in zip(line, line[1:]):
        a, b = (np.stack([r * np.sin(turn), 0.0 * turn + y, r * np.cos(turn)], 1) for r, y in ((r0, y0), (r1, y1)))
        a1, b1 = np.roll(a, -1, 0), np.roll(b, -1, 0)
        if r1 > 0.0:
            made.append(np.stack([a, b, b1], 1))
        if r0 > 0.0:
            made.append(np.stack([a, b1, a1], 1))
    return np.concatenate(made)


def exact(checkout, ghz, out, given):
    sys.path[:0] = [checkout, os.path.join(checkout, "tools", "GHOST")]
    from GRIM_Backend.po.calculation import mesh_estimate, round_body
    from ghost_backend.assembly.line_expansion import _pol_unit_vectors

    round_body._PER_WAVELENGTH = int(given.get("per", 12))
    coat = complex(given["coat"]) / ETA if "coat" in given else None
    az, el = (np.radians(q.ravel()) for q in np.meshgrid(np.arange(90.0, -91.0, -1.0), [0.0, 10.0, 20.0, 30.0]))
    radar = np.stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)], 1)
    h = np.stack([-np.sin(az), np.cos(az), 0.0 * az], 1)
    v = np.cross(h, radar)
    frame = mesh_estimate.to_axis_frame(np.eye(3))
    own = np.stack([np.asarray(p) @ frame.T for p in _pol_unit_vectors(radar @ frame)])
    line = np.array(outline())
    body = round_body.RoundBody(np.array([0.0, 0.0, 1.0]), np.zeros(3), line, np.full(len(line) - 1, int(coat is not None)), 1.0, 0.0, 72)
    begun = time.time()
    found = round_body.solved_fields(body, radar @ frame, [ghz], impedance=None if coat is None else np.array([[0j], [coat]]))[:, 0]
    turn = np.einsum("aix,bix->iab", own, np.stack([v, h]))
    full = np.einsum("iac,icd,ibd->iab", turn, found[:, [0, 2, 2, 1]].reshape(-1, 2, 2), turn)
    np.savez(out, F=full[:, [0, 1], [0, 1]])
    print(f"{out}: {time.time() - begun:.0f} s")


def level(field):
    return 20.0 * np.log10(np.maximum(np.abs(field), 1e-30)) + 10.0 * np.log10(4.0 * np.pi)


def score(right, files):
    right = np.load(right)["F"][:, :2].reshape(4, 181, 2)
    for name in files:
        field = np.load(name)["F"][:, :2].reshape(4, 181, 2)
        up, off = level(right) >= -40.0, np.abs(level(field) - level(right))
        missed = np.where(up, off > 3.0, level(field) >= -40.0)
        wrong = [10.0 * np.log10(4.0 * np.pi * (np.abs(field - right)[:, a:a + 30] ** 2).mean()) for a in range(0, 180, 30)]
        print(f"{os.path.basename(name):40} {missed.sum():3} of {up.size} missed, {missed[:, :31].sum()} of them within 30 degrees of the nose, "
              f"{(up & (off > 3.0)).sum()} by more than 3 dB; within 3 dB {100.0 * (off[up] <= 3.0).mean():.1f}%, within 1 dB "
              f"{100.0 * (off[up] <= 1.0).mean():.1f}%, most {off[up].max():.2f} dB; wrong part " + " ".join(f"{w:.1f}" for w in wrong) + " dBsm")


if __name__ == "__main__":
    what, *rest = sys.argv[1:]
    given = dict(each.partition("=")[::2] for each in rest if "=" in each)
    if what == "make":
        np.save(rest[0], triangles())
    elif what == "exact":
        exact(os.path.abspath(rest[0]), float(rest[1]), rest[2], given)
    else:
        score(rest[0], rest[1:])
