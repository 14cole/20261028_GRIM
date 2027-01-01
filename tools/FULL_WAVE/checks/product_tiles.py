"""Candidate partitions of long BLAS products at fixed cancellation granularity.

Internal experiment with trusted, nonoverlapping, conforming complex arrays.
The public wrapper still performs its normal ABI and argument validation.
"""
from __future__ import annotations

from contextlib import contextmanager,ExitStack
from math import ceil,isqrt
import sys
from unittest.mock import patch

import numpy as np

from fullwave import lowrank,blocked,hierarchy
from fullwave.blocked import _operand,_column_view,_i,blas
from fullwave.topology import check


METHODS = ('balance','slice','shallow','wide','square','update','half','guard','gauss')
WORK = 320_000_000
DEPTH = {'balance':None,'slice':1024,'shallow':384,'wide':4096}


def even(n,limit,base=16):
    """Even tiles when possible. Avoid a very small final BLAS call."""
    if n<=limit:
        return n
    step = limit//base*base or limit
    cap = ceil(n/ceil(n/step))
    return min(step,ceil(cap/base)*base)


def plan(m,n,k,depth):
    """Bound entries visited by each multiply by splitting the reduction too."""
    d = min(k,depth or k)
    limit = WORK//d
    side = max(1,isqrt(limit))
    if m<=n:
        h = even(m,side)
        w = even(n,max(1,limit//h))
    else:
        w = even(n,side)
        h = even(m,max(1,limit//w))
    stride = even(k,max(1,WORK//(h*w)),32)
    assert h*w*stride<=WORK
    return h,w,stride


def tiled(a,b,cancel,*,depth=1024,negative=False,dest=None,mirror=False):
    m,k = a.shape
    assert b.shape[0]==k and min(m,k,b.shape[1])>0
    n = b.shape[1]
    h,w,stride = plan(m,n,k,depth)
    if mirror:
        assert m==n
        h = w = min(h,w,384)
    ab = blas(a.dtype==np.complex64)
    assert a.dtype==b.dtype==ab.dtype
    a,ta,la = _operand(a)
    b,tb,lb = _operand(b)
    c = np.empty((m,n),dtype=a.dtype,order='F') if dest is None else dest
    ld = _column_view(c,ab.dtype,m)
    assert not np.shares_memory(a,c) and not np.shares_memory(b,c)
    alpha = ab.neg if negative else ab.one
    left,right,out = a.ctypes.data,b.ctypes.data,c.ctypes.data
    for col in range(0,n,w):
        cols = min(w,n-col)
        for row in range(0,col+1 if mirror else m,h):
            rows = min(h,m-row)
            x = left+row*a.strides[0]
            y = right+col*b.strides[1]
            z = out+(row+col*ld)*c.itemsize
            for offset in range(0,k,stride):
                check(cancel)
                d = min(stride,k-offset)
                beta = ab.one if offset or dest is not None else ab.zero
                ab._multiply(ta,tb,_i(rows),_i(cols),_i(d),alpha,
                             x+offset*a.strides[1],_i(la),y+offset*b.strides[0],_i(lb),
                             beta,z,_i(ld))
            if mirror and row!=col:
                c[col:col+cols,row:row+rows] = c[row:row+rows,col:col+cols].T
    return c


def three(a,b,cancel,negative=False):
    """Real three-product identity. Include conversion and recombination."""
    m,k = a.shape
    n = b.shape[1]
    h,w,stride = plan(m,n,k,768)
    out = np.zeros((m,n),dtype=a.dtype,order='F')
    for row in range(0,m,h):
        for col in range(0,n,w):
            c = out[row:row+h,col:col+w]
            for offset in range(0,k,stride):
                check(cancel)
                x = a[row:row+h,offset:offset+stride]
                y = b[offset:offset+stride,col:col+w]
                u,v,s,t = (np.asfortranarray(z) for z in (x.real,x.imag,y.real,y.imag))
                p = u@s
                check(cancel)
                q = v@t
                check(cancel)
                r = (u+v)@(s+t)
                c.real += p-q
                c.imag += r-p-q
    if negative:
        out *= -1
    return out


@contextmanager
def alternative(name):
    if name not in METHODS:
        raise ValueError(name)
    state = dict(products=0,updates=0,mirrored=0,rejected=0,max_defect=0.,potential=0)
    mul = blocked.product
    view = blocked.subtract_view
    sub = blocked.subtract_product
    depth = DEPTH.get(name,1024)

    def product(a,b,cancel=None,*,negative=False):
        m,k = a.shape
        n = b.shape[1]
        if (m*n*k<WORK or name=='update' or min(m,n)<32):
            return mul(a,b,cancel,negative=negative)
        state['products'] += 1
        if name=='gauss':
            return three(a,b,cancel,negative)
        frame = sys._getframe(1)
        mirror = (name in ('half','guard') and m==n and not negative and
                  frame.f_code.co_name=='__init__' and
                  isinstance(frame.f_locals.get('self'),lowrank.SymmetricJoin))
        del frame
        result = tiled(a,b,cancel,depth=depth,negative=negative,mirror=mirror)
        if mirror:
            state['mirrored'] += 1
            state['potential'] += m*n*k*4
            if name=='guard':
                rng = np.random.default_rng(m*k+15469)
                test = rng.choice([-1.,1.],(n,6)).astype(a.dtype)
                correct = mul(a,mul(b,test,cancel),cancel)
                error = np.linalg.norm(result@test-correct)/max(float(np.linalg.norm(correct)),1.e-30)
                state['max_defect'] = max(state['max_defect'],float(error))
                if not error<=1.e-5:
                    state['rejected'] += 1
                    return tiled(a,b,cancel,depth=depth)
        return result

    def subtract(base):
        def update(a,b,dest,cancel=None):
            if min(dest.shape)<32 or a.size*b.shape[1]<WORK:
                return base(a,b,dest,cancel)
            state['updates'] += 1
            tiled(a,b,cancel,depth=depth,negative=True,dest=dest)
        return update

    with ExitStack() as stack:
        for module in (lowrank,blocked,hierarchy):
            stack.enter_context(patch.object(module,'product',product))
        if name in ('update','square','guard','half'):
            stack.enter_context(patch.object(blocked,'subtract_view',subtract(view)))
            stack.enter_context(patch.object(blocked,'subtract_product',subtract(sub)))
        yield state
