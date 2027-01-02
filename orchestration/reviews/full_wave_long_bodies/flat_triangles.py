"""flat_triangles.py CHECKOUT MESH.npy GHZ [what ../accuracy_goal/mirrored.py takes] [coated=no]: a trial, outside GRIM.

Full wave makes even triangles of its own. They are flat, so on a round skin they lie a little beside the drawn one. To first
order the field of a look changes by

    dF = k^2/(4 pi) * integral of d {J.J - (div J)^2/k^2 - M.M + (div M)^2/k^2} dS

when the skin moves outward by d. J and M are the electric and the magnetic current of the same look, in one unit: J times the
impedance of free space. On bare metal M is zero. This follows from the reciprocity of the field of the skin that is moved with
that of the skin before. The currents are there after the solution, so it costs next to nothing. d is measured at seven points
of every triangle, along its normal, to the drawn skin. moved_ball.py holds the formula against exact series. A coated skin has
one more term, z/(jk) [(trace K) J.J - 2 J.K J] with the bending K of the skin, 1/R around a tube (moved_tube.py). It is left
out here, because it changes nothing: with it 26 instead of 25 looks are missed on the long body with the coating at 5 GHz.

out=FILE.npz gets the fields as mirrored.py gives them, and FILE_fixed.npz the corrected ones. coated=no leaves the triangles
of a coated skin as they are.
"""
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "accuracy_goal"))
import mirrored as m  # noqa: E402

fw = m.fw
_A, _B = (0.059715871789770, 0.470142064105115, 0.132394152788506), (0.797426985353087, 0.101286507323456, 0.125939180544827)
SEVEN = np.array([[1 / 3, 1 / 3, 1 / 3, 0.225]] + [[*np.roll([a, b, b], turn), w] for a, b, w in (_A, _B) for turn in range(3)])
DRAWN = {}                                  # the drawn skin, the side of the triangles, and the system when it is there


def _unit(n):
    return n / np.linalg.norm(n, axis=-1)[..., None]


