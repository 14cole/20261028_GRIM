"""iteration_steps.py CHECKOUT MESH.npy GHZ [nose=z|y] [side=.22] [shares=0;1] [helps=blocks;near] [near=.5] [most=600] [threads=1]: a trial,
outside GRIM.

How many products with the matrix an iteration (GMRES) needs for each look with Full Wave's equations. A fast multipole method makes
these products cheap, and nothing else. Full Wave solves its equations directly, so it needs none.

8 directions, V and H, each from zero. Two aids for the iteration: blocks of up to 256 neighbors solved exactly, or everything within
``near`` wavelengths (sparse LU). ``shares`` are those of the magnetic equation: 0 is the electric equation alone, as with ringing.py,
and 1 the usual even mix of both. MESH.npy holds triangles in meters. The matrix is made as a whole, 8 bytes for each pair of unknowns.
"""
import os
import sys
import time

import numpy as np

given = dict(each.partition("=")[::2] for each in sys.argv[4:])
kept, sys.argv = sys.argv, [sys.argv[0], sys.argv[1], "none"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flat_triangles as f  # noqa: E402
sys.argv = kept
from whole_body import places  # noqa: E402
from scipy.linalg import lu_factor, lu_solve  # noqa: E402
from scipy.sparse import csc_matrix  # noqa: E402
from scipy.sparse.linalg import splu  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

m, fw = f.m, f.fw


def blocks(place, most=256):
    todo, done = [np.arange(len(place))], []
    while todo:
        some = todo.pop()
        if len(some) <= most:
            done.append(some)
            continue
        axis = np.argmax(np.ptp(place[some], axis=0))
        order = some[np.argsort(place[some, axis], kind="stable")]
        todo += [order[:len(order) // 2], order[len(order) // 2:]]
    return done


def gmres(times, b, most, goals):
    """b (n, columns). The steps that each column needs to each goal (relative residual), and y at the last."""
    n, c = b.shape
    size = np.linalg.norm(b, axis=0)
    v = np.zeros((most + 1, c, n), np.complex64)
    v[0] = (b / size).T
    r, rest = np.zeros((c, most + 1, most), complex), np.zeros((c, most + 1), complex)
    rest[:, 0] = 1.0
    cs, sn = np.zeros((c, most)), np.zeros((c, most), complex)
    found = {g: np.full(c, 0) for g in goals}
    for j in range(most):
        q = times(v[j].T).T.astype(np.complex64)
        h = np.zeros((c, j + 2), complex)
        for _ in range(2):
            for i in range(c):
                p = v[:j + 1, i].conj() @ q[i]
                q[i] -= p @ v[:j + 1, i]
                h[i, :j + 1] += p
        h[:, j + 1] = np.linalg.norm(q, axis=1)
        v[j + 1] = q / h[:, j + 1, None].real
        for i in range(j):
            a, d = h[:, i].copy(), h[:, i + 1].copy()
            h[:, i], h[:, i + 1] = cs[:, i] * a + sn[:, i] * d, -sn[:, i].conj() * a + cs[:, i] * d
        a, d = h[:, j], h[:, j + 1]
        t = np.hypot(np.abs(a), np.abs(d))
        cs[:, j] = np.abs(a) / t
        sn[:, j] = a / np.abs(a) * d.conj() / t
        h[:, j] = cs[:, j] * a + sn[:, j] * d
        r[:, :j + 1, j] = h[:, :j + 1]
        rest[:, j + 1] = -sn[:, j].conj() * rest[:, j]
        rest[:, j] = cs[:, j] * rest[:, j]
        left = np.abs(rest[:, j + 1])
        for g in goals:
            found[g][(found[g] == 0) & (left <= g)] = j + 1
        if (left <= min(goals)).all():
            break
    return found, left


def main():
    from GRIM_Backend.po.calculation.mesh_estimate import to_axis_frame
    ghz, wave = float(sys.argv[3]), fw.C0 / (float(sys.argv[3]) * 1e9)
    mesh = np.load(sys.argv[2])
    if given.get("nose", "z") == "z":
        mesh = mesh @ np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]])
    frame = to_axis_frame(np.eye(3))
    even = fw.even(fw.skin_of(m.MeshShape(mesh @ frame)), float(given.get("side", 0.22)) * wave)
    d, v, h = (each @ frame for each in m.looks_of(np.array([90.0, 75.0, 50.0, 20.0, 0.0, -30.0, -60.0, -90.0]), np.array([0.0, 10.0, 0.0, 10.0, 0.0, 10.0, 0.0, 0.0])))
    threads, goals, most = int(given.get("threads", 1)), (1e-2, 1e-3, 1e-4), int(given.get("most", 600))
    for share in map(float, given.get("shares", "0;1").split(";")):
        fw._SHARE, begun = share, time.time()
        system = fw.System(even, ghz, threads)
        system.fill()
        a, n = system.matrix, system.size
        place, _side = places(system.corners, system.electric)
        looks = [np.ascontiguousarray(each, dtype=float) for each in (d, v, h)]
        out, sides = np.zeros((2, len(d), n), complex), np.zeros((2, len(d), n), np.complex64)
        fw._library().fw_waves(fw._at(system.corners), fw.ctypes.c_int64(len(system.corners)), fw._at(system.electric), None, None, *(fw._at(each) for each in looks),
                               fw.ctypes.c_int64(len(d)), fw.ctypes.c_int64(n), fw.ctypes.c_double(system.k), fw.ctypes.c_double(share), fw._at(out), fw._at(sides))
        b = sides.reshape(-1, n).T
        print(f"{os.path.basename(sys.argv[2])} at {ghz:g} GHz, share {share:g}: {n:,} unknowns, matrix {time.time() - begun:.0f} s", flush=True)
        aids = given.get("helps", "blocks;near").split(";")
        for aid in aids:
            begun = time.time()
            if aid == "blocks":
                groups = blocks(place)
                factors = [lu_factor(a[np.ix_(g, g)]) for g in groups]
                name = f"blocks of up to {max(map(len, groups))}"

                def help_(x):
                    y = np.empty_like(x)
                    for g, each in zip(groups, factors):
                        y[g] = lu_solve(each, x[g])
                    return y
            else:
                pairs = cKDTree(place).query_pairs(float(given.get("near", 0.5)) * wave, output_type="ndarray")
                i, j = np.concatenate([pairs, pairs[:, ::-1], np.repeat(np.arange(n), 2).reshape(-1, 2)]).T
                near = splu(csc_matrix((a[i, j].astype(np.complex128), (i, j)), (n, n)))
                name = (f"all within {given.get('near', '0.5')} wavelengths ({len(i) / n:.0f} unknowns, {(near.L.nnz + near.U.nnz) / n:.0f} in the factors, "
                        f"{time.time() - begun:.0f} s)")

                def help_(x):
                    return near.solve(x.astype(np.complex128)).astype(np.complex64)
            begun = time.time()
            found, left = gmres(lambda x: a @ np.asfortranarray(help_(x)), b, most, goals)
            told = "; ".join(f"{g:g}: " + (f"{int(np.median(s)) if (s > 0).all() else 'over ' + str(most)} ({s[s > 0].min() if (s > 0).any() else '-'} to {s.max() if (s > 0).all() else 'over ' + str(most)})") for g, s in found.items())
            print(f"   {name}: steps to a residual of {told}; left {left.max():.1e}; {time.time() - begun:.0f} s", flush=True)
        del system, a


if __name__ == "__main__":
    main()
