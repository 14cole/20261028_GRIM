"""Test geometric isometries before remeshing a fundamental sector."""
from dataclasses import dataclass
from itertools import product

import numpy as np

from .native import project
from .topology import Mesh, check, norm, index, _split_polygon
from .remesh import remesh


@dataclass
class Symmetry:
    center: np.ndarray
    axes: tuple = ()
    swap: tuple = ()
    error: float = 0.

    @property
    def order(self):
        return (1<<len(self.axes))*(2 if self.swap else 1)

    def transforms(self):
        for parity in product((1, -1), repeat=len(self.axes)):
            r = np.eye(3)
            for i, sign in zip(self.axes, parity):
                r[i, i] = sign
            yield r
            if self.swap:
                a, b = self.swap
                other = r.copy()
                other[[a, b]] = r[[b, a]]
                yield other

    def planes(self):
        basis = np.eye(3)
        for i in self.axes:
            if not self.swap or i!=self.swap[0]:
                yield basis[i]
        if self.swap:
            a, b = self.swap
            yield (basis[a]-basis[b])/np.sqrt(2.)


def detect(mesh, *, cancel=None):
    """Check each block separately, including the diagonals of CAD quads."""
    center = (mesh.points.min(0)+mesh.points.max(0))/2
    t = mesh.triangles-center
    tol = mesh.size*1.e-8
    def error(op):
        # A face fixed pointwise on a cutting plane (a flat sheet or a
        # material wall) would be replicated twice. Keep the other planes.
        if np.any(np.max(abs(t@op.T-t), axis=(1,2))<=mesh.size*4.e-10):
            return np.inf
        worst = 0.
        for b in np.unique(mesh.block):
            check(cancel)
            original = t[mesh.block==b]
            moved = original @ op.T
            if np.max(abs(original.min((0, 1))-moved.min((0, 1))))>tol:
                return np.inf
            points = np.vstack([moved[:, 0], moved[:, 1], moved[:, 2], moved.mean(1),
                                ((moved+np.roll(moved, 1, 1))/2).reshape(-1, 3)])
            for start in range(0, len(points), 32768):
                check(cancel)
                x = points[start:start+32768]
                d = norm(project(original, x)[0]-x).max()
                if d>tol:
                    return np.inf
                worst = max(worst, float(d))
        return worst
    axes = []
    worst = 0.
    for i in range(3):
        reflection = np.eye(3)
        reflection[i, i] = -1.
        d = error(reflection)
        if d<=tol:
            axes.append(i)
            worst = max(worst, d)
    swap = ()
    for i in axes:
        for j in axes:
            if j<=i:
                continue
            exchange = np.eye(3)
            exchange[[i, j]] = exchange[[j, i]]
            d = error(exchange)
            if d<=tol:
                return Symmetry(center, tuple(axes), (i, j), max(worst, d))
    return Symmetry(center, tuple(axes), swap, worst)


def sector(mesh, symmetry):
    t = mesh.triangles-symmetry.center
    labels = mesh.block
    tol = mesh.size*2.e-10
    for direction in symmetry.planes():
        d = t@direction
        snap = abs(d)<=tol
        t[snap] -= d[snap, None]*direction
        d[snap] = 0.
        if np.any((d==0.).all(1)):
            raise ValueError("A symmetry plane contains a face")
        keep = (d>=0.).all(1)
        cut = (d.min(1)<0.) & (d.max(1)>0.)
        extra, tag = [], []
        for tri, b in zip(t[cut], labels[cut]):
            poly = _split_polygon(tri, np.zeros(3), direction, tol)[1]
            for j in range(1, len(poly)-1):
                extra.append(poly[[0, j, j+1]])
                tag.append(b)
        t = np.concatenate([t[keep], np.asarray(extra).reshape(-1, 3, 3)])
        labels = np.r_[labels[keep], np.array(tag, dtype=int)]
    return index(t, labels, weld=tol)


def replicate(piece, symmetry, tol):
    copies = []
    for op in symmetry.transforms():
        t = piece.triangles @ op.T
        if np.linalg.det(op)<0:
            t = t[:, ::-1]
        copies.append(t)
    return index(np.concatenate(copies)+symmetry.center, np.tile(piece.block, len(copies)), weld=tol)


def symmetric_mesh(original, symmetry, h, *,clearance=None,**kwargs):
    if symmetry.order==1:
        return remesh(original,h,refinement=None if clearance is None else clearance.sizes_at,
                      pinned=None if clearance is None else clearance.pins,**kwargs)
    part = sector(original, symmetry)
    sizing = None if clearance is None else lambda p: clearance.sizes_at(p+symmetry.center)
    pinned = None if clearance is None else clearance.pins-symmetry.center
    refined = remesh(part,h,refinement=sizing,pinned=pinned,**kwargs)
    m = replicate(refined, symmetry, original.size*5.e-10)
    m.notes = original.notes+[
        f"Meshed one of {symmetry.order} sectors. Maximum sampled symmetry mismatch {symmetry.error:.3g} m"]
    return m