def depth(corners, drawn, side):
    """How far outside the seven points of each triangle the drawn skin lies, along the normal of the triangle: (triangles, 7),
    and the share of the points for which there is none."""
    from scipy.spatial import cKDTree

    while (long := np.linalg.norm(drawn - np.roll(drawn, 1, axis=1), axis=2)).max() > 0.8 * side:
        split = long.max(axis=1) > 0.8 * side
        some, at = drawn[split], long[split].argmax(axis=1)
        a, b, c = (some[np.arange(len(some)), (at + k) % 3] for k in range(3))
        middle = 0.5 * (a + c)
        drawn = np.concatenate([drawn[~split], np.stack([a, b, middle], 1), np.stack([middle, b, c], 1)])
    tree, facing = cKDTree(drawn.mean(1)), _unit(np.cross(drawn[:, 1] - drawn[:, 0], drawn[:, 2] - drawn[:, 0]))
    points = np.einsum("qi,tij->tqj", SEVEN[:, :3], corners).reshape(-1, 3)
    way = np.repeat(_unit(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])), 7, axis=0)
    found = np.full(len(points), np.nan)
    for many in (40, 1000):                                 # many narrow ones stand around a tip
        left = np.flatnonzero(np.isnan(found))
        for first in range(0, len(left), 400_000 // many):
            some = left[first:first + 400_000 // many]
            p, n = points[some], way[some]
            near = tree.query(p, k=min(many, len(drawn)))[1]
            corner, f = drawn[near], facing[near]
            along = (f * n[:, None]).sum(-1)
            far = ((corner[:, :, 0] - p[:, None]) * f).sum(-1) / np.where(np.abs(along) < 0.3, np.nan, along)
            x = p[:, None] + far[..., None] * n[:, None]
            inside = np.ones(far.shape, bool)
            for k in range(3):
                edge = corner[:, :, (k + 1) % 3] - corner[:, :, k]
                inside &= (np.cross(edge, x - corner[:, :, k]) * f).sum(-1) >= -1e-6 * (edge ** 2).sum(-1)
            far = np.where(inside & (along > 0.3) & (np.abs(far) < 0.5 * side), far, np.nan)
            found[some] = far[np.arange(len(p)), np.nanargmin(np.where(np.isnan(far), np.inf, np.abs(far)), axis=1)]
    found = found.reshape(-1, 7)
    return np.where(np.isnan(found), 0.0, found), np.isnan(found).mean()


_one_part = m.one_part


def one_part(skin, side, planes):
    """As in mirrored.py, and it keeps the drawn skin."""
    DRAWN.update(skin=skin.triangles, side=side)
    return _one_part(skin, side, planes)


class Moved(m.Mirrored):
    """``change`` is what has to be added to the fields."""

    def __init__(self, part, on, planes, frequency_ghz, threads=1, impedance=None):
        super().__init__(part, on, planes, frequency_ghz, threads, impedance)
        begun, corners = time.time(), part.triangles
        d, none = depth(corners, DRAWN["skin"], DRAWN["side"])
        if "coated=no" in sys.argv and impedance is not None:
            d[np.asarray(impedance, complex)[part.coat] != 0.0] = 0.0
        area = 0.5 * np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1)
        off = np.einsum("qi,tij->tqj", SEVEN[:, :3], corners)[:, :, None] - corners[:, None]
        weight = SEVEN[:, 3] * d * area[:, None]
        # For the currents i and j of a triangle: d times their product, and times that of their divergences.
        pair = np.einsum("tq,tqic,tqjc->tij", weight, off, off, optimize=True) / (4.0 * area ** 2)[:, None, None]
        other = pair[:, [0, 2, 1]][:, :, [0, 2, 1]]         # a mirror turns the order of the corners
        self.pair = np.concatenate([other if m._odd(g) else pair for g in self.images])
        self.apart = np.tile(weight.sum(1) / area ** 2, len(self.images))
        self.change = 0.0
        DRAWN["system"] = self
        print(f"\n   the drawn skin lies {1e3 * weight.sum() / area.sum():.4f} mm outside the triangles in the mean, "
              f"{1e3 * np.sqrt((SEVEN[:, 3] * d ** 2 * area[:, None]).sum() / area.sum()):.3f} mm rms, at most {1e3 * d.max():.2f} mm outside and "
              f"{-1e3 * d.min():.2f} mm inside; nothing found for {100.0 * none:.2f}% of the points; {time.time() - begun:.1f} s\n   ", end="", flush=True)

    def _far(self, factors, directions, vertical, horizontal):
        """As in mirrored.py, and it adds up the change from the currents."""
        from scipy.linalg.lapack import cgetrs

        n, many, library = self.each, len(self.images), fw._library()
        looks = [np.ascontiguousarray(each, dtype=float) for each in (directions, vertical, horizontal)]
        result, change = np.zeros((len(directions), 2), complex), np.zeros((len(directions), 2), complex)
        currents = [(np.maximum(np.abs(each) - 1, 0), np.sign(each).astype(np.float32), sign)
                    for each, sign in ((self.electric, 1.0), (self.magnetic, -1.0)) if each is not None]
        with ThreadPoolExecutor(self.threads) as pool:
            for first in range(0, len(directions), m.LOOKS):
                count = min(m.LOOKS, len(directions) - first)
                wave, sides = (np.zeros((2, count, self.size), kind) for kind in (complex, np.complex64))
                steps = np.linspace(0, count, min(self.threads, count) + 1).astype(int)

                def some(at):
                    begin, end = steps[at], steps[at + 1]
                    out, right = (np.zeros((2, end - begin, self.size), kind) for kind in (complex, np.complex64))
                    library.fw_waves(
                        fw._at(self.corners), fw.ctypes.c_int64(len(self.corners)), fw._at(self.electric), fw._at(self.magnetic),
                        fw._at(self.coat), *(fw._at(each[first + begin:first + end]) for each in looks),
                        fw.ctypes.c_int64(end - begin), fw.ctypes.c_int64(self.size), fw.ctypes.c_double(self.k),
                        fw.ctypes.c_double(fw._SHARE), fw._at(out), fw._at(right))
                    wave[:, begin:end], sides[:, begin:end] = out, right

                list(pool.map(some, range(len(steps) - 1)))
                parts = [each.reshape(2 * count, many, n).transpose(1, 0, 2) for each in (wave, sides)]
                for each in parts:
                    self._sums(each, slice(self.metal, None))
                whole = np.zeros((many, 2 * count, n), np.complex64)        # the currents on every image
                for s, none, factor, order in factors:
                    out, right = parts[0][s].copy(), parts[1][s].copy()
                    out[:, self.metal:] *= -1.0
                    right[:, none] = 0.0
                    current, _problem = cgetrs(factor, order, right.T, trans=1, overwrite_b=True)
                    result[first:first + count] += np.einsum("ln,nl->l", out, current).reshape(2, count).T
                    for g in self.images:
                        whole[g][:, :self.metal] += (-1.0 if m._odd(s & g) else 1.0) / many * current.T[:, :self.metal]
                        whole[g][:, self.metal:] += (-1.0 if m._odd(~s & g) else 1.0) / many * current.T[:, self.metal:]
                whole = whole.transpose(1, 0, 2).reshape(2 * count, -1)

                def moved(at):
                    value = 0.0
                    for number, way, sign in currents:
                        c = whole[at:at + 8][:, number] * way
                        value = value + sign * (np.einsum("lti,tij,ltj->l", c, self.pair, c, optimize=True)
                                                - np.einsum("lt,t->l", c.sum(-1) ** 2, self.apart) / self.k ** 2)
                    return value

                found = np.concatenate(list(pool.map(moved, range(0, 2 * count, 8)))) * self.k ** 2 / (4.0 * np.pi)
                change[first:first + count] += found.reshape(2, count).T
        self.change = self.change + change
        return result


if __name__ == "__main__":
    m.one_part, m.Mirrored = one_part, Moved
    m.main()
    out = next((each[4:] for each in sys.argv[4:] if each.startswith("out=")), None)
    if out:
        kept = np.load(out)
        np.savez(out.replace(".npz", "_fixed.npz"), F=kept["F"] + DRAWN["system"].change, N=kept["N"], triangles=kept["triangles"])
