"""ringing.py: full wave on closed bodies without false resonances, and without paying for it. A trial, outside GRIM.

A closed metal body rings inside at certain frequencies, like a cavity, and the larger it is in wavelengths, the closer they lie.
Near one of them the electric equation hardly tells how much of the ringing current belongs to the answer. Solved exactly that
would not matter, because such a current sends nothing outside. On triangles it does send a little, and there is a lot of it. So
Full Wave adds a share of the magnetic equation to every row. That equation is less accurate, and every answer pays for it.

Here the electric equation stays alone. The magnetic one tells only how much of the ringing currents there is:

1. The currents V that the matrix Z turns into next to nothing. A solution blows them up more than all others, so a few solutions
   for random right sides bring them out. The ones that ring are among them.
2. T, some rows of the magnetic equation, spread over the skin. They say that there is no magnetic field right below the skin. Right
   at sharp edges that equation is 20 to 40% off, elsewhere mostly 2 to 3%, also on thin fins. So no row is taken beside a sharp edge.
3. For each look the amounts c of V that make two things small together (least squares): what those rows are violated by, their
   right side - T (x + V c), and what the electric equation is then violated by, Z V c.
4. The field outside from the stationary expression S(y) = 2 b.y - y.Z y at y = x + V c. Its error is of second order in that of
   the currents, as that of b.x is without ringing. With Z x = b it is b.y - (Z V c).x - c.(V.Z V) c.

Whoever corrects the field for the flat triangles (flat_triangles.py) has to take the cleared currents x + V c for it.
"""
import numpy as np

ROWS = 16                               # rows of the magnetic equation for each ringing current
ALONE = 1e6                             # with this share of the magnetic equation nothing is left of the electric one


def how_many(corners, k, near=0.002):
    """About how many resonances lie within this share of the frequency, up and down: those of the space inside by its volume, and
    those of thin parts, with the field across them, by their skin."""
    up = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    volume, skin = abs(np.einsum("ti,ti->", corners[:, 0], up)) / 6.0, np.linalg.norm(up, axis=1).sum() / 2.0
    return 2.0 * near * (volume * k ** 3 / np.pi ** 2 + skin * k ** 2 / (4.0 * np.pi))


def beside_edges(corners, sharp=30.0):
    """(triangles): which ones have a corner on an edge where the skin turns by more degrees than this."""
    up = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    normal, places = up / np.linalg.norm(up, axis=1)[:, None], corners.reshape(-1, 3)
    point = np.unique(np.round(places / (1e-7 * np.ptp(places, axis=0).max())), axis=0, return_inverse=True)[1].reshape(-1, 3)
    ends = np.sort(point[:, [[1, 2], [2, 0], [0, 1]]].reshape(-1, 2), axis=1)
    edge = np.unique(ends, axis=0, return_inverse=True)[1].ravel()
    both = np.zeros((edge.max() + 1, 3))
    np.add.at(both, edge, np.repeat(normal, 3, axis=0))
    marked = np.zeros(point.max() + 1, bool)
    marked[ends[np.linalg.norm(both, axis=1)[edge] < 2.0 * np.cos(np.radians(0.5 * sharp))]] = True
    return marked[point].any(1)