@dataclass
class Sector:
    """A signed lift Q from independent coefficients to full currents.

    rows are the representatives where Q restricts to the identity.
    An optional second lift is carried by the same factorization.
    """
    rows: np.ndarray
    lifts: tuple
    multiplicity: np.ndarray


def _edge_action(mesh, symmetry, op, edges, direction, tree):
    distance, image = tree.query((mesh.points-symmetry.center)@op.T+symmetry.center)
    if distance.max()>mesh.size*1.e-9 or len(np.unique(image))!=len(image):
        raise ValueError("Refined mesh lacks a one-to-one symmetry")
    endpoints = np.sort(image[edges], axis=1)
    base = np.int64(len(mesh.points))
    keys = edges[:, 0]*base+edges[:, 1]
    idx = np.searchsorted(keys, endpoints[:, 0]*base+endpoints[:, 1])
    if idx.max()>=len(edges) or not np.array_equal(edges[idx], endpoints):
        raise ValueError("Symmetry does not preserve adjacency")
    d = direction @ op.T
    sign = np.sign(np.sum(d*direction[idx], 1))
    if not (sign!=0).all() or norm(d-sign[:, None]*direction[idx]).max()>mesh.size*1.e-8:
        raise ValueError("Symmetry changes the support of a current")
    return idx, sign


def _character(actions, code, n):
    from scipy.sparse import csr_matrix
    # Compose signed permutations, adjoining each reflection after its
    # subgroup. For an exchange, use only characters agreeing on both axes.
    images, signs = [np.arange(n)], [np.ones(n)]
    for (idx, sign), chi in zip(actions, code):
        signs += [v*sign[i]*chi for i, v in zip(images, signs)]
        images += [idx[i] for i in images]
    first = np.amin(images, 0)
    weight = np.zeros(n)
    for i, s in zip(images, signs):
        weight += np.where(i==first, s, 0.)
    present = np.nonzero(weight)[0]
    if not len(present):
        return None
    rows, cols, counts = np.unique(first[present], return_inverse=True, return_counts=True)
    lift = csr_matrix((np.sign(weight[present]), (present, cols.ravel())), shape=(n, len(rows)))
    return Sector(rows, (lift,), counts)


def sectors(mesh, symmetry, a, edges, magnetic_edges=None):
    """Real one-dimensional parities and repeated two-dimensional D4 blocks."""
    from scipy.sparse import eye
    from scipy.spatial import cKDTree
    nj = a.shape[1]
    n = nj if magnetic_edges is None else nj+len(magnetic_edges)
    if symmetry.order==1:
        return [Sector(np.arange(n), (eye(n, format='csr'),), np.ones(n))]
    if len(np.unique(edges, axis=0))!=len(edges):
        raise ValueError("Junction current basis requires the unsplit system")
    direction = a.T @ np.repeat(mesh.triangles.mean(1), 3, axis=0)
    tree = cKDTree(mesh.points)
    def action(r):
        idx, sign = _edge_action(mesh, symmetry, r, edges, direction, tree)
        if magnetic_edges is None:
            return idx, sign
        # Magnetic current is axial under an improper orthogonal map.
        lookup = np.full(nj, -1)
        lookup[magnetic_edges] = np.arange(len(magnetic_edges))
        mi = lookup[idx[magnetic_edges]]
        if np.any(mi<0):
            raise ValueError("The symmetry changes an impedance boundary")
        return (np.r_[idx, nj+mi], np.r_[sign, np.linalg.det(r)*sign[magnetic_edges]])
    return _decompose(symmetry, action, n)


class IncompatibleBasis(ValueError):
    """An isometry mixes columns instead of permuting them up to sign."""


def flux_sectors(mesh, symmetry, maps,load=None):
    """Signed reflections of full half-function maps, including junctions.

    Each map is paired with its axial flag. Test an entire column at once.
    This handles multiple independent currents per geometric edge, current
    cycles at three- or four-medium contacts, and open zero-flux rims.
    """
    if symmetry.order==1:
        return sectors(mesh, symmetry, maps[0][0], None)
    return _decompose(symmetry,flux_action(mesh,symmetry,maps,load),maps[0][0].shape[1])


def verify_load(load,permutation,sign):
    """Require P.T L P = L for the full sparse material operator.

    The wave operator follows from the geometry and signed incidence
    maps. For a spatial law the same implication need not hold for L.
    Scale the roundoff test by both local row magnitudes so a very
    high impedance elsewhere cannot hide a mismatch.
    """
    if load is None or not load.nnz:
        return
    moved = load[permutation][:,permutation].tocoo()
    moved.data *= sign[moved.row]*sign[moved.col]
    delta = (moved.tocsr()-load).tocoo()
    if not delta.nnz:
        return
    sizes = np.asarray(abs(load).max(axis=1).toarray()).ravel()
    tolerance = 5.e-14+2.e-11*np.sqrt(sizes[delta.row]*sizes[delta.col])
    if np.any(abs(delta.data)>tolerance):
        raise IncompatibleBasis("Symmetry changes the integrated surface impedance")


