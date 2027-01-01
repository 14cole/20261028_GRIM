"""Rank selection for the disposable inverse, never for residuals or physical currents."""
from argparse import ArgumentParser
from copy import copy
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

import numpy as np
from scipy.linalg import blas, eigh

from fullwave import correction
from fullwave.hierarchy import _array, Piece
from fullwave.topology import check
from . import warm_trial


METHODS = ('prefix','order','full','leading','quarter','sample')


def power(v):
    x = np.einsum('ij,ij->i',v.real,v.real,dtype=float)
    return x+np.einsum('ij,ij->i',v.imag,v.imag,dtype=float)


def trim(energy,bound):
    drop = int(np.searchsorted(np.cumsum(energy[::-1]),bound))
    return max(1,len(energy)-drop)


def gram(v,cancel):
    """Form the Hermitian product in double precision over bounded panels."""
    k,n = v.shape
    z = np.zeros((k,k),complex,order='F')
    step = max(1,min(4096,128_000_000//(k*k)))
    for j in range(0,n,step):
        check(cancel)
        vj = np.array(v[:,j:j+step],complex,order='F')
        z = blas.zherk(1.,vj,lower=1,c=z,beta=1.,overwrite_c=True)
    check(cancel)
    d,w = eigh(z,overwrite_a=True,check_finite=False,driver='evd')
    return np.maximum(0.,d[::-1]),w[:,::-1]


def shorter(q,v,tol,method,cancel=None):
    """Control the discarded Frobenius norm in coefficient coordinates.

    The left factor may be nonorthogonal across batches. The only physical
    acceptance decision is made with the complete retained operators.
    """
    check(cancel)
    energy = power(v)
    total = energy.sum()
    bound = total*(.5*tol)**2
    prefix = trim(energy,bound)
    if method=='prefix' or not total>0:
        return q[:,:prefix],v[:prefix],prefix
    if method=='order':
        i = np.argsort(-energy,kind='stable')
        k = trim(energy[i],bound)
        return q[:,i[:k]],v[i[:k]],prefix
    if method not in METHODS:
        raise ValueError('Unknown preconditioner')
    # Spend a fraction of the squared tolerance on rows at the end of V
    # before diagonalization, and account for them by orthogonality.
    budget = dict(full=0.,leading=.04,quarter=.25,sample=.04)[method]
    k = len(v) if not budget else trim(energy,budget*bound)
    tail = float(energy[k:].sum())
    remainder = max(0.,bound-tail)
    width = v.shape[1]
    count = min(width,max(192,3*k))
    if method=='sample' and count<width:
        # Train on equally spaced columns. Project all coefficients and
        # measure the complete captured Frobenius norm for every prefix.
        idx = ((np.arange(count)+.5)*width/count).astype(int)
        _,basis = gram(v[:k,idx],cancel)
        check(cancel)
        right = blas.zgemm(1.,basis,v[:k],trans_a=2)
        kept = np.cumsum(power(right))
        r = min(k,int(np.searchsorted(kept,total-bound))+1)
        right = right[:r].astype(v.dtype)
    else:
        d,basis = gram(v[:k],cancel)
        r = trim(d,remainder)
        check(cancel)
        right = blas.cgemm(1.,np.asfortranarray(basis[:,:r],dtype=v.dtype),v[:k],trans_a=2)
    if r>=prefix:
        return q[:,:prefix],v[:prefix],prefix
    check(cancel)
    left = blas.cgemm(1.,q[:,:k],np.asfortranarray(basis[:,:r],dtype=v.dtype))
    return left,right,prefix


def prepare(root,cfg,log,method):
    """Keep the dense blocks as readers, produce private compressed strips."""
    start = perf_counter()
    description = log['selection'] = dict(method=method,full=0,prefix=0,chosen=0,
        maximum=0,compressed=0,converted_bytes=0,skipped=0)
    def change(p):
        check(cfg.cancel)
        if p.q is None:
            return Piece(None,correction.Borrowed(p.v))
        k,n = p.v.shape
        # Enforce the same memory ceiling for the test fixture.
        if max(k,n)>50000 or k>2048:
            raise ValueError('Use this experiment on the frozen sector')
        cfg.budget.need(6*p.bytes+128*k*k+512*k)
        q,v = _array(p.q),_array(p.v)
        left,right,n0 = shorter(q,v,cfg.tolerance,method,cfg.cancel)
        n1 = len(right)
        if n1==n0 and method!='order':
            desc = Piece(correction.Borrowed(p.q,1,n0),correction.Borrowed(p.v,0,n0))
            description['skipped'] += 1
        else:
            # These are owned by the private factor and consumed once.
            desc = Piece(np.asfortranarray(left),np.ascontiguousarray(right))
            cfg.budget.add(desc.bytes)
            description['converted_bytes'] += desc.bytes
        description['full'] += k
        description['prefix'] += n0
        description['chosen'] += n1
        description['maximum'] = max(description['maximum'],n1)
        description['compressed'] += 1
        log['original_width'] += k
        log['retained_width'] += n1
        return desc

    def process(node):
        out = copy(node)
        out.upper = [change(p) for p in node.upper]
        out.lower = [change(p) for p in node.lower]
        if node.children is not None:
            out.children = tuple(process(v) for v in node.children)
        else:
            out.diag = correction.Borrowed(node.diag)
        return out

    result = process(root)
    description['seconds'] = perf_counter()-start
    return result,correction.transfer(root)


def run(method,tolerance,path,trial):
    original = warm_trial.report
    def report(case,start,**kw):
        original(case,start,selection=method,trial=trial,**kw)
    def adapt(root,cfg,log):
        return prepare(root,cfg,log,method)
    with patch.object(warm_trial,'report',report):
        if method=='prefix':
            warm_trial.replay(path,'keep',128,3.,.85,tolerance,True)
        else:
            with patch.object(correction,'borrow',adapt):
                warm_trial.replay(path,'keep',128,3.,.85,tolerance,True)


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('method',choices=METHODS)
    parser.add_argument('--tolerance',type=float,default=.03)
    parser.add_argument('--path',type=Path,default=Path('scratch/tree4.npz'))
    parser.add_argument('--trial',type=int,default=1)
    run(**vars(parser.parse_args()))
