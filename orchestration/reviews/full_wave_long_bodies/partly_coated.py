"""partly_coated.py CHECKOUT [ghz=2] [length=0.35] [coat=27+117j] [where=nose|ring|all|none] [disk=RADIUS,THICKNESS] [most=2] [loss=0.3] [threads=4]:
a trial, outside GRIM.

Small round bodies right on the false resonances of their equations: a tube 152 mm across with a round nose and a flat base, of which the
nose, a ring 100 mm long in the middle, all or nothing is coated, or a flat disk. Solved as a whole with GRIM's own class System: with
no share of the magnetic equation, with shares, and with none where that equation tells only how much of the ringing currents there is
(ringing.py). Held against GHOST's exact answer. A disk rings with the field across it, however thin it is: disk=0.15,0.006 ghz=2.0306
is a quick and sharp test. Needs ../UPD-275 and ../../checks/full_wave.
"""
import importlib.util
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
given = dict(each.partition("=")[::2] for each in sys.argv[2:])
kept, sys.argv = sys.argv, [sys.argv[0], sys.argv[1], "none"]
sys.path[:0] = [HERE, os.path.join(HERE, "..", "accuracy_goal"), os.path.join(HERE, "..", "..", "checks", "full_wave")]
import mirrored as m  # noqa: E402
import ringing  # noqa: E402
spec = importlib.util.spec_from_file_location("coated_round", os.path.join(HERE, "..", "UPD-275", "coated_round.py"))
coated_round = importlib.util.module_from_spec(spec)
spec.loader.exec_module(coated_round)
sys.argv, fw = kept, m.fw


def db(field):
    return 20.0 * np.log10(np.maximum(np.abs(field), 1e-30)) + 10.0 * np.log10(4.0 * np.pi)


def outline():
    """(radius, height) from the nose to the base, and which pieces are coated."""
    where = given.get("where", "none")
    if "disk" in given:
        r, t = (float(x) for x in given["disk"].split(","))
        return [(0.0, t / 2), (r, t / 2), (r, -t / 2), (0.0, -t / 2)], [int(where in ("nose", "all")), int(where == "all"), int(where == "all")]
    r, long = 0.0762, float(given.get("length", 0.35))
    nose = [(float(r * np.sin(t)), float(long / 2 - r + r * np.cos(t))) for t in np.linspace(0.0, np.pi / 2, 13)]
    nose[0] = (0.0, long / 2)
    return (nose + [(r, 0.05), (r, -0.05), (r, -long / 2), (0.0, -long / 2)],
            [int(where in ("nose", "all"))] * 12 + [int(where == "all"), int(where in ("ring", "all"))] + [int(where == "all")] * 2)


def cleared(body, directions):
    """(looks, [VV, HH, VH]): as System.fields, and then the ringing currents by the magnetic equation."""
    import scipy.linalg.lapack as lapack
    cgetrs, many = lapack.cgetrs, max(16, round(ringing.how_many(body.corners, body.k)))
    numbers = ringing.some_rows(body.electric, body.coat, ringing.ROWS * many, body.corners)
    place, rows = np.full(body.size + 1, -1), np.zeros((len(numbers), body.size), np.complex64)
    place[numbers + 1] = np.arange(len(numbers))
    wanted = np.flatnonzero((place[np.abs(body.electric)] >= 0).any(1))
    fw._SHARE = ringing.ALONE
    for first in range(0, len(wanted), 48):
        there, found = body.rows(wanted[first:first + 48])
        mine = place[there + 1] >= 0
        rows[place[there[mine] + 1]] += found[mine] / np.float32(ringing.ALONE)
    fw._SHARE = 0.0
    clear = ringing.Cleared(lambda b: cgetrs(body.factors, body.order, b, trans=1)[0], body.size, many, metal=body.metal)
    clear.add(rows)
    looks, at, less = [np.ascontiguousarray(each, dtype=float) for each in (directions, *fw._pol_unit_vectors(directions))], [0], []

    def solve(factors, order, sides, **more):
        b, count = np.array(sides), sides.shape[1] // 2
        x, mine = cgetrs(factors, order, sides, **more)[0], [each[at[0]:at[0] + count] for each in looks]
        at[0] += count
        c, v, h = clear.amounts(x, b, ringing.waves(fw, body, numbers, *mine)), slice(0, count), slice(count, None)
        less.append(np.stack([clear.less(x, c, got, by) for got, by in ((v, v), (h, h), (h, v))], 1))
        return x + clear.v @ c, 0

    lapack.cgetrs = solve
    try:
        found = body.fields(directions)
    finally:
        lapack.cgetrs = cgetrs
    return found - np.concatenate(less) * (-1j * body.k / (4.0 * np.pi))


