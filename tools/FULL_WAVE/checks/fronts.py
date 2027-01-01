"""Element-separator condensation for the independent, reciprocal FEM-BI control.

Each trace edge remains until the very end. A front eliminates edges
whose supporting cells are all within one subtree. Original matrix
entries enter the tree only when the first of their endpoints is
eliminated. Children return updates without the original entries.
"""
from warnings import catch_warnings, simplefilter

import numpy as np
from scipy.linalg import LinAlgWarning, lu_factor, lu_solve
from scipy.linalg.blas import zgemm


def select_plane(midpoints, edges, order):
    """Compare how many complete edges remain in the geometric separator."""
    span = np.ptp(midpoints, axis=0)
    axes = [span.argmax()] if order == 'span' else np.argsort(-span)
    best = None
    for axis in axes:
        u = midpoints[:, axis]
        # Choose the closest balanced cut between distinct coordinates.
        i = np.argsort(u, kind='stable')
        v = u[i]
        m = len(u)//2
        gap = np.flatnonzero(np.diff(v) > span[axis]*1e-11) + 1
        if len(gap):
            j = gap[abs(gap-m).argmin()]
            if abs(j-m) < len(u)//8:
                m = j
        first, second = i[:m], i[m:]
        left, right = np.unique(edges[first]), np.unique(edges[second])
        common = np.intersect1d(left, right, assume_unique=True)
        if best is None or len(common) < best[0]:
            best = len(common), (first, second), (left, right), common
    return best[1:]


class Fronts:
    def __init__(self, dom, matrix, leaf=120, order='small'):
        if order not in ('small', 'span') or leaf < 1:
            raise ValueError('Choose a positive leaf count and small or span ordering')
        n = len(dom.edges)
        if (matrix.shape != (n,n) or len(dom.cells) == 0 or not np.isfinite(matrix.data).all()
                or np.linalg.norm((matrix-matrix.T).data) > 2e-12*np.linalg.norm(matrix.data)):
            raise ValueError('Expected a finite reciprocal edge matrix')
        self.n = n - dom.m
        self.m = dom.m
        self.ops = []
        self.dimensions = []
        self.nnz = 0
        self.growth = 0.
        self.order = order
        self.leaf = leaf
        self.min_pivot = np.inf

        centers = dom.boundary.points[dom.cells].mean(axis=1)
        ids = np.arange(len(dom.cells))
        indices = np.arange(n)
        with catch_warnings():
            simplefilter('error', LinAlgWarning)
            self.schur = self._node(dom, matrix, centers, ids, indices[:dom.m], indices[dom.m:])
        self.schur += matrix[:dom.m,:dom.m].toarray()
        if (not np.isfinite(self.schur).all() or
                sum(len(op[0]) for op in self.ops) != self.n):
            raise ArithmeticError('Failed to condense the full set of private edge equations')

    def _node(self, dom, matrix, centers, cells, outer, free):
        if not len(free):
            return np.zeros((len(outer), len(outer)), complex)
        parts = None
        front = free
        if len(free) > self.leaf and len(cells) > 1:
            parts, groups, common = select_plane(centers[cells], dom.dof[cells], self.order)
            front = np.intersect1d(common, free, assume_unique=True)
        q = len(front)
        scope = np.r_[front, outer]
        self.dimensions.append((q, len(outer)))
        # The front diagonal, coupling to remaining edges, and update.
        head = matrix[:,front][scope,:].toarray(order='F')
        delta = np.zeros((len(outer), len(outer)), complex, order='F')
        if parts is not None:
            for members, edges in zip(parts, groups):
                positions = np.flatnonzero(np.isin(scope, edges, assume_unique=True))
                boundary = scope[positions]
                interior = np.setdiff1d(edges, boundary, assume_unique=True)
                child = self._node(dom, matrix, centers, cells[members], boundary, interior)
                k = np.searchsorted(positions, q)
                if k:
                    head[np.ix_(positions, positions[:k])] += child[:, :k]
                j = positions[k:] - q
                delta[np.ix_(j, j)] += child[k:, k:]
                del child
        if not q:
            return delta
        # Transpose symmetry, without conjugation, is essential here.
        a, c = head[:q], head[q:]
        scale = np.max(abs(a))
        lu = lu_factor(a, check_finite=False)
        self.min_pivot = min(self.min_pivot, abs(lu[0].diagonal()).min()/scale)
        self.growth = max(self.growth, abs(lu[0]).max()/scale)
        if len(outer):
            w = lu_solve(lu, c.T, check_finite=False)
            delta = zgemm(-1., c, w, beta=1., c=delta, overwrite_c=True)
        else:
            w = np.empty((q,0), complex)
        # A subsequent call to solve() asks only for the interior block
        # inverse. Boundary columns have already entered the Schur product.
        keep = outer >= self.m
        self.ops.append((front-self.m, outer[keep]-self.m, lu, w[:,keep].copy(order='F')))
        self.nnz += lu[0].size + q*int(keep.sum())
        return delta

    def solve(self, rhs):
        """Apply the inverse of the uncondensed interior matrix to dense loads."""
        x = np.array(rhs, dtype=complex, copy=True)
        if x.ndim not in (1,2) or len(x) != self.n or not np.isfinite(x).all():
            raise ValueError('Invalid interior right-hand side')
        for front, rest, lu, w in self.ops:
            b = x[front]
            if len(rest):
                x[rest] -= w.T @ b
            x[front] = lu_solve(lu, b, check_finite=False)
        for front, rest, lu, w in reversed(self.ops):
            if len(rest):
                x[front] -= w @ x[rest]
        return x

    def summary(self):
        return dict(fronts=len(self.ops), width=max(i+j for i,j in self.dimensions),
                    pivots=max(i for i,j in self.dimensions), nnz=self.nnz,
                    pivot=float(self.min_pivot), growth=float(self.growth))
