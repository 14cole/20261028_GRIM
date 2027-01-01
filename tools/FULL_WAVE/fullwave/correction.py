"""Retain the assembled operator, relax the factors, then correct the currents.

The residual operator is the complete strip representation just before factorization.
No self or near terms are removed in the residual. Its independent check against
the directly integrated projection lives in Hierarchy.solve.
"""
from __future__ import annotations

from copy import copy
from dataclasses import replace
from time import perf_counter
import numpy as np

from .blocked import product
from .disk import Packed,Stored
from .hierarchy import Piece,_array,_memory,_release
from .topology import check


def prefix_available(a,axis):
    """A cut is contiguous along the leading physical dimension only."""
    return type(a) in (Stored,Packed) and int(a.transpose)==axis


class Borrowed(Stored):
    """A disposable read of an array retained by the accurate operator.

    A load gives the factorizer its own writable buffer. In particular,
    neither partial pivoting nor a dense fallback may overwrite a diagonal
    needed in the residual. An encoded scratch object remains independently
    owned by the original strip through the last right side.
    """
    def __init__(self,a,axis=0,keep=None):
        self.original = a
        self.dtype = a.dtype
        self.axis = axis
        self.shape = a.shape
        if keep is not None:
            if not 0<keep<=a.shape[axis]:
                raise ValueError("Invalid inverse strip width")
            shape = list(self.shape)
            shape[axis] = keep
            self.shape = tuple(shape)
        self.nbytes = self.shape[0]*self.shape[1]*self.dtype.itemsize

    def read(self):
        if self.original is None:
            raise ValueError("Repeated read of a discarded preconditioner strip")
        if self.shape!=self.original.shape and prefix_available(self.original,self.axis):
            return self.original.read(self.shape[self.axis])
        a = _array(self.original)
        if isinstance(self.original,Stored) and self.shape==a.shape:
            return a
        return a[:self.shape[0],:self.shape[1]].copy(order='K')

    def release(self):
        if self.original is None:
            raise ValueError("Preconditioner strip discarded twice")
        self.original = None


