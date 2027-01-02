"""false_resonances.py CHECKOUT MESH.npy GHZ [nose=z|y] [shares=0;0.01;0.004;0.002] [most=2] [side=tab|0.22] [floor=-40] [threads=4]:
a trial, outside GRIM.

"Full Wave" on bare metal, right on the false resonances of the electric equation, with several shares of the magnetic one, and with
none, where the magnetic one tells only how much of the ringing currents there is (ringing.py). As
UPD-279/two_shares.py, but for a body with mirror planes, part by part: with two planes it takes a quarter of the memory and far
less time, so that 3 and 6 GHz can be checked, too.

Near a frequency f the eigenvalues w of Z^-1 dZ/df lie at 1/(f - f0), so f - 1/w are the zeros of the matrix Z of the electric
equation. Right on the MOST ones next to GHZ the body is solved with every share and compared with the mean of the electric
equation's results well beside them, 60 half widths up and down.
"""
import os
import sys
import threading
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
given = dict(each.partition("=")[::2] for each in sys.argv[4:])
kept, sys.argv = sys.argv, [sys.argv[0], sys.argv[1], "none"]
sys.path[:0] = [HERE, os.path.join(HERE, "..", "accuracy_goal")]
import mirrored as m  # noqa: E402
import ringing  # noqa: E402
sys.argv = kept
fw = m.fw


def db(field):
    return 20.0 * np.log10(np.maximum(np.abs(field), 1e-30)) + 10.0 * np.log10(4.0 * np.pi)


