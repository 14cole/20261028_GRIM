"""Reduced-precision storage of complex blocks, decoded chunkwise to complex64/complex128.

Formats per real component: 'c64' float32; 'i24' 24-bit, 'i16' 16-bit and 'i8' 8-bit
integers with one float32 scale per line (column of u or near block, row of v).
Uniform rounding: |error| <= scale/2 with scale = max|component of the line|/(2^(b-1)-1).
"""
import numpy as np

C64, C128, F32 = np.complex64, np.complex128, np.float32
TOP = dict(i24=8388607, i16=32767, i8=127)
BYTES = dict(c128=16, c64=8, c64r=8, i24=6, i16=4, i8=2)


class Packed:
    """A read-only complex matrix; ``by`` is the scaled line ('col' or 'row')."""
    __slots__ = ('shape', 'fmt', 'by', 'hi', 'lo', 'scale', 'dtype')
    ndim = 2

    def __init__(self, a, fmt, by='col'):
        a = np.ascontiguousarray(a)
        self.shape, self.fmt, self.by, self.dtype = a.shape, fmt, by, np.dtype(C64)
        m, n = a.shape
        real = a.view(a.real.dtype).reshape(m, 2*n)
        top = TOP[fmt]
        if by == 'col':
            peak = np.abs(real).max(axis=0, initial=0.).reshape(n, 2).max(axis=1)
            self.scale = (np.where(peak > 0, peak, 1.)/top).astype(F32)*F32(1.0000002)
            line = np.repeat(self.scale.astype(np.float64), 2)[None, :]
        else:
            peak = np.abs(real).max(axis=1, initial=0.)
            self.scale = (np.where(peak > 0, peak, 1.)/top).astype(F32)*F32(1.0000002)
            line = self.scale.astype(np.float64)[:, None]
        q = np.rint(real/line).astype(np.int32)
        self.lo = None
        if fmt == 'i24':
            self.hi = (q >> 8).astype(np.int16)
            self.lo = (q & 255).astype(np.uint8)
        else:
            self.hi = q.astype(np.int16 if fmt == 'i16' else np.int8)

    @property
    def nbytes(self):
        return self.hi.nbytes + (0 if self.lo is None else self.lo.nbytes) + self.scale.nbytes

    @property
    def size(self):
        return self.shape[0]*self.shape[1]

    def decode(self, rows=slice(None), cols=slice(None)):
        """Contiguous slices of the matrix as a new complex64 array."""
        c0, c1, _ = cols.indices(self.shape[1])
        hi = self.hi[rows, 2*c0:2*c1]
        scale = np.repeat(self.scale[c0:c1], 2)[None, :] if self.by == 'col' else self.scale[rows][:, None]
        if self.lo is None:
            out = np.multiply(hi, scale, dtype=F32)
        else:
            out = np.multiply(hi, F32(256.), dtype=F32)
            out += self.lo[rows, 2*c0:2*c1]
            out *= scale
        return np.ascontiguousarray(out).view(C64)

    def __getitem__(self, index):
        if isinstance(index, tuple):
            r, c = index
            if isinstance(r, slice) and isinstance(c, slice) and r.step in (None, 1) and c.step in (None, 1):
                return self.decode(r, c)
            if isinstance(r, slice):
                c = np.asarray(c)
                return self.decode(r, slice(int(c.min()), int(c.max())+1))[:, c-c.min()] if len(c) else np.empty((self.shape[0], 0), C64)
            r2, c2 = np.asarray(r).ravel(), np.asarray(c).ravel()
            if not len(r2) or not len(c2):
                return self.decode()[index]
            part = self.decode(slice(int(r2.min()), int(r2.max())+1), slice(int(c2.min()), int(c2.max())+1))
            return part[(np.asarray(r)-r2.min(), np.asarray(c)-c2.min())]
        if isinstance(index, slice):
            return self.decode(index)
        index = np.asarray(index)
        if not len(index):
            return np.empty((0, self.shape[1]), C64)
        return self.decode(slice(int(index.min()), int(index.max())+1))[index-index.min()]

    def buffers(self):
        return [x for x in (self.hi, self.lo, self.scale) if x is not None]