def main():
    from scipy.linalg.lapack import cgetrs
    from scipy.sparse.linalg import LinearOperator, eigs

    ghz, threads, z = float(given.get("ghz", 2)), int(given.get("threads", 4)), complex(given.get("coat", "27+117j")) / 376.730313668
    fw._LOSS, begun = float(given.get("loss", 0.3)), time.time()
    line, skins = outline()
    triangles, number = coated_round.turned_in_parts(line, skins, 72)
    shape = m.MeshShape(triangles, skin=number)
    side = fw.Size.of(shape, float(np.mean(number))).side(ghz)
    even, impedance = fw.even(fw.skin_of(shape), side), np.array([0.0, z])
    azimuth, elevation = (q.ravel() for q in np.meshgrid(np.arange(90.0, -91.0, -3.0), [0.0, 20.0]))
    d = m.looks_of(azimuth, elevation)[0]

    def system(at, share):
        fw._SHARE, body = share, fw.System(even, at, threads, impedance)
        body.fill()
        return body

    def solved(at, share):
        body = system(at, share)
        body.factor()
        return body

    slope = system(ghz * 1.0001, 0.0).matrix
    slope -= system(ghz * 0.9999, 0.0).matrix
    slope /= 2e-4 * ghz

    def zeros(at, many):
        """Near a frequency f the eigenvalues w of Z^-1 dZ/df lie at 1/(f - f0)."""
        body = solved(at, 0.0)
        n = body.size
        turn = LinearOperator((n, n), dtype=complex, matvec=lambda x: cgetrs(
            body.factors, body.order, (slope @ x.astype(np.complex64))[:, None], trans=1)[0][:, 0].astype(complex))
        return at - 1.0 / eigs(turn, k=many, which="LM", tol=1e-5, return_eigenvectors=False)

    near, body = zeros(ghz, 8), system(ghz, 0.0)
    near = near[np.argsort(np.abs(near.imag))]
    print(f"== {' '.join(sys.argv[2:])}: sides of {side * ghz * 1e9 / fw.C0:.3f} wavelengths, {body.metal:,} + {body.size - body.metal:,} currents; the matrix is zero at "
          + ", ".join(f"{1e3 * f.real:.2f} (half width {1e3 * abs(f.imag):.4f})" for f in near[:4]) + f" MHz ({time.time() - begun:.0f} s)", flush=True)
    for f0 in near[:int(given.get("most", 2))]:
        for _again in range(2):
            some = zeros(f0.real, 3)
            f0 = some[np.argmin(np.abs(some - f0))]
        at, half = f0.real, max(abs(f0.imag), 1e-7 * ghz)
        exact = coated_round.ghost(line, skins, [at], azimuth, elevation, np.array([[0.0], [z]]))[:, 0]
        level = db(exact)
        print(f"   {1e3 * at:.4f} MHz, half width {1e3 * half:.4f} MHz; the strongest look has {level.max():.0f} dBsm ({time.time() - begun:.0f} s)", flush=True)
        found = {f"share {share:g}": solved(at, share).fields(d) for share in (0.0, 0.01, 0.004)}
        found["none, ringing"] = cleared(solved(at, 0.0), d)
        for name, field in found.items():
            wrong, off = db(field[:, :2] - exact), np.abs(db(field[:, :2]) - level)[level > -40]
            print(f"      {name:<13}: the wrong part {np.median(wrong):6.1f} dBsm in the middle, {wrong.max():6.1f} at most; "
                  f"looks above -40 dBsm within 1 dB {100 * (off < 1).mean():5.1f}%, most {off.max():5.2f} dB", flush=True)


if __name__ == "__main__":
    main()