def main():
    from scipy.linalg.lapack import cgetrs
    from scipy.sparse.linalg import LinearOperator, eigs

    ghz, threads = float(sys.argv[3]), int(given.get("threads", 4))
    shares, floor = [float(x) for x in given.get("shares", "0;0.01;0.004;0.002").split(";")], float(given.get("floor", -40))
    mesh = np.load(sys.argv[2])
    if given.get("nose", "z") == "z":
        mesh = mesh @ np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]])
    begun = time.time()
    shape = m.MeshShape(mesh)
    skin = fw.skin_of(shape)
    side = fw.Size.of(shape).side(ghz) if given.get("side", "tab") == "tab" else float(given["side"]) * fw.C0 / (ghz * 1e9)
    frame, planes = m.planes_of(skin, 5e-4, 2)
    part, on = m.one_part(skin._replace(points=skin.points @ frame.T), side, planes)
    azimuth, elevation = (q.ravel() for q in np.meshgrid(np.arange(90.0, -91.0, -2.0), [0.0, 10.0, 20.0, 30.0]))
    looks = [each @ frame.T for each in m.looks_of(azimuth, elevation)]

    def system(at):
        return m.Mirrored(part, on, planes, at, threads, None)

    def matrices(at, share):
        fw._SHARE, body, lock = share, system(at), threading.Lock()
        n = body.each
        blocks = [np.zeros((n, n), np.complex64) for _ in body.images]

        def keep(rows, found):
            with lock:
                for g in body.images:
                    blocks[g][rows] += found[:, g * n:(g + 1) * n]

        body._add(keep)
        body._sums(blocks, slice(body.metal, None))
        for s, block in enumerate(blocks):
            none = body._forbidden(s)
            block[none], block[:, none] = 0.0, 0.0
            block[none, none] = 1.0
        return blocks

    def factors(body, block):
        body.matrix = block
        body.factor()
        return body.factors, body.order

    def fields(at, blocks, share):
        """(looks, [VV, HH]); the matrices are used up."""
        fw._SHARE, body = share, system(at)
        found = []
        for s in body.images:
            found.append((s, body._forbidden(s), *factors(body, blocks[s])))
            blocks[s] = None
        return body._far(found, *looks) * (-1j * body.k / (4.0 * np.pi * len(body.images)))

    def cleared(at, none, whole):
        """As ``fields`` without a share, and then the ringing currents by the magnetic equation."""
        import scipy.linalg.lapack as lapack
        fw._SHARE, body, images = 0.0, system(at), range(len(none))
        many = max(16, round(ringing.how_many(body.corners, body.k) / len(images)))
        numbers, parts = ringing.some_rows(body.electric[:body.own], None, ringing.ROWS * many, body.corners), []
        for s in images:
            lu, order = factors(body, none[s].copy())
            parts.append(ringing.Part(fw, m._odd, body, s, lambda b, lu=lu, order=order: cgetrs(lu, order, b, trans=1)[0], numbers, looks, many))
            parts[s].clear.add(whole[s][numbers] - none[s][numbers])
        lapack.cgetrs = lambda part, _order, b, **_more: (part.solve(b), 0)
        try:
            found = body._far([(s, body._forbidden(s), parts[s], None) for s in images], *looks)
        finally:
            lapack.cgetrs = cgetrs
        return (found - sum(np.concatenate(each.less) for each in parts)) * (-1j * body.k / (4.0 * np.pi * len(images)))

    def zeros(solution, slope, many):
        n = len(slope)
        return eigs(LinearOperator((n, n), lambda x: cgetrs(*solution, (slope @ x.astype(np.complex64))[:, None], trans=1)[0][:, 0].astype(complex), dtype=complex),
                    k=many, which="LM", tol=1e-5, return_eigenvectors=False)

    step = 1e-4 * ghz
    slopes = matrices(ghz + step, 0.0)
    for s, below in enumerate(matrices(ghz - step, 0.0)):
        slopes[s] -= below
        slopes[s] /= 2.0 * step
    below = None
    near, body = [], system(ghz)
    for s, block in enumerate(matrices(ghz, 0.0)):
        near += [(f.real, abs(f.imag), s) for f in ghz - 1.0 / zeros(factors(body, block), slopes[s], 8)]
    false = sorted((each for each in near if each[1] < 2e-5 * ghz and abs(each[0] - ghz) < 0.02 * ghz), key=lambda each: abs(each[0] - ghz))
    print(f"== {os.path.basename(sys.argv[2])}, {ghz:g} GHz, {body.size:,} unknowns in {len(body.images)} parts: {len(false)} false resonances nearby: "
          + ", ".join(f"{1e3 * f:.2f}" for f, _width, _s in sorted(false)) + f" MHz ({time.time() - begun:.0f} s)", flush=True)
    for at, _width, s in false[:int(given.get("most", 2))]:
        for _again in range(2):
            block = matrices(at, 0.0)[s]
            zero = at - 1.0 / zeros(factors(body, block), slopes[s], 1)[0]
            at = zero.real
        half = max(abs(zero.imag), 1e-7 * ghz)
        sides = [fields(at + sign * 60.0 * half, matrices(at + sign * 60.0 * half, 0.0), 0.0) for sign in (-1, 1)]
        right = sum(sides) / 2.0
        level = db(right)
        strong = level > floor
        print(f"   {1e3 * at:.4f} MHz (part {s}), half width {1e3 * half:.4f} MHz; the two sides differ by up to {db(sides[0] - sides[1]).max():.0f} dBsm, "
              f"the strongest look has {level.max():.0f} dBsm ({time.time() - begun:.0f} s)", flush=True)
        none, whole = matrices(at, 0.0), matrices(at, 1.0)      # the share comes in linearly
        for share in shares + ["ringing"]:
            if share == "ringing":
                field, name = cleared(at, none, whole), "none, ringing"
            else:
                field, name = fields(at, [a + np.float32(share) * (b - a) for a, b in zip(none, whole)], share), f"share {share:g}"
            wrong, off = db(field - right), np.abs(db(field) - level)[strong]
            print(f"      {name:<13}: wrong by {np.median(wrong):6.1f} dBsm in the middle, {wrong.max():6.1f} at most; of {strong.sum()} looks above {floor:g} dBsm "
                  f"within 3 dB {100 * (off < 3).mean():5.1f}%, within 1 dB {100 * (off < 1).mean():5.1f}%, most {off.max():5.1f} dB", flush=True)
    print(f"   ({time.time() - begun:.0f} s)")


if __name__ == "__main__":
    main()