def dithered(a, seed=None):
    """complex64 by stochastic rounding: unbiased, so equal entries of a uniform mesh round independently."""
    a = np.ascontiguousarray(a)
    if a.dtype != C128:
        return a.astype(C64)
    out = np.empty(a.shape, C64)
    if seed is None:
        seed = (a.shape[0], a.shape[1], int(abs(a.ravel()[:1].view(np.float64)).sum()*1e6) & 0xffffffff if a.size else 0)
    rng = np.random.default_rng(seed)
    for i, j in chunks(a.shape[0], max(1, (1 << 16)//max(1, a.shape[1]))):
        real = a[i:j].view(np.float64)
        ulp = np.spacing(np.abs(real).astype(F32)).astype(np.float64)
        ulp *= rng.random(real.shape, dtype=F32)-F32(.5)
        out[i:j].view(F32)[...] = real+ulp
    return out


def pack(a, fmt, by='col'):
    if fmt == 'c128':
        return np.ascontiguousarray(a)
    if fmt == 'c64':
        return np.ascontiguousarray(a).astype(C64)
    if fmt == 'c64r':
        return dithered(a)
    return Packed(a, fmt, by)


def through(a, fmt, by='col'):
    """The rounded matrix in complex128 (simulation of a format)."""
    p = pack(a, fmt, by)
    return p.astype(C128) if isinstance(p, np.ndarray) else p.decode().astype(C128)


def chunks(n, width):
    return [(i, min(n, i+width)) for i in range(0, n, width)]


def product(a, x, dtype, cols=None):
    """a[:, cols] @ x in ``dtype`` (complex64 or complex128), decoding bounded column chunks."""
    c0, c1 = (0, a.shape[1]) if cols is None else cols
    if isinstance(a, np.ndarray) and a.dtype == dtype:
        return a[:, c0:c1] @ x
    m, n = a.shape[0], c1-c0
    width = max(8, (1 << 16)//max(1, m))
    out = None
    for i, j in chunks(n, width):
        part = a[:, c0+i:c0+j]
        if part.dtype != dtype:
            part = part.astype(dtype)
        value = part @ x[i:j]
        out = value if out is None else np.add(out, value, out=out)
    return out if out is not None else np.zeros((m, x.shape[1]), dtype)


def adaptive_split(u, v, rows, cols, theta):
    """Order the rank-one terms by size; returns (order, k) with terms k: at least 2^-theta below the first."""
    size = np.linalg.norm(u*rows[:, None], axis=0)*np.linalg.norm(v*cols[None, :], axis=1)
    order = np.argsort(-size, kind='stable')
    k = int(np.count_nonzero(size[order] > size.max(initial=0.)*2.**-theta)) if len(size) else 0
    return order, k


def neighbours(matrix):
    """CSR lists of unknowns at the same node (any density) and at adjacent nodes, permuted numbering."""
    from scipy.spatial import cKDTree
    xy, radius = matrix.coordinates[matrix.order], matrix.radius[matrix.order]
    tree = cKDTree(xy)
    lists = tree.query_ball_point(xy, 1.05*radius)
    return [np.asarray(sorted(x)) for x in lists]


def kept_mask(row, mode, near_lists):
    """Entries of a near block row that stay in complex128 ('d': the diagonal, 'a': also adjacent nodes)."""
    mask = np.zeros((row.stop-row.start, len(row.columns)), bool)
    where = {int(c): j for j, c in enumerate(row.columns)}
    for i in range(row.start, row.stop):
        for c in ([i] if mode == 'd' else near_lists[i]):
            j = where.get(int(c))
            if j is not None:
                mask[i-row.start, j] = True
    return mask


def equilibration(blocks, n):
    """Row and column scales from the near blocks: 1/max|row|, then 1/max|scaled column| (permuted)."""
    peak = np.zeros(n)
    for r in blocks:
        peak[r.start:r.stop] = np.maximum(peak[r.start:r.stop], np.abs(r.u[:]).max(axis=1))
    row = 1/np.where(peak > 0, peak, 1.)
    peak = np.zeros(n)
    for r in blocks:
        np.maximum.at(peak, r.columns, (np.abs(r.u[:])*row[r.start:r.stop, None]).max(axis=0))
    return row, 1/np.where(peak > 0, peak, 1.)


class Kept:
    """complex64 near block plus the rounding deltas of its most sensitive entries.

    94% of the rms field error of complex64 storage comes from the diagonal and
    29% from adjacent nodes (why.py), so those few entries keep their full value.
    ``[...]`` returns complex64 (enough for gates and the inverse); ``product``
    in complex128 restores the exact entries.
    """
    __slots__ = ('base', 'delta', 'shape', 'dtype')
    ndim = 2

    def __init__(self, a, mask, seed=None):
        from scipy import sparse
        self.base = np.ascontiguousarray(a).astype(C64) if seed is None else dithered(a, seed)
        i, j = np.nonzero(mask)
        value = (a[i, j]-self.base[i, j]).astype(C64)
        self.delta = sparse.csr_matrix((value, (i.astype(np.int32), j.astype(np.int32))), shape=a.shape)
        self.shape, self.dtype = a.shape, np.dtype(C64)

    @property
    def nbytes(self):
        d = self.delta
        return self.base.nbytes + d.data.nbytes + d.indices.nbytes + d.indptr.nbytes

    @property
    def size(self):
        return self.base.size

    def __getitem__(self, index):
        return self.base[index]

    def buffers(self):
        return [self.base, self.delta.data, self.delta.indices, self.delta.indptr]


def multiply(a, x, dtype, cols=None):
    """a[:, cols] @ x for any storage class, in ``dtype``."""
    if isinstance(a, Kept):
        y = product(a.base, x, dtype, cols)
        if dtype == C128 and cols is None:
            y += a.delta @ x
        return y
    return product(a, x, dtype, cols)


def multiply_transposed(a, y, dtype, cols=None):
    """a[:, cols].T @ y in ``dtype``."""
    c0, c1 = (0, a.shape[1]) if cols is None else cols
    if isinstance(a, np.ndarray) and a.dtype == dtype:
        return a[:, c0:c1].T @ y
    base = a.base if isinstance(a, Kept) else a
    out = np.empty((c1-c0, y.shape[1]), dtype)
    for i, j in chunks(c1-c0, max(8, (1 << 16)//max(1, a.shape[0]))):
        part = base[:, c0+i:c0+j]
        out[i:j] = (part if part.dtype == dtype else part.astype(dtype)).T @ y
    if isinstance(a, Kept) and dtype == C128 and cols is None:
        out += a.delta.T @ y
    return out


def neighbour_lists(tree, coordinates, radius):
    """Same-node and adjacent-node unknowns of every permuted unknown."""
    from scipy.spatial import cKDTree
    xy = coordinates[tree.order]
    return cKDTree(xy).query_ball_point(xy, 1.05*radius[tree.order])


def near_mask(start, stop, columns, lists):
    """Vectorized kept_mask(..., 'a') for one near block row."""
    counts = np.fromiter((len(x) for x in lists[start:stop]), np.int64, stop-start)
    i = np.repeat(np.arange(stop-start), counts)
    c = np.concatenate([np.asarray(x, np.int64) for x in lists[start:stop]])
    order = np.argsort(columns, kind='stable')
    k = np.searchsorted(columns, c, sorter=order)
    ok = k < len(columns)
    j = order[k[ok]]
    ok[ok] = columns[j] == c[ok]
    mask = np.zeros((stop-start, len(columns)), bool)
    j = order[np.searchsorted(columns, c[ok], sorter=order)]
    mask[i[ok], j] = True
    return mask
