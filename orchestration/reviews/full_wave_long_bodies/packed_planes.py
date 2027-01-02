"""packed_planes.py CHECKOUT MESH.npy GHZ [what flat_triangles.py takes but for share=] [tol=3e-4] [leaf=1024] [half] [loss=0.3]:
a trial, outside GRIM.

As flat_triangles.py, a body with mirror planes solved in its parts, but with the packed matrix (packed_matrix.py). All the parts
come from the same rows, side by side, so the triangles meet only once. Two planes take a third of the memory that the whole body
takes, and a quarter of the time. Run it with OPENBLAS_NUM_THREADS=1: the parts go on at the same time. The electric equation has
no share of the magnetic one. On bare metal that one tells only how much of the ringing currents there is (ringing.py).
"""
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if any(each.startswith("share=") for each in sys.argv):
    sys.exit("The packed matrix has to be its own transpose, so there is no share.")
sys.argv.append("share=0")
import flat_triangles as f  # noqa: E402
import packed_matrix  # noqa: E402
import ringing  # noqa: E402

m, fw = f.m, f.fw
given = dict(each.partition("=")[::2] for each in sys.argv[4:])
TOLD = []


class Together:
    """The rows of a leaf for all the problems at once. Whichever asks first makes them for the others, too."""

    def __init__(self, make, many):
        self.make, self.many, self.kept, self.free = make, many, {}, threading.Condition()

    def rows(self, s, numbers, columns):
        key = int(numbers[0])
        with self.free:
            while key not in self.kept and len(self.kept) >= 2:     # nobody runs far ahead: each leaf takes memory
                self.free.wait()
            if key not in self.kept:
                self.kept[key] = self.make(numbers, columns), [self.many]
            found, left = self.kept[key]
            mine, found[s] = found[s], None
            left[0] -= 1
            if not left[0]:
                del self.kept[key]
                self.free.notify_all()
            return mine