def some_rows(electric, coat, many, corners, seed=2):
    """Currents spread over the bare skin, as many as asked for or all, and none beside a sharp edge unless there are no others. On
    coated skin Full Wave has both equations anyway. ``corners`` are those of the whole body, the triangles of ``electric`` first."""
    bare = np.ones(len(electric), bool) if coat is None else ~coat[:, 2:4].any(1)
    there, beside = (np.unique(np.abs(electric[some])) for some in (bare, bare & beside_edges(corners)[:len(electric)]))
    away = np.setdiff1d(there, beside)
    there = (away if len(away) > many // 4 else there)
    there = there[there > 0] - 1
    return np.sort(np.random.default_rng(seed).choice(there, min(many, len(there)), replace=False))


def waves(fw, body, numbers, d, v, h):
    """(numbers, 2 looks): the right sides of those rows of the magnetic equation, for V first and then for H."""
    at = np.zeros(body.size + 1, np.int32)
    at[numbers + 1] = 1 + np.arange(len(numbers))
    mine = np.sign(body.electric) * at[np.abs(body.electric)]
    some = np.flatnonzero(mine.any(1))
    corners, mine = np.ascontiguousarray(body.corners[some]), np.ascontiguousarray(mine[some], dtype=np.int32)
    coat = None if body.coat is None else np.ascontiguousarray(body.coat[some])
    looks = [np.ascontiguousarray(each, dtype=float) for each in (d, v, h)]
    out, sides = (np.zeros((2, len(d), len(numbers)), kind) for kind in (complex, np.complex64))
    fw._library().fw_waves(
        fw._at(corners), fw.ctypes.c_int64(len(some)), fw._at(mine), None, fw._at(coat), *(fw._at(each) for each in looks),
        fw.ctypes.c_int64(len(d)), fw.ctypes.c_int64(len(numbers)), fw.ctypes.c_double(body.k), fw.ctypes.c_double(1.0),
        fw._at(out), fw._at(sides))
    return (sides - out).reshape(-1, len(numbers)).T.astype(np.complex64)


def nearly_ringing(solve, size, many, none=None, metal=None, seed=1):
    """V (size, many) at right angles, Z V, and the sizes of Z V, the smallest first. ``solve`` is that of a matrix Z that is its own
    transpose, but for the sign between electric currents and the magnetic ones, which begin at ``metal``. ``none`` are unknowns that
    are not there."""
    rng = np.random.default_rng(seed)
    q = (rng.standard_normal((size, many), np.float32) + 1j * rng.standard_normal((size, many), np.float32)).astype(np.complex64)
    for last in (False, False, True):                       # with the matrix, with its conjugate, and with it again
        if none is not None:
            q[none] = 0.0
        v, r = np.linalg.qr(solve(np.array(q, order="F")))
        if not last:
            q = v.conj()
            q[metal:] *= -1.0                               # of no importance where there are none
    zv = np.linalg.solve(r.T, q.T).T
    _u, sizes, w = np.linalg.svd(zv, full_matrices=False)
    w = w[::-1].conj().T
    return (v @ w).astype(np.complex64), (zv @ w).astype(np.complex64), sizes[::-1]


class Cleared:
    """What clears the answers of ``solve``. ``add`` takes the rows T, in as many pieces as one likes."""

    def __init__(self, solve, size, many, none=None, metal=None, weight=3.0):
        metal = size if metal is None else metal
        self.v, self.zv, self.sizes = nearly_ringing(solve, size, many, none, metal)
        self.zv[metal:] *= -1.0                             # so that it is that of a matrix that is its own transpose
        self.both, self.weight, self.seen, self.back = self.v.T @ self.zv, weight, [], 0.0

    def add(self, rows):
        seen = rows @ self.v
        self.seen.append(seen)
        self.back = self.back + seen.conj().T @ rows        # all that is needed of T itself

    def amounts(self, x, sides, wave):
        """(many, looks): how much of V has to be added to the answers x for these right sides, of the electric equation and of T. A
        row of the electric one counts ``weight`` times as much as one of the magnetic one."""
        seen = np.concatenate(self.seen).astype(complex)
        one, other = (np.mean(np.abs(each) ** 2) for each in (wave, sides))
        full = seen.conj().T @ seen / one + np.diag((self.weight * self.sizes) ** 2 / other)
        return np.linalg.solve(full, (seen.conj().T @ wave - self.back @ x) / one).astype(np.complex64)

    def less(self, x, c, got, by):
        """(looks): what has to be taken from b.(x + V c) for the looks ``got`` received and ``by`` sent, both slices of the columns."""
        return np.einsum("vl,vl->l", self.zv.T @ x[:, got] + self.both.T @ c[:, got], c[:, by])


class Part:
    """One problem of a body with mirror planes (../accuracy_goal/mirrored.py), whose answers are cleared. ``solve`` takes the looks block
    by block in their order; ``less`` has to be taken from the sums of its fields."""

    def __init__(self, fw, odd, body, s, solve, numbers, looks, many):
        self.fw, self.odd, self.body, self.s, self.plain, self.numbers, self.at, self.less = fw, odd, body, s, solve, numbers, 0, []
        self.looks, self.none = [np.ascontiguousarray(each, dtype=float) for each in looks], body._forbidden(s)
        self.clear = Cleared(solve, body.each, many, self.none, body.metal)

    def solve(self, b):
        body, count = self.body, b.shape[1] // 2
        mine, sides = [each[self.at:self.at + count] for each in self.looks], np.array(b)
        x = self.plain(np.array(b, order="F"))
        self.at += count
        each = waves(self.fw, body, np.concatenate([self.numbers + g * body.each for g in body.images]), *mine)
        wave = sum((-1.0 if self.odd(self.s & g) else 1.0) * part for g, part in zip(body.images, np.split(each, len(body.images))))
        wave[np.isin(self.numbers, self.none)] = 0.0
        c, v, h = self.clear.amounts(x, sides, wave.astype(np.complex64)), slice(0, count), slice(count, None)
        self.less.append(np.stack([self.clear.less(x, c, v, v), self.clear.less(x, c, h, h)], 1))
        return x + self.clear.v @ c