def flux_action(mesh,symmetry,maps,load=None):
    """Find the signed action of an isometry on every supplied flux map."""
    from scipy.sparse import vstack
    from scipy.spatial import cKDTree
    size = mesh.faces.size
    tree = cKDTree(mesh.points)
    centers = mesh.triangles.mean(1)
    tri_index = cKDTree(centers)
    matrix = vstack([a for a,axial in maps],format='csr')
    n = matrix.shape[1]
    sq = np.asarray(matrix.multiply(matrix).sum(0)).ravel()
    def action(r):
        dist, vertex = tree.query((mesh.points-symmetry.center)@r.T+symmetry.center)
        _, target = tri_index.query((centers-symmetry.center)@r.T+symmetry.center)
        if (dist.max()>mesh.size*1.e-9 or len(np.unique(vertex))!=len(vertex) or
                len(np.unique(target))!=len(target) or not np.array_equal(mesh.block[target],mesh.block)):
            raise IncompatibleBasis("Symmetry changes a labeled triangle")
        match = vertex[mesh.faces][:,:,None]==mesh.faces[target][:,None,:]
        if not np.all(match.sum(2)==1):
            raise IncompatibleBasis("Symmetry changes face adjacency")
        half = (3*target[:,None]+match.argmax(2)).ravel()
        take = np.concatenate([half+i*size for i in range(len(maps))])
        # Restrict transformed basis functions back to the source location.
        parity = np.repeat([round(np.linalg.det(r)) if axial else 1 for _,axial in maps],size)
        transformed = matrix[take].multiply(parity[:,None])
        dot = (matrix.T@transformed).tocoo()
        # These are integral maps. Equality in Cauchy-Schwarz and equal
        # norms establish exact signed correspondence of every half.
        good = (abs(dot.data)==sq[dot.row]) & (sq[dot.row]==sq[dot.col])
        src, dst = dot.row[good], dot.col[good]
        if len(src)!=n or len(np.unique(src))!=n or len(np.unique(dst))!=n:
            raise IncompatibleBasis("The symmetry mixes junction basis functions")
        order = np.argsort(src)
        perm,sign = dst[order],np.sign(dot.data[good][order])
        verify_load(load,perm,sign)
        return perm,sign
    return action


def _decompose(symmetry,action,n):
    from scipy.sparse import csr_matrix
    actions = []
    for i in symmetry.axes:
        r = np.eye(3)
        r[i, i] = -1
        actions.append(action(r))
    if symmetry.swap:
        i, j = symmetry.swap
        left, right = symmetry.axes.index(i), symmetry.axes.index(j)
        swap = np.eye(3)
        swap[[i, j]] = swap[[j, i]]
        exchange = action(swap)
        perm = csr_matrix((exchange[1], (exchange[0], np.arange(n))), shape=(n, n))
    result = []
    for code in product((1, -1), repeat=len(actions)):
        if symmetry.swap and code[left]==code[right]:
            for sign in (-1, 1):
                part = _character(actions+[exchange], code+(sign,), n)
                if part:
                    result.append(part)
        elif symmetry.swap:
            if code[left]<0:
                continue
            part = _character(actions, code, n)
            if part:
                part.lifts = (part.lifts[0], (perm@part.lifts[0]).tocsr())
                result.append(part)
        else:
            part = _character(actions, code, n)
            if part:
                result.append(part)
    if sum(len(q.rows)*len(q.lifts) for q in result)!=n:
        raise ValueError("Incomplete symmetry decomposition")
    return result


def fold_looks(s, k, r, pol):
    """Fold directions into the fundamental domain. Retain the full Jones basis."""
    x, e = r.copy(), pol.copy()
    for axis in s.axes:
        flip = x[:, axis]<0
        x[flip, axis] *= -1
        e[flip, :, axis] *= -1
    if s.swap:
        a, b = s.swap
        swap = x[:, a]<x[:, b]
        x[swap, a], x[swap, b] = x[swap, b], x[swap, a]
        e[swap, :, a], e[swap, :, b] = e[swap, :, b], e[swap, :, a]
    _, take, inv = np.unique(np.round(x, 13), axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    turn = e@e[take[inv]].transpose(0, 2, 1)
    phase = np.exp(2j*k*((r-x[take[inv]])@s.center))
    def unfold(f):
        return (turn@f[inv]@turn.transpose(0, 2, 1))*phase[:, None, None]
    return x[take], e[take], unfold
