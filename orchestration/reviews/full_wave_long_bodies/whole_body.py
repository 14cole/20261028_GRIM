"""whole_body.py CHECKOUT MESH.npy GHZ [nose=z|y] [side=tab|0.22] [share=0.004] [loss=0.3] [coat=OHM] [tol=3e-4] [leaf=1024]
[half] [at_once=1] [threads=4] [out=FILE.npz]: a trial, outside GRIM.

GRIM's own class System on a whole body, as the tab solves it, with what the trials add to it. Every other script here solves
quarters of a body to save memory; this one shows how the corrections would stand in GRIM.

- ``Corrected`` corrects the field for the flat triangles after the solution (flat_triangles.py says how). It needs one sum per
  triangle when the mesh is made, and the currents, which ``fields`` has at hand.
- ``Compressed`` solves the same equations without the whole matrix (packed_matrix.py). It is taken where ``tol`` is given; the
  word half keeps its factors in half the memory, and at_once=4 solves four parts of the body at the same time (1, 2, 4, 8, …;
  each takes the memory for the rows of 1,024 unknowns). Take one thread for the BLAS library then (OPENBLAS_NUM_THREADS=1).

MESH.npy holds triangles in meters. 724 looks: elevations 0, 10, 20 and 30, azimuth from the nose to the tail. out=FILE.npz gets F
of VV, HH and VH as solved, FILE_fixed.npz with the correction for the flat triangles.
"""
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
given = dict(each.partition("=")[::2] for each in sys.argv[4:])
kept, sys.argv = sys.argv, [sys.argv[0], sys.argv[1], "none"]
import flat_triangles as f  # noqa: E402
sys.argv = kept
import packed_matrix  # noqa: E402

m, fw = f.m, f.fw


class Corrected(fw.System):
    def __init__(self, skin, drawn, side, frequency_ghz, threads=1, impedance=None):
        super().__init__(skin, frequency_ghz, threads, impedance)
        begun, c = time.time(), self.corners
        d, _none = f.depth(c, drawn, side)
        area = 0.5 * np.linalg.norm(np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]), axis=1)
        off = np.einsum("qi,tij->tqj", f.SEVEN[:, :3], c)[:, :, None] - c[:, None]
        weight = f.SEVEN[:, 3] * d * area[:, None]
        # of the currents i and j of a triangle: d times their product, and d times that of their divergences
        self.pair = np.einsum("tq,tqic,tqjc->tij", weight, off, off, optimize=True) / (4.0 * area ** 2)[:, None, None]
        self.apart = weight.sum(1) / area ** 2
        self.spent, self.change = time.time() - begun, None

    def moved(self, current):
        """(2, looks, unknowns) -> (looks, [VV, HH, VH]): what the skin that lies further out adds to F."""
        found = 0.0
        for numbers, sign in ((self.electric, 1.0), (self.magnetic, -1.0)):
            if numbers is None:
                continue
            own = (current[..., np.maximum(np.abs(numbers) - 1, 0)] * np.sign(numbers)).astype(np.complex64)    # (2, looks, triangles, 3)
            weighed = np.einsum("plti,tij->pltj", own, self.pair.astype(np.float32), optimize=True)
            whole = own.sum(-1)
            found = found + sign * np.stack(
                [np.einsum("lti,lti->l", weighed[a], own[b]) - np.einsum("lt,lt,t->l", whole[a], whole[b], self.apart) / self.k ** 2
                 for a, b in ((0, 0), (1, 1), (1, 0))], 1)
        return self.k ** 2 / (4.0 * np.pi) * found

    def solved(self, factors, order, sides):
        """The currents of the looks: (unknowns, looks)."""
        return self._solve(factors, order, sides, trans=1, overwrite_b=True)[0]

    def fields(self, directions, told=lambda share: None):
        """As in GRIM, and the currents of each block of looks are taken for the correction."""
        import scipy.linalg.lapack as lapack
        self._solve, blocks = lapack.cgetrs, []

        def seen(factors, order, sides, **_more):
            x = self.solved(factors, order, sides)
            begun, count = time.time(), x.shape[1] // 2
            current = x.T.reshape(2, count, self.size)
            with ThreadPoolExecutor(self.threads) as pool:
                blocks.append(np.concatenate(list(pool.map(lambda at: self.moved(current[:, at:at + 8]), range(0, count, 8)))))
            self.spent += time.time() - begun
            return x, 0

        lapack.cgetrs = seen
        try:
            result = super().fields(directions, told)
        finally:
            lapack.cgetrs = self._solve
        self.change = np.concatenate(blocks)
        return result


