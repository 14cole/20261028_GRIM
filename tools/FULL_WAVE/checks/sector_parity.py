"""Compression trial using the two-current rotation on paired symmetry sectors.

For C(J,M) = (-M,J) the nonlocal operator has C.T @ Z @ C = -Z.
If C maps one lift to another up to a signed permutation Q, the
weighted reduced matrices satisfy the same identity with Q in
place of C. The term which fails this test is measured on the
full inputs. Exceptional rows are always retained without change.
"""
from dataclasses import dataclass

import numpy as np

from fullwave import axial
from fullwave.hierarchy import Piece
from fullwave.lowrank import approximate, block_norm
from fullwave.topology import check
from .twins import Pairs


def aligned(op,blocks,count,symmetric=True,*,layout=axial._layout):
    """Cut between paired currents. Reorder every physical and reduced map together."""
    n = Pairs(op).n
    raw,_,parts,x,_,_ = layout(op,blocks,count,symmetric)
    lookup = np.full(2*n,-1,int)
    lookup[raw] = np.arange(len(raw))
    e = raw[raw<n]
    if len(e)*2!=len(raw) or (lookup[e+n]<0).any() or not np.array_equal(x[e],x[e+n]):
        raise ValueError('The physical representatives are not in complete current pairs')
    old = lookup[np.column_stack((e,e+n)).ravel()]
    order = np.empty_like(old)
    order[old] = np.arange(len(old))
    cuts = 2*(np.arange(count+1)*len(e)//count)
    linked = []
    assigned = np.full(2*n,-1,int)
    for p in parts:
        idx = np.argsort(order[p.rows],kind='stable')
        rows = order[p.rows[idx]]
        local = np.searchsorted(rows,cuts)
        if np.diff(local).min()<1:
            raise ValueError('A sector has no unknowns in a leaf')
        lifts = []
        for L in p.lifts:
            s = L[:,idx].tocsr()
            active = np.flatnonzero(np.diff(s.indptr))
            val = rows[s.indices]
            earlier = assigned[active]
            if ((earlier!=-1)&(earlier!=val)).any():
                raise ValueError('Inconsistent physical source map')
            assigned[active] = val
            lifts.append(s)
        linked.append(axial.Part(rows,p.which[idx],p.sign[idx],lifts,p.order[idx],local))
    if (assigned<0).any():
        raise ValueError('Incomplete paired sources')
    sources = np.argsort(assigned,kind='stable')
    ends = np.searchsorted(assigned[sources],cuts)
    return raw[old],cuts,linked,x,sources,ends


@dataclass
class Pair:
    left: int
    right: int
    perm: np.ndarray
    sign: np.ndarray

    def interval(self,parts,a,b):
        lo,hi = parts[self.left].cuts[[a,b]]
        start,stop = parts[self.right].cuts[[a,b]]
        idx = self.perm[lo:hi]-start
        if hi-lo!=stop-start or idx.min()<0 or idx.max()>=stop-start:
            raise ValueError('Cut crossed parity partners')
        return idx,self.sign[lo:hi]


def match(parts):
    """Identify complete partner sectors by every signed coefficient in a lift."""
    unused = set(range(len(parts)))
    result = []
    for i,a in enumerate(parts):
        if i not in unused:
            continue
        L = a.lifts[0]
        n = L.shape[0]//2
        row = np.flatnonzero(np.diff(L.indptr))
        col = L.indices
        other = np.where(row<n,row+n,row-n)
        trial = np.where(row<n,L.data,-L.data)
        for j in sorted(unused):
            if len(parts[j].rows)!=L.shape[1]:
                continue
            for P in parts[j].lifts:
                if P.nnz!=L.nnz or (P.indptr[other+1]-P.indptr[other]!=1).any():
                    continue
                mates = P.indices[P.indptr[other]]
                signed = trial*P.data[P.indptr[other]]
                perm = np.full(L.shape[1],-1,int)
                signs = np.zeros(L.shape[1],np.int8)
                perm[col] = mates
                signs[col] = signed
                if ((perm<0).any() or not np.array_equal(mates,perm[col]) or
                        not np.array_equal(signed,signs[col]) or not np.all(abs(signs)==1)
                        or len(np.unique(perm))!=len(perm)):
                    continue
                # For a self-pair use only real involutions without fixed
                # points. A rotation squaring to minus I is a different case.
                if i==j and (not np.array_equal(perm[perm],np.arange(len(perm))) or
                        not np.array_equal(signs[perm],signs) or np.any(perm==np.arange(len(perm)))):
                    continue
                result.append(Pair(i,j,perm,signs))
                unused.discard(i)
                unused.discard(j)
                break
            if i not in unused:
                break
    return result


def retain_rows(error,reference,allowance):
    """Take the smallest set of largest errors leaving a checked norm margin."""
    power = np.einsum('ij,ij->i',error.real,error.real,dtype=float)
    power += np.einsum('ij,ij->i',error.imag,error.imag,dtype=float)
    order = np.argsort(power,kind='stable')
    energy = np.cumsum(power[order])
    keep = int(np.searchsorted(energy,(reference*allowance)**2,side='right'))
    select = np.zeros(len(error),bool)
    select[order[:keep]] = True
    return np.flatnonzero(select),np.flatnonzero(~select),float(energy[keep-1]**.5 if keep else 0.)


def _piece(a,active,dense,q,v):
    """Embed a reduced orthogonal basis and unit vectors on the remaining rows."""
    m,n = a.shape
    # Exact rows first. Do not allow single-pass inverse truncation to
    # remove them preferentially as a low-energy tail.
    k = len(dense)
    u = np.zeros((m,k+len(v)),a.dtype,order='F')
    u[dense,np.arange(k)] = 1.
    u[active,k:] = q
    w = np.empty((k+len(v),n),a.dtype)
    w[:k] = a[dense]
    w[k:] = v
    return Piece(u,w)


def opposite(a,b,rows,cols,tol,limit,batch,cancel,info):
    """Share one range between opposite sectors. No interpolation or row sampling."""
    check(cancel)
    r,s = rows
    c,t = cols
    scale = min(block_norm(a),block_norm(b))
    if not scale>0:
        return None
    delta = b[np.ix_(r,c)]
    delta *= s[:,None]
    delta *= t
    delta += a
    use,hold,defect = retain_rows(delta,scale,tol*.19)
    info.update(retained=len(hold),defect=defect/scale)
    del delta
    available = limit-len(hold)
    if available<32 or not len(use):
        return None
    source = a[use]
    size = block_norm(source)
    target = min(.5*tol,(.96*tol*scale-defect)/max(size,1.e-100))
    # For complete partners the ordinary tolerance can be used.
    if defect<=.02*tol*scale:
        target = min(tol*.96,tol*.96*scale/max(size,1.e-100))
    first = approximate(source,target,available,cancel,min(batch,available),consume=True)
    if first is None:
        return None
    q,v,err = first
    bound = (defect+size*err)/scale
    if not bound<=tol:
        return None
    w = np.empty_like(v)
    w[:,c] = -v*t
    info.update(bound=bound,main_width=len(v))
    return (_piece(a,use,hold,q,v),_piece(b,r[use],r[hold],q*s[use,None],w))


def halve(pair):
    p,s = pair
    i = np.flatnonzero(np.arange(len(p))<p)
    if len(i)*2!=len(p) or not np.array_equal(p[p[i]],i) or not np.array_equal(s[p],s):
        raise ValueError('A self-pair must be a real signed involution')
    return i,p[i],s[i]


def repeated(a,rows,cols,tol,limit,batch,cancel,info):
    """Transform one self-paired sector into two rectangular off-diagonal terms."""
    check(cancel)
    i,j,s = halve(rows)
    x,y,t = halve(cols)
    size = block_norm(a)
    if not size>0:
        return None
    # In coordinates with the signs absorbed, exchanging both row
    # and column partners negates the nonlocal kernel.
    aa = a[np.ix_(i,x)]
    ab = a[np.ix_(i,y)]*t
    ba = a[np.ix_(j,x)]*s[:,None]
    bb = a[np.ix_(j,y)]*s[:,None]
    bb *= t
    error = np.hstack([aa+bb,ab+ba])
    # The diagonal parity blocks have combined norm ||error|| / sqrt(2).
    use,hold,defect = retain_rows(error,size*2.**.5,tol*.25)
    defect /= 2.**.5
    del error
    info.update(retained=2*len(hold),defect=defect/size)
    available = limit-2*len(hold)
    if available<64 or not len(use):
        return None
    aa -= bb
    ab -= ba
    del bb,ba
    aa *= .5
    ab *= .5
    basis = []
    for sign in [1,-1]:
        check(cancel)
        b = aa[use]+sign*ab[use]
        power = block_norm(b)
        cap = available if basis else (available*2)//3
        if cap<16:
            return None
        r = approximate(b,tol*.92,cap,cancel,min(batch,cap),consume=True)
        if r is None:
            return None
        u,v,err = r
        basis.append((u,v,sign))
        available -= len(v)
        defect = np.hypot(defect,power*err)
    del aa,ab
    if not defect<=size*tol:
        return None
    rank = sum(len(v) for u,v,sign in basis)
    info.update(bound=float(defect/size),main_width=rank,split=[len(v) for u,v,sign in basis])
    u = np.empty((len(use)*2,rank),a.dtype)
    v = np.empty((rank,a.shape[1]),a.dtype)
    alpha = a.real.dtype.type(.5**.5)
    lo = 0
    for left,right,sign in basis:
        check(cancel)
        sl = slice(lo,lo+len(right))
        u[:len(use),sl] = alpha*left
        u[len(use):,sl] = -sign*s[use,None]*u[:len(use),sl]
        v[sl,x] = alpha*right
        v[sl,y] = sign*t*alpha*right
        lo += len(right)
    return (_piece(a,np.r_[i[use],j[use]],np.r_[i[hold],j[hold]],u,v),)
