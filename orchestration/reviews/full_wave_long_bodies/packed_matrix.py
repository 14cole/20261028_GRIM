"""packed_matrix.py: solve a large dense system of equations directly, without ever having its matrix as a whole. A trial, outside GRIM.

Every unknown has a place in space. The body is cut in two, and each part in two again, always by the flat cut that meets the
least skin: across the body between two sets of fins, or along the root of a wing. What the two sides of a cut do to each other
is of low rank. So it is kept as the product of two thin matrices, with an error of at most ``tol`` of the block. The small
parts at the end are solved as usual, and joined two by two. Nothing is iterated, so every further look costs little.

    solver = Packed(place, rows, near)      place (n, 3); rows(numbers, columns) -> that part of the matrix
    x = solver.solve(b)                         b (n, right sides)

The matrix has to be its own transpose. So what one side of a cut does to the other is made, squeezed and kept only once.

``near`` is the side of the triangles: a cut "meets" the unknowns that lie no further from it. The idea is the one of Codex's
solver. The code is my own. It needs NumPy and SciPy only.
"""
import copy
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.linalg import cholesky, inv, lu_factor, lu_solve, qr
from scipy.linalg.blas import ctrsm, zherk
from scipy.sparse import csr_matrix

WAYS = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [1, 1, 0], [1, -1, 0], [1, 0, 1], [1, 0, -1], [0, 1, 1], [0, 1, -1]], float)
WAYS /= np.linalg.norm(WAYS, axis=1)[:, None]


def squeeze(a, tol, first=96):
    """(u, v) with a = u v but for ``tol`` of its norm. ``a`` has its columns one after the other and is used up. Where that
    would save nothing, u is the identity."""
    m, n = a.shape
    whole = np.linalg.norm(a)
    if whole == 0.0 or min(m, n) == 0:
        return np.zeros((m, 0), a.dtype, order="F"), np.zeros((0, n), a.dtype, order="F")
    rng, us, vs, rank, k, before = np.random.default_rng(5), [], [], 0, min(first, m, n), 1.0
    while rank + k <= 0.85 * min(m, n):
        # k random sums of the columns tell where the columns of what is left point
        mix = csr_matrix((rng.choice([-1.0, 1.0], n).astype(np.float32), (rng.integers(k, size=n), np.arange(n))), shape=(k, n))
        u = qr(np.asfortranarray((mix @ a.T).T), mode="economic", overwrite_a=True, check_finite=False)[0]
        v = u.conj().T @ a
        a -= u @ v
        us.append(u)
        vs.append(v)
        rank += k
        left = np.linalg.norm(a) / whole                    # measured, not guessed
        if left <= tol:
            tail = np.sqrt(np.cumsum((np.abs(v[::-1]) ** 2).sum(1))) / whole
            drop = min(k - 1, int(np.searchsorted(tail, 0.96 * tol - left))) if left < 0.96 * tol else 0
            us[-1], vs[-1] = u[:, :k - drop], v[:k - drop]
            return np.asfortranarray(np.concatenate(us, 1)), np.asfortranarray(np.concatenate(vs, 0))
        rate = max(0.01, np.log(before / left))
        before, k = left, int(np.clip(1.1 * k * np.log(left / tol) / rate + 8, 32, 256))
        k = min(k, m - rank, n - rank)
        if k <= 0:
            break
    for u, v in zip(us, vs):                                # no gain: put it together again
        a += u @ v
    return np.eye(m, dtype=a.dtype, order="F"), a


class Full:
    """A matrix (rank, n) as it is."""

    def __init__(self, a):
        self.a, self.nbytes = a, a.nbytes

    def whole(self):
        return self.a

    def times(self, b):                                     # a @ b
        return self.a @ b

    def off(self, b, p):                                    # b -= a.T @ p
        b -= self.a.T @ p