class Compressed(Corrected):
    tol, leaf, half, at_once = 3e-4, 1024, False, 1

    def fill(self, told=lambda share: None):
        """Nothing: the rows are made part by part while the equations are solved."""

    def rows_of(self, numbers):
        """The rows of these unknowns."""
        currents = [self.electric] if self.magnetic is None else [self.electric, self.magnetic]
        at = np.full(self.size + 1, -1, np.int32)
        at[numbers + 1] = np.arange(len(numbers))               # 0 is no current
        mine = [at[np.abs(each)] for each in currents]
        wanted = np.flatnonzero(np.any([(each >= 0).any(1) for each in mine], axis=0))
        rows, lock = np.zeros((len(numbers), self.size), np.complex64), threading.Lock()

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
                rows[there] += found

        with ThreadPoolExecutor(max(1, self.threads // self.at_once)) as pool:
            list(pool.map(add, range(0, len(wanted), 32)))
        return rows

    def factor(self):
        self.factors = self.order = None
        place, side = places(self.corners, self.electric, self.magnetic)
        self.solver = packed_matrix.Packed(place, self.rows_of, side, tol=self.tol, leaf=self.leaf, half=self.half, at_once=self.at_once)

    def solved(self, factors, order, sides):
        with ThreadPoolExecutor(self.threads) as pool:          # some of the looks in each thread
            return np.concatenate(list(pool.map(self.solver.solve, np.array_split(sides, self.threads, axis=1))), axis=1)


def places(corners, *currents, count=None):
    """Where each current stands, as the mean of the middles of its triangles, and the mean side of the triangles."""
    size = count or max(int(np.abs(each).max()) for each in currents if each is not None)
    place, often, middle = np.zeros((size, 3)), np.zeros(size), corners.mean(1)
    for each in currents:
        for i in range(3) if each is not None else ():
            at = np.abs(each[:, i]) - 1
            np.add.at(place, at[at >= 0], middle[at >= 0])
            np.add.at(often, at[at >= 0], 1.0)
    return place / often[:, None], float(np.linalg.norm(corners[:, 1] - corners[:, 0], axis=1).mean())


def main():
    from GRIM_Backend.po.calculation.mesh_estimate import to_axis_frame
    ghz = float(sys.argv[3])
    wave, threads = fw.C0 / (ghz * 1e9), int(given.get("threads", 4))
    mesh = np.load(sys.argv[2])
    if given.get("nose", "z") == "z":
        mesh = mesh @ np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]])
    frame = to_axis_frame(np.eye(3))
    shape = m.MeshShape(mesh @ frame)
    skin, impedance, coated = fw.skin_of(shape), None, 0.0
    if "coat" in given:
        impedance, coated = np.array([0.0, complex(given["coat"]) / 376.730313668]), 1.0
        skin = skin._replace(coat=np.ones(len(skin.faces), np.int32))
    fw._SHARE, fw._LOSS = float(given.get("share", fw._SHARE)), float(given.get("loss", fw._LOSS))
    size = fw.Size.of(shape, coated)
    finer = 1.0 if impedance is None else float(fw.finer_for(impedance[:, None], 1)[0])
    side = size.side(ghz, finer) if given.get("side", "tab") == "tab" else float(given["side"]) * wave
    azimuth, elevation = (q.ravel() for q in np.meshgrid(np.arange(90.0, -91.0, -1.0), [0.0, 10.0, 20.0, 30.0]))
    d, v, h = (each @ frame for each in m.looks_of(azimuth, elevation))
    Compressed.tol, Compressed.leaf, Compressed.half = float(given.get("tol", 3e-4)), int(given.get("leaf", 1024)), "half" in given
    Compressed.at_once = int(given.get("at_once", 1))
    times = [time.time()]
    even = fw.even(skin, side); times.append(time.time())
    system = (Compressed if "tol" in given else Corrected)(even, skin.triangles, side, ghz, threads, impedance); times.append(time.time())
    system.fill(); times.append(time.time())
    system.factor(); times.append(time.time())
    found = system.fields(d); times.append(time.time())
    # from the polarizations about the axis to V and H of the tab
    one, two = fw._pol_unit_vectors(d)
    a, b, p, q = (one * v).sum(1), (two * v).sum(1), (one * h).sum(1), (two * h).sum(1)

    def tab(F):
        vv, hh, vh = F.T
        return np.stack([a * a * vv + b * b * hh + 2 * a * b * vh, p * p * vv + q * q * hh + 2 * p * q * vh, a * p * vv + b * q * hh + (a * q + b * p) * vh], 1)

    t = np.diff(times)
    print(f"{os.path.basename(sys.argv[2])} at {ghz:g} GHz, sides of {side / wave:.3f} wavelengths, share {fw._SHARE:g}: {len(even.faces):,} triangles, {system.size:,} unknowns, "
          f"{8e-9 * system.size ** 2:.2f} GB as a whole; triangles {t[0]:.1f}, matrix {t[2]:.1f}, solution {t[3]:.1f}, {len(d)} looks {t[4]:.1f} s; "
          f"the correction {system.spent:.1f} s; of the processor {time.process_time():.0f} s", flush=True)
    try:
        import resource
        most = f"at most {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.2f} GB in use"
    except ImportError:                                         # Windows
        most = ""
    print("  ", system.solver.told() + ";" if "tol" in given else "", most, flush=True)
    if "out" in given:
        np.savez(given["out"], F=tab(found), N=system.size, triangles=len(even.faces))
        np.savez(given["out"].replace(".npz", "_fixed.npz"), F=tab(found + system.change), N=system.size, triangles=len(even.faces))


if __name__ == "__main__":
    main()
