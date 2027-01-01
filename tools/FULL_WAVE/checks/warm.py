"""Cache retained strips once there is a known substitution workspace.

The benchmark frees exact file extents once their decoded arrays have been
charged to RAM. The optional stack shares a single allocation among right
factors of adjacent row strips. It never changes a numerical rank.
"""
from contextlib import contextmanager
from time import perf_counter
from unittest.mock import patch
import numpy as np

from fullwave import correction
from fullwave.blocked import product
from fullwave.disk import Stored,Triangle,Packed
from fullwave.hierarchy import _array
from fullwave.topology import check


def arrays(root):
    for node in correction.nodes(root):
        if isinstance(node.diag,Stored):
            yield node,'diag'
        for p in (*node.upper,*node.lower):
            for key in ('q','v'):
                if isinstance(getattr(p,key),Stored):
                    yield p,key


def reserve(inverse,cap,stack,cancel=None):
    """Reserve the largest remaining transfer and the full 128-column work panel."""
    if inverse.root is None:
        raise ValueError('An inverse cannot recover a released operator')
    if getattr(inverse,'retained',None) is not None:
        raise ValueError('Duplicate substitution cache request')
    cfg = inverse.cfg
    guard = cfg.budget
    backup = inverse.transfer+128*inverse.n*64
    room = int(min(cap,max(0,guard.room-backup)))
    info = dict(size=inverse.n,cap=int(cap),allowance=room,decoded=0,arrays=0,stacks=0,
                groups=0,diagonal=0,packed=0,elapsed=0.)
    tic = perf_counter()

    def retain(obj,key):
        nonlocal room
        check(cancel)
        a = getattr(obj,key)
        if not isinstance(a,Stored) or a.nbytes>room:
            return
        guard.add(a.nbytes)
        try:
            values = a.read()
        except BaseException:
            guard.add(-a.nbytes)
            raise
        setattr(obj,key,values)
        a.release()
        room -= values.nbytes
        info['arrays'] += 1
        info['decoded'] += values.nbytes
        info['diagonal'] += values.nbytes if isinstance(a,Triangle) else 0
        info['packed'] += values.nbytes if isinstance(a,Packed) else 0

    # Triangular leaves require reconstruction. Pay that cost once.
    blocks = list(arrays(inverse.root))
    for obj,key in blocks:
        if key=='diag':
            retain(obj,key)
    if stack:
        for node in correction.nodes(inverse.root):
            if node.children is None:
                continue
            node.tablets = {}
            for parts in (node.upper,node.lower):
                if len(parts)<2 or not all(isinstance(p.v,Stored) for p in parts):
                    continue
                size = sum(p.v.nbytes for p in parts)
                if size>room:
                    continue
                # One temporary reader at a time, covered by backup.
                check(cancel)
                guard.add(size)
                try:
                    w = sum(len(p.v) for p in parts)
                    v = np.empty((w,parts[0].v.shape[1]),cfg.dtype,order='C')
                    spans = []
                    pos = 0
                    for p in parts:
                        check(cancel)
                        rows = slice(pos,pos+len(p.v))
                        spans.append(rows)
                        v[rows] = p.v.read()
                        pos += len(p.v)
                except BaseException:
                    guard.add(-size)
                    raise
                for p,rows in zip(parts,spans,strict=True):
                    a = p.v
                    a.release()
                    p.v = v[rows]
                    info['arrays'] += 1
                    info['packed'] += a.nbytes if isinstance(a,Packed) else 0
                room -= size
                info['decoded'] += size
                info['stacks'] += size
                info['groups'] += 1
                node.tablets[id(parts)] = v
                del v
    # Prefer arrays with decode work, then small pieces to reduce seeks.
    def order(item):
        a = getattr(*item)
        return not isinstance(a,Packed),a.nbytes
    for obj,key in sorted(blocks,key=order):
        retain(obj,key)
    inverse.transfer = correction.transfer(inverse.root)
    info['elapsed'] = perf_counter()-tic
    info['transfer'] = inverse.transfer
    inverse.retained = info
    return info


def action(root,x,cfg,cancel):
    """Use a single V and V.T multiplication per eligible piece list."""
    x = np.asfortranarray(x,dtype=cfg.dtype)
    y = np.zeros_like(x)
    for node in correction.nodes(root):
        check(cancel)
        if node.children is None:
            row = slice(node.lo,node.hi)
            y[row] += product(_array(node.diag),x[row],cancel)
            continue
        for start,col,parts in ((node.lo,slice(node.mid,node.hi),node.upper),
                                (node.mid,slice(node.lo,node.mid),node.lower)):
            stack = getattr(node,'tablets',{}).get(id(parts))
            if stack is not None:
                src = product(stack,x[col],cancel)
                if cfg.symmetric:
                    other = np.empty_like(src)
            pos = 0
            for p in parts:
                check(cancel)
                row = slice(start,start+p.n)
                start += p.n
                q = _array(p.q)
                if stack is None:
                    v = _array(p.v)
                    part = product(v,x[col],cancel)
                else:
                    rows = slice(pos,pos+len(p.v))
                    pos += len(p.v)
                    part = src[rows]
                y[row] += product(q,part,cancel) if q is not None else part
                if cfg.symmetric:
                    z = x[row] if q is None else product(q.T,x[row],cancel)
                    if stack is None:
                        y[col] += product(v.T,z,cancel)
                    else:
                        other[rows] = z
                    del z
                del q,part
                if stack is None:
                    del v
            if stack is not None:
                del src
                if cfg.symmetric:
                    y[col] += product(stack.T,other,cancel)
                    del other
    return y


@contextmanager
def active(log,amount,stack=False):
    ordinary = correction.Inverse.solve
    def solve(self,b,cancel=None):
        if not hasattr(self,'retained'):
            log.append(reserve(self,amount,stack,cancel))
        return ordinary(self,b,cancel)
    with patch.object(correction.Inverse,'solve',solve),patch.object(
            correction,'action',action if stack else correction.action):
        yield
