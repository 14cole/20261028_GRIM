"""packed_planes.py CHECKOUT MESH.npy GHZ [what flat_triangles.py takes] [tol=3e-4] [leaf=1024] [loss=0.3]: a trial, outside GRIM.

As flat_triangles.py, a body with mirror planes solved in its parts, but with the packed matrix (packed_matrix.py). All the parts
come from the same rows, side by side, so the triangles meet only once. Two planes take a third of the memory that the whole body
takes, and a quarter of the time. Run it with OPENBLAS_NUM_THREADS=1: the parts go on at the same time.
"""
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flat_triangles as f  # noqa: E402
import packed_matrix  # noqa: E402

m, fw = f.m, f.fw
given = dict(each.partition("=")[::2] for each in sys.argv[4:])
TOLD = []


class Together:
    """The rows of a leaf for all the problems at once. Whichever asks first makes them for the others, too."""

    def __init__(self, make, many):
        self.make, self.many, self.kept, self.free = make, many, {}, threading.Condition()

    def rows(self, s, numbers):
        key = int(numbers[0])
        with self.free:
            while key not in self.kept and len(self.kept) >= 2:     # nobody runs far ahead: each leaf takes memory
                self.free.wait()
            if key not in self.kept:
                self.kept[key] = self.make(numbers), [self.many]
            found, left = self.kept[key]
            mine, found[s] = found[s], None
            left[0] -= 1
            if not left[0]:
                del self.kept[key]
                self.free.notify_all()
            return mine


class PackedPlanes(f.Moved):
    def rows_of(self, numbers):
        """The rows of these unknowns in each problem."""
        n, g_all = self.each, self.images
        currents = [each[:self.own] for each in (self.electric, self.magnetic) if each is not None]
        at = np.full(n + 1, -1, np.int32)
        at[numbers + 1] = np.arange(len(numbers))               # 0 is no current
        mine = [at[np.abs(each)] for each in currents]
        wanted = np.flatnonzero(np.any([(each >= 0).any(1) for each in mine], axis=0))
        rows, lock = [np.zeros((len(numbers), n), np.complex64) for _ in g_all], threading.Lock()

        def add(first):
            some = wanted[first:first + 32]
            there, back = np.unique([each[some] for each in mine], return_inverse=True)
            back = back.reshape(len(mine), -1, 3).astype(np.int32) - int(there[0] < 0)
            there = there[there >= 0]
            found = np.zeros((len(there), self.size), np.complex64)
            back = [np.ascontiguousarray(each) for each in back]
            if fw._library().fw_rows(
                    fw._at(self.corners), fw.ctypes.c_int64(len(self.corners)), fw._at(self.electric), fw._at(self.magnetic),
                    fw._at(self.coat), fw._at(some.astype(np.int64)), fw.ctypes.c_int64(len(some)), fw._at(back[0]),
                    None if self.magnetic is None else fw._at(back[1]), fw.ctypes.c_int64(self.size), fw.ctypes.c_double(self.k),
                    fw.ctypes.c_double(fw._SHARE), fw._at(found)):
                raise MemoryError
            with lock:
                for g in g_all:                                 # what the triangles of image g do to the part
                    rows[g][there] += found[:, g * n:(g + 1) * n]

        with ThreadPoolExecutor(self.threads) as pool:
            list(pool.map(add, range(0, len(wanted), 32)))
        self._sums(rows, slice(self.metal, None))
        for s in g_all:
            none = self._forbidden(s)
            rows[s][:, none] = 0.0
            here = at[none + 1]
            rows[s][here[here >= 0]] = 0.0
            rows[s][here[here >= 0], none[here >= 0]] = 1.0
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
        problems = [order.like(lambda numbers, s=s: together.rows(s, numbers)) for s in self.images]
        with ThreadPoolExecutor(len(problems)) as pool:
            list(pool.map(lambda each: each.factor(), problems))
        middle = time.time()
        old = lapack.cgetrs
        lapack.cgetrs = lambda solver, _order, b, **_more: (solver.solve(b), 0)
        try:
            result = self._far([(s, self._forbidden(s), problems[s], None) for s in self.images], *looks)
        finally:
            lapack.cgetrs = old
        spent = np.array([0.0, middle - begun, time.time() - middle])
        told(spent)
        TOLD.append(f"all parts together {sum(each.bytes() for each in problems) / 1e9:.2f} GB; the first, {problems[0].told()}")
        return result * (-1j * self.k / (4.0 * np.pi * len(self.images))), spent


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