class PackedPlanes(f.Moved):
    def rows_of(self, numbers, columns=None):
        """The rows of these unknowns in each problem, in the columns of those (among which they have to be themselves). The rows of
        magnetic currents with their signs turned, so that each matrix is its own transpose."""
        g_all, columns = self.images, np.arange(self.each) if columns is None else columns
        n, turned, here = len(columns), numbers >= self.metal, np.zeros(self.each + 1, np.int32)
        here[columns + 1] = 1 + np.arange(n)
        both = [each for each in (self.electric, self.magnetic) if each is not None]
        carry = np.flatnonzero(np.any([here[np.abs(each[:self.own])].any(1) for each in both], axis=0))
        some_of = np.concatenate([carry + g * self.own for g in g_all])        # those triangles and their images
        currents = []
        for each in both:
            one, image = each[some_of], np.repeat(g_all, len(carry))[:, None]
            new = here[np.where(one != 0, np.abs(one) - image * self.each, 0)]
            currents.append(np.ascontiguousarray(np.sign(one) * np.where(new > 0, new + image * n, 0), np.int32))
        corners, coat = np.ascontiguousarray(self.corners[some_of]), None if self.coat is None else np.ascontiguousarray(self.coat[some_of])
        electric, magnetic = currents if len(currents) > 1 else (currents[0], None)
        size, numbers = n * len(g_all), here[numbers + 1] - 1
        at = np.full(size + 1, -1, np.int32)
        at[numbers + 1] = np.arange(len(numbers))               # 0 is no current
        mine = [at[np.abs(each[:len(carry)])] for each in currents]
        wanted = np.flatnonzero(np.any([(each >= 0).any(1) for each in mine], axis=0))
        rows, lock = [np.zeros((len(numbers), n), np.complex64) for _ in g_all], threading.Lock()

        def add(first):
            some = wanted[first:first + 32]
            there, back = np.unique([each[some] for each in mine], return_inverse=True)
            back = back.reshape(len(mine), -1, 3).astype(np.int32) - int(there[0] < 0)
            there = there[there >= 0]
            found = np.zeros((len(there), size), np.complex64)
            back = [np.ascontiguousarray(each) for each in back]
            if fw._library().fw_rows(
                    fw._at(corners), fw.ctypes.c_int64(len(corners)), fw._at(electric), fw._at(magnetic),
                    fw._at(coat), fw._at(some.astype(np.int64)), fw.ctypes.c_int64(len(some)), fw._at(back[0]),
                    None if magnetic is None else fw._at(back[1]), fw.ctypes.c_int64(size), fw.ctypes.c_double(self.k),
                    fw.ctypes.c_double(fw._SHARE), fw._at(found)):
                raise MemoryError
            with lock:
                for g in g_all:                                 # what the triangles of image g do to the part
                    rows[g][there] += found[:, g * n:(g + 1) * n]

        with ThreadPoolExecutor(self.threads) as pool:
            list(pool.map(add, range(0, len(wanted), 32)))
        self._sums(rows, slice(0, 0))
        other = np.flatnonzero(columns >= self.metal)
        for s in g_all if len(other) else ():                   # the magnetic ones belong to the opposite signs
            if s < len(g_all) - 1 - s:
                last = len(g_all) - 1 - s
                rows[s][:, other], rows[last][:, other] = rows[last][:, other], rows[s][:, other]
        for s in g_all:
            none = here[self._forbidden(s) + 1]
            none = none[none > 0] - 1
            rows[s][:, none] = 0.0
            own = at[none + 1]
            rows[s][own[own >= 0]] = 0.0
            rows[s][own[own >= 0], none[own >= 0]] = 1.0
            rows[s][turned] *= -1.0
        return rows

    def solve(self, *looks, single=False, told=lambda *_: None):
        from whole_body import places
        import scipy.linalg.lapack as lapack

        begun = time.time()
        place, side = places(self.corners[:self.own], *(None if each is None else each[:self.own] for each in (self.electric, self.magnetic)),
                             count=self.each)
        together = Together(self.rows_of, len(self.images))
        order = packed_matrix.Packed(place, None, side, tol=float(given.get("tol", 3e-4)), leaf=int(given.get("leaf", 1024)),
                                     half="half" in given, solve_now=False)
        problems = [order.like(lambda numbers, columns, s=s: together.rows(s, numbers, columns)) for s in self.images]
        for each in problems:                                   # with the signs of the magnetic rows
            each.solve = lambda b, plain=each.solve: plain(np.where((np.arange(len(b)) < self.metal)[:, None], b, -b))
        with ThreadPoolExecutor(len(problems)) as pool:
            list(pool.map(lambda each: each.factor(), problems))
        bare = self.coat is None or not self.coat[:, 2:4].any(1).all()
        asked = self.cleared(problems, looks) if bare else problems
        middle = time.time()
        old = lapack.cgetrs
        lapack.cgetrs = lambda solver, _order, b, **_more: (solver.solve(b), 0)
        try:
            result = self._far([(s, self._forbidden(s), asked[s], None) for s in self.images], *looks)
        finally:
            lapack.cgetrs = old
        if bare:
            result = result - sum(np.concatenate(each.less) for each in asked)
            TOLD.append(f"{len(asked[0].clear.sizes)} ringing currents by {len(asked[0].numbers)} rows of the magnetic equation in each part, sizes of Z V "
                        + ", ".join("%.1e to %.1e" % (each.clear.sizes[0], each.clear.sizes[-1]) for each in asked) + "; ")
        spent = np.array([0.0, middle - begun, time.time() - middle])
        told(spent)
        TOLD.append(f"all parts together {sum(each.bytes() for each in problems) / 1e9:.2f} GB; the first, {problems[0].told()}")
        return result * (-1j * self.k / (4.0 * np.pi * len(self.images))), spent

    def cleared(self, problems, looks):
        many = max(16, round(ringing.how_many(self.corners, self.k) / len(self.images)))
        numbers = ringing.some_rows(self.electric[:self.own], None if self.coat is None else self.coat[:self.own], ringing.ROWS * many, self.corners)
        with ThreadPoolExecutor(len(problems)) as pool:
            parts = list(pool.map(lambda s: ringing.Part(fw, m._odd, self, s, problems[s].solve, numbers, looks, many), self.images))
            fw._SHARE = ringing.ALONE
            for first in range(0, len(numbers), 512):
                rows = self.rows_of(numbers[first:first + 512])
                list(pool.map(lambda part, some: part.clear.add(some / np.float32(ringing.ALONE)), parts, rows))
            fw._SHARE = 0.0
        return parts


if __name__ == "__main__":
    fw._LOSS = float(given.get("loss", fw._LOSS))
    m.one_part, m.Mirrored = f.one_part, PackedPlanes
    m.main()
    print("  ", *TOLD)
    try:
        import resource
        print(f"   at most {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.2f} GB in use")
    except ImportError:                                         # Windows
        pass
    out = next((each[4:] for each in sys.argv[4:] if each.startswith("out=")), None)
    if out:
        kept = np.load(out)
        np.savez(out.replace(".npz", "_fixed.npz"), F=kept["F"] + f.DRAWN["system"].change, N=kept["N"], triangles=kept["triangles"])