def row_cut(v,tol,cancel):
    """Test only the row energy of the right factor. Always keep one row.

    This is a cost decision for the approximate inverse. It is never used
    to estimate current accuracy or truncate an operator product.
    """
    energy = np.zeros(len(v),float)
    step = max(1,4_194_304//v.shape[1])
    for lo in range(0,len(v),step):
        check(cancel)
        sl = slice(lo,lo+step)
        u = v[sl]
        energy[sl] = np.einsum('ij,ij->i',u.real,u.real,dtype=float)
        energy[sl] += np.einsum('ij,ij->i',u.imag,u.imag,dtype=float)
    tail = np.cumsum(energy[::-1])
    drop = min(len(v)-1,int(np.searchsorted(tail,tail[-1]*(.5*tol)**2)))
    return len(v)-drop


def borrow(node,cfg,log):
    """Build a shallow tree of private readers, with no matrix duplication."""
    reserve = 0
    def owner(a,axis=0,n=None):
        nonlocal reserve
        if (isinstance(a,Stored) and n is not None and n<a.shape[axis] and
                not prefix_available(a,axis)):
            # Loading the full on-disk strip can temporarily overlap a
            # shortened copy. Only one such reader is active at a time.
            reserve = max(reserve,a.nbytes)
        return Borrowed(a,axis,n)

    def strip(p):
        check(cfg.cancel)
        if p.q is None:
            return Piece(None,owner(p.v))
        if p.width_hint is not None and p.width_hint[0]==cfg.tolerance:
            n = p.width_hint[1]
        else:
            cfg.budget.need((p.v.nbytes if isinstance(p.v,Stored) else 0)+32*len(p.v))
            n = row_cut(_array(p.v),cfg.tolerance,cfg.cancel)
        log['original_width'] += len(p.v)
        log['retained_width'] += n
        return Piece(owner(p.q,1,n),owner(p.v,0,n))

    def build(root):
        check(cfg.cancel)
        dest = copy(root)
        dest.upper = [strip(p) for p in root.upper]
        dest.lower = [strip(p) for p in root.lower]
        if root.children is None:
            dest.diag = owner(root.diag)
        else:
            dest.children = tuple(build(c) for c in root.children)
        return dest
    result = build(node)
    return result,reserve


def nodes(root):
    yield root
    if root.children is not None:
        for child in root.children:
            yield from nodes(child)


def transfer(root):
    """Largest simultaneous original array load outside the factor store."""
    size = 0
    for node in nodes(root):
        if isinstance(node.diag,Stored):
            size = max(size,node.diag.nbytes)
        for p in (*node.upper,*node.lower):
            size = max(size,p.bytes-p.ram)
    return size


def discard(root,budget):
    """The factorizer owned only readers. Now release the original tree."""
    for node in nodes(root):
        if node.diag is not None:
            budget.add(-_memory(node.diag))
            _release(node.diag)
            node.diag = None
        for pieces in (node.upper,node.lower):
            for p in pieces:
                budget.add(-p.ram)
                p.discard()
            pieces.clear()


def action(root,x,cfg,cancel):
    """Apply all original rows. The lower corner can be a plain transpose."""
    x = np.asfortranarray(x,dtype=cfg.dtype)
    y = np.zeros_like(x)
    for node in nodes(root):
        check(cancel)
        if node.children is None:
            a = slice(node.lo,node.hi)
            y[a] += product(_array(node.diag),x[a],cancel)
            continue
        for start,col,parts in ((node.lo,slice(node.mid,node.hi),node.upper),
                                (node.mid,slice(node.lo,node.mid),node.lower)):
            for p in parts:
                check(cancel)
                row = slice(start,start+p.n)
                start += p.n
                v = _array(p.v)
                q = _array(p.q)
                if q is None:
                    y[row] += product(v,x[col],cancel)
                    if cfg.symmetric:
                        y[col] += product(v.T,x[row],cancel)
                else:
                    y[row] += product(q,product(v,x[col],cancel),cancel)
                    if cfg.symmetric:
                        y[col] += product(v.T,product(q.T,x[row],cancel),cancel)
                del q,v
    return y


def retain(inverse,cap,cancel):
    """Decode retained operator blocks once, after claiming wave group space.

    Leave room for the transfer and largest work panel of the original
    correction step. This avoids evicting factors just to fill a cache.
    Releasing the file extents can free space for subsequent wave panels.
    """
    start = perf_counter()
    guard = inverse.cfg.budget
    work = inverse.transfer+128*inverse.n*64
    room = int(min(cap,max(0,guard.room-work)))
    info = dict(size=inverse.n,cap_bytes=cap,allowance=room,decoded_bytes=0,arrays=0)
    candidates = []
    for node in nodes(inverse.root):
        check(cancel)
        if isinstance(node.diag,Stored):
            candidates.append((0,len(candidates),node,'diag'))
        for piece in (*node.upper,*node.lower):
            for key in ('q','v'):
                block = getattr(piece,key)
                if isinstance(block,Stored):
                    candidates.append((1 if isinstance(block,Packed) else 2,block.nbytes,piece,key))
    # First the diagonal triangles, then tightly packed arrays. Break
    # ties in favor of smaller transfers to save more individual reads.
    candidates.sort(key=lambda p:p[:2])
    for _,_,obj,key in candidates:
        check(cancel)
        block = getattr(obj,key)
        if block.nbytes>room:
            continue
        guard.add(block.nbytes)
        try:
            data = block.read()
        except BaseException:
            guard.add(-block.nbytes)
            raise
        setattr(obj,key,data)
        block.release()
        info['decoded_bytes'] += data.nbytes
        info['arrays'] += 1
        room -= data.nbytes
    inverse.transfer = transfer(inverse.root)
    info.update(seconds=perf_counter()-start,remaining_transfer=inverse.transfer)
    return info


class Inverse:
    """Act on the actual incident columns, including all polarization pairs."""
    def __init__(self,factor,root,cfg,stats,log):
        self.factor,self.root,self.cfg,self.stats = factor,root,cfg,stats
        self.n,self.bytes = factor.n,factor.bytes
        self.pivot,self.largest_rank = factor.pivot,factor.largest_rank
        self.transfer = transfer(root)
        self.log = log
        self.cache_bytes = 0

    def release_matrix(self):
        if self.root is None:
            raise ValueError("Repeated release of a checked inverse")
        discard(self.root,self.cfg.budget)
        self.root = None

    def solve(self,b,cancel=None):
        if self.root is None:
            raise ValueError("The residual operator has been released")
        if self.cache_bytes:
            record = retain(self,self.cache_bytes,cancel)
            self.log.setdefault('operator_cache',[]).append(record)
            self.cache_bytes = 0
        # Charge the simultaneous solution, defect, temporary matrix
        # products and any larger pair of physical scratch arrays. The
        # usual wave and factor workspaces remain reserved by the caller.
        self.cfg.budget.need(self.transfer+b.size*64)
        ref = np.maximum(np.linalg.norm(b,axis=0),1.e-100)
        x = np.zeros(b.shape,dtype=complex,order='F')
        residual = b
        log = self.log
        tol = log['residual_target']
        for step in range(5):
            check(cancel)
            tic = perf_counter()
            x += self.factor.solve(residual,cancel)
            log['inverse_s'] += perf_counter()-tic
            tic = perf_counter()
            residual = b-action(self.root,x,self.cfg,cancel)
            error = float(np.max(np.linalg.norm(residual,axis=0)/ref))
            log['action_s'] += perf_counter()-tic
            log['products'] += 1
            if not np.isfinite(error):
                break
            if not step:
                log['initial_maximum'] = max(log['initial_maximum'],error)
            if error<=tol:
                self.stats.corrections += step
                log['final_maximum'] = max(log['final_maximum'],error)
                log['max_corrections'] = max(log['max_corrections'],step)
                log['columns'] += b.shape[1]
                log['corrected_columns'] += step*b.shape[1]
                return x
        raise ValueError(f"Iterative refinement of the approximate inverse failed "
                         f"(relative residual {error:.3g}, target {tol:.3g}). "
                         "Omit factor_tolerance or use a more accurate factor")


def prepare(h,stats,cancel,tolerance,normal):
    """Construct a disposable coarse tree while retaining accurate strips."""
    start = perf_counter()
    cfg = h.cfg
    budget = cfg.budget
    if not hasattr(budget,'defect'):
        budget.defect = dict(factor_tolerance=tolerance,residual_target=max(2.e-6,.08*cfg.tolerance),
                             setup_s=0.,original_width=0,retained_width=0,largest_read=0,
                             max_corrections=0,products=0,corrected_columns=0,columns=0,
                             initial_maximum=0.,final_maximum=0.,inverse_s=0.,action_s=0.,
                             merge_remainder=0.)
    log = budget.defect
    work = copy(h)
    work.cfg = replace(cfg,tolerance=tolerance)
    work.root,extra = borrow(h.root,work.cfg,log)
    log['largest_read'] = max(log['largest_read'],extra)
    elapsed = perf_counter()-start
    log['setup_s'] += elapsed
    stats.seconds['factor'] = stats.seconds.get('factor',0.)+elapsed
    budget.add(extra)
    original = budget.remainder
    budget.remainder = 0.
    try:
        f = normal(work,stats,cancel)
        log['merge_remainder'] = max(log['merge_remainder'],budget.remainder)
    finally:
        budget.remainder = original
        budget.add(-extra)
    return Inverse(f,h.root,cfg,stats,log)