class Half:
    """A matrix (rank, n) in half the memory: 16 bits for each real and each imaginary part. Every 128 neighbors in a row have a
    scale of their own, as the rows fall off quickly away from the cut. That rounds by about 4e-5, and takes about as long again
    as the products themselves."""

    def __init__(self, a):
        rank, self.n = a.shape
        real = np.zeros((rank, 256 * -(-self.n // 128)), np.float32)
        real[:, :2 * self.n] = np.ascontiguousarray(a).view(np.float32)
        real = real.reshape(rank, -(-self.n // 128), 256)
        self.scale = np.maximum(np.abs(real).max(2, keepdims=True), 1e-30) / np.float32(32767.0)
        real /= self.scale
        self.small = np.rint(real, out=real).astype(np.int16)
        self.nbytes = self.small.nbytes + self.scale.nbytes

    def whole(self):
        return self._rows(slice(None))

    def _rows(self, some):
        real = self.small[some] * self.scale[some]                  # of float32
        return real.reshape(len(real), 256 * real.shape[1])[:, :2 * self.n].view(np.complex64)

    def times(self, b):
        found = np.empty((len(self.small), b.shape[1]), np.complex64, order="F")
        for at in range(0, len(found), 64):
            found[at:at + 64] = self._rows(slice(at, at + 64)) @ b
        return found

    def off(self, b, p):
        for at in range(0, len(p), 64):
            b -= self._rows(slice(at, at + 64)).T @ p[at:at + 64]


def lu_solved(factor, b):
    """The solution, in the place of b. SciPy adds one to the row numbers while it works, so threads must not share them."""
    return lu_solve((factor[0], factor[1].copy()), b, overwrite_b=True, check_finite=False)


def turned(y):
    """(q, r) with y = q r, in the place of y: the columns of q stand at right angles to each other and have the length 1.

    The factors are kept with few digits. Half a closed body by itself is an open hull, and fields can ring in it. That makes y many
    times stronger than what it does to the whole body, where the ringing cancels. Rounded as it is, it would leave more behind than
    the whole packing. The rounding of q counts only against the sum, q (r p)."""
    n, k = y.shape
    square = np.zeros((k, k), complex, order="F")
    for at in range(0, n, 4096):
        square += zherk(1.0, np.asfortranarray(y[at:at + 4096], dtype=complex), trans=2)
    square[np.arange(k), np.arange(k)] += 1e-13 * np.trace(square).real
    r = np.asfortranarray(np.triu(cholesky(square, check_finite=False)), dtype=np.complex64)
    return ctrsm(1.0, r, y, side=1, overwrite_b=1), r


def total(tree):
    return tree if isinstance(tree, int) else total(tree[0]) + total(tree[1])


class Packed:
    def __init__(self, place, rows, near, tol=3e-4, leaf=1024, half=False, at_once=1, solve_now=True):
        self.place, self.rows, self.near, self.tol, self.leaf, self.at_once = place, rows, near, tol, leaf, at_once
        self.keep = Half if half else Full                      # the thin matrices: in half the memory, or as they are
        self.cuts = []
        self.tree, self.sorted = self._parts(np.arange(len(place)))
        if solve_now:
            self.factor()

    def factor(self):
        """Solve the small parts and join them. ``at_once`` threads work side by side, each needs the rows of a small part. Each one
        takes the next small part along the tree, and whoever has the second half of a larger part joins the two at once. So few
        strips wait in memory, and no thread waits for another. Those that find nothing left to do help with the last joints."""
        self.ranks, self.seconds = [], dict(rows=0.0, squeeze=0.0, merge=0.0, join=0.0)
        small, above, found, lock = [], {}, {}, threading.Lock()

        def plan(tree, lo, others):                             # a part is known by its range (first, last + 1)
            n = total(tree)
            if isinstance(tree, int):
                small.append((lo, lo + n, others))
                return
            cut = lo + total(tree[0])
            above[lo, cut] = above[cut, lo + n] = lo, cut, lo + n, others
            plan(tree[0], lo, others + [(cut, lo + n)])
            plan(tree[1], cut, others)                          # what the first part does to it is the same, transposed

        plan(self.tree, 0, [])
        small.reverse()
        self.busy = self.at_once

        def work(_):
            try:
                while True:
                    with lock:
                        if not small:
                            return
                        lo, hi, others = small.pop()
                    part = self._small(lo, hi, others)
                    while (lo, hi) in above:
                        first, cut, last, others = above[lo, hi]
                        with lock:
                            found[lo, hi] = part
                            if (first, cut) not in found or (cut, last) not in found:
                                part = None
                                break
                            halves = found.pop((first, cut)), found.pop((cut, last))
                        part = None
                        lo, hi, part = first, last, self._joined(cut - first, last - first, others, *halves)
                        halves = None
                    else:
                        self.solver = part[0]
            except BaseException:
                with lock:
                    small.clear()
                raise
            finally:
                with lock:
                    self.busy -= 1

        if self.at_once < 2:
            work(0)
        else:
            with ThreadPoolExecutor(self.at_once) as pool:
                list(pool.map(work, range(self.at_once)))

    def like(self, rows):
        """Another matrix with the same order of the unknowns."""
        other = copy.copy(self)
        other.rows = rows
        return other

    # ---- the order ----

    def _parts(self, some):
        """(tree, order): a leaf of the tree is its number of unknowns, a node the pair of its parts."""
        if len(some) <= 1.5 * self.leaf:
            return len(some), some
        order, cut, met = self._cut(self.place[some])
        self.cuts.append((len(some), cut, met))
        some = some[order]
        (one, first), (two, second) = self._parts(some[:cut]), self._parts(some[cut:])
        return (one, two), np.concatenate([first, second])

    def _cut(self, place):
        """(order, where to cut it, how many it meets)."""
        n, best = len(place), (np.inf,)
        low = max(0.5 * self.leaf / n, 0.08)
        at = np.unique((n * np.linspace(low, 1.0 - low, 201)).astype(int))
        share = at / n
        worth = -(share * np.log2(share) + (1 - share) * np.log2(1 - share))        # 1 for halves, 0.72 for a fifth
        for way in WAYS:
            along = place @ way
            order = np.argsort(along, kind="stable")
            along = along[order]
            met = np.searchsorted(along, along[at] + self.near) - np.searchsorted(along, along[at] - self.near)
            cost = (met + 30) / worth
            i = int(cost.argmin())
            if cost[i] < best[0]:
                best = cost[i], order, int(at[i]), int(met[i])
        return best[1:]

    def expected_bytes(self, per_met=1.75):
        """The memory of the factors, told from the shape alone: the rank of a cut is ``per_met`` times the unknowns it meets."""
        leaves, todo = 0, [self.tree]
        while todo:
            tree = todo.pop()
            if isinstance(tree, int):
                leaves += tree ** 2
            else:
                todo += tree
        return 8.0 * (leaves + per_met * sum(n * met for n, _cut, met in self.cuts))

    # ---- the solution ----

    def _small(self, lo, hi, others):
        """Solve a small part by itself. ``others`` are the ranges of unknowns on the other side of the cuts further up: what these
        do to the part comes back, too, each as (u, v)."""
        begun = time.time()
        rows = self.rows(self.sorted[lo:hi], np.concatenate([self.sorted[a:b] for a, b in [(lo, hi)] + others]))
        self.seconds["rows"] += time.time() - begun
        begun = time.time()
        strips, at = [], hi - lo
        for a, b in others:
            u, v = squeeze(np.asfortranarray(rows[:, at:at + b - a]), 0.5 * self.tol)
            strips.append((u, self.keep(v)))
            at += b - a
        own = rows[:, :hi - lo]
        node = lu_factor(np.asfortranarray(0.5 * (own + own.T)), overwrite_a=True, check_finite=False),
        self.seconds["squeeze"] += time.time() - begun
        return node, strips

    def _joined(self, cut, n, others, first, second):
        """Two parts that are solved by themselves, as one."""
        (one, left), (two, right) = first, second
        begun = time.time()
        u, v = left.pop()                                       # the first part hears u v x2, the second one the same transposed: v' u' x1
        self.ranks.append((n, u.shape[1], u.shape[1]))
        y1, y2 = self._shared(one, np.array(u, order="F")), self._shared(two, np.asfortranarray(v.whole().T))
        # With p = v x2, q = u' x1 and c the parts solved by themselves: q + g p = u' c1 = y1' b1, p + f q = v c2 = y2' b2, and then
        # x1 = c1 - y1 p, x2 = c2 - y2 q. f and g are their own transposes.
        f, g = v.times(y2), u.T @ y1
        small = np.asfortranarray(-(f @ g))
        small[np.arange(len(small)), np.arange(len(small))] += 1.0
        small = inv(small, overwrite_a=True, check_finite=False)
        (y1, r1), (y2, r2) = turned(y1), turned(y2)
        mixed = small @ r2.T                                    # with y = q r all of it is x = c - q (m (q' b))
        m11, m12, m22 = -(r1 @ (small @ f) @ r1.T), r1 @ mixed, -(r2 @ (g @ mixed))
        node = one, two, cut, self.keep(y1.T), self.keep(y2.T), m11, m12, m22
        self.seconds["join"] += time.time() - begun
        begun, strips = time.time(), []
        for i in range(len(others)):
            (ua, va), (ub, vb) = left[i], right[i]
            left[i] = right[i] = None                           # each takes memory
            q, v = squeeze(np.asfortranarray(np.concatenate([va.whole(), vb.whole()])), 0.3 * self.tol)
            u = np.empty((n, len(v)), v.dtype, order="F")
            u[:cut], u[cut:] = ua @ q[:ua.shape[1]], ub @ q[ua.shape[1]:]
            strips.append((u, self.keep(v)))
        self.seconds["merge"] += time.time() - begun
        return node, strips

    def _shared(self, node, b):
        """As _solved, by all the threads that have nothing else to do."""
        threads = self.at_once // max(1, self.busy)
        if threads < 2 or b.shape[1] < 32 * threads:
            return self._solved(node, b)
        with ThreadPoolExecutor(threads) as pool:
            return np.asfortranarray(np.concatenate(list(pool.map(
                lambda some: self._solved(node, np.asfortranarray(some)), np.array_split(b, threads, axis=1))), axis=1))

    def _solved(self, node, b):
        """The solution, in the place of b."""
        if len(node) == 1:
            return lu_solved(node[0], b)
        one, two, cut, q1, q2, m11, m12, m22 = node
        p1, p2 = q1.times(b[:cut]), q2.times(b[cut:])
        b[:cut], b[cut:] = self._solved(one, np.asfortranarray(b[:cut])), self._solved(two, np.asfortranarray(b[cut:]))
        q1.off(b[:cut], m11 @ p1 + m12 @ p2)
        q2.off(b[cut:], m12.T @ p1 + m22 @ p2)
        return b

    def solve(self, b):
        x = np.empty_like(b)
        x[self.sorted] = self._solved(self.solver, np.asfortranarray(b[self.sorted]))
        return x

    def bytes(self, node=None):
        node = self.solver if node is None else node
        if len(node) == 1:
            return node[0][0].nbytes
        return self.bytes(node[0]) + self.bytes(node[1]) + sum(each.nbytes for each in node[3:])

    def told(self):
        n = len(self.place)
        top = sorted(self.ranks, reverse=True)[:5]
        met = {size: met for size, _cut, met in self.cuts}
        return (f"packed: tol {self.tol:g}, {self.bytes() / 1e9:.2f} GB ({self.bytes() / (8e-9 * n * n) / 1e9:.1%} of the whole matrix; "
                f"{self.expected_bytes() / 1e9:.2f} told from the shape); largest cuts (unknowns, ranks, met) "
                f"{[(size, max(a, b), met[size]) for size, a, b in top]}; seconds {({k: round(v, 1) for k, v in self.seconds.items()})}")
