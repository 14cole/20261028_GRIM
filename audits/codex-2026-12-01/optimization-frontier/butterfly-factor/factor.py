"""Construct a complementary two-tree factor and validate it against every exact entry."""
import argparse
from pathlib import Path
from time import perf_counter, process_time
import json
import resource
import sys

import numpy as np
from scipy.linalg import svd

TRACES = ('exterior_field', 'interior_field', 'exterior_flux', 'interior_flux')


def svd_arrays(a):
    return svd(a, check_finite=False, full_matrices=False, lapack_driver='gesdd')


def rank_for_frobenius(s, tolerance):
    tail2 = np.r_[np.cumsum(s[::-1]**2)[::-1], 0.]
    return int(np.flatnonzero(tail2 <= (np.linalg.norm(s) * tolerance)**2)[0])


def relative_errors(truth, approximation):
    error = truth - approximation
    values = {'coupled': float(np.linalg.norm(error) / np.linalg.norm(truth))}
    for family, (i, j) in zip(TRACES, [(0, 0), (0, 1), (1, 0), (1, 1)]):
        values[family] = float(np.linalg.norm(error[i::2,j::2]) / np.linalg.norm(truth[i::2,j::2]))
    return values


def byte_count(obj, *, payload=True, seen=None):
    if seen is None:
        seen = set()
    if id(obj) in seen:
        return 0
    seen.add(id(obj))
    if isinstance(obj, np.ndarray):
        assert obj.flags.owndata
        return obj.nbytes if payload else sys.getsizeof(obj)
    size = 0 if payload else sys.getsizeof(obj)
    if isinstance(obj, (list, tuple)):
        size += sum(byte_count(v, payload=payload, seen=seen) for v in obj)
    return size


class ComplementaryFactor:
    """Multilevel source merging and target splitting with projected transfer matrices."""
    def __init__(self, matrix, depth, tolerance):
        n, m = matrix.shape
        blocks = 2**depth
        assert n % blocks == m % blocks == 0
        self.initial = []
        self.transfers = []
        self.final = []
        self.ranks = []
        old = {}
        for level in range(depth + 1):
            row_count, col_count = 2**level, blocks >> level
            h, w = n // row_count, m // col_count
            new, ranks, transfers = {}, [], []
            for i in range(row_count):
                for j in range(col_count):
                    local = matrix[i*h:(i+1)*h,j*w:(j+1)*w]
                    left, singular, right = svd_arrays(local)
                    rank = rank_for_frobenius(singular, tolerance)
                    basis = left[:,:rank].copy(order='C')
                    ranks.append(rank)
                    new[i,j] = basis
                    if level == 0:
                        self.initial.append((singular[:rank,None] * right[:rank]).copy(order='C'))
                    else:
                        left_half = old[i//2,2*j][(i%2)*h:(i%2+1)*h]
                        right_half = old[i//2,2*j+1][(i%2)*h:(i%2+1)*h]
                        adjoint = basis.conj().T
                        transfers.append((adjoint @ left_half, adjoint @ right_half))
                    if level == depth:
                        self.final.append(basis)
            self.ranks.append(ranks)
            if transfers:
                self.transfers.append(transfers)
            old = new

    def apply(self, rhs):
        initial = self.initial
        parts = np.split(rhs,len(initial),axis=0)
        states = [factor @ part for factor,part in zip(initial,parts)]
        for level, transfers in enumerate(self.transfers, 1):
            col_count = len(initial) >> level
            next_states = []
            for k,(left,right) in enumerate(transfers):
                i, j = divmod(k, col_count)
                source = (i//2)*(2*col_count) + 2*j
                next_states.append(left @ states[source] + right @ states[source+1])
            states = next_states
        return np.concatenate([b @ v for b,v in zip(self.final,states)],axis=0)

    def storage(self):
        arrays = [self.initial,self.transfers,self.final]
        return dict(initial=byte_count(self.initial), final=byte_count(self.final),
                    transfers=[byte_count(t) for t in self.transfers], total=byte_count(arrays),
                    array_and_container_bytes=byte_count(arrays,payload=False))


def cpu_wall(fun):
    begin=perf_counter(),process_time()
    out=fun()
    return out,dict(wall_s=perf_counter()-begin[0],cpu_s=process_time()-begin[1])


def run(args, pol):
    base = args.base
    a = np.load(base.with_suffix('.'+pol+'.npy'))
    # The stronger physical traces can exceed the weak ones by six orders of magnitude.
    # Price a two-parity column equilibration in the numerics; absorb its inverse in each factor.
    colscale=np.ones(a.shape[1])
    if args.balance:
        for j in (0,1):
            colscale[j::2]=np.linalg.norm(a[:,j::2])
    train=a/colscale[None,:] if args.balance else a
    n=len(a)
    tol=args.tolerance
    factor, build = cpu_wall(lambda: ComplementaryFactor(train, args.depth, tol*args.local_fraction))
    for right, block in zip(factor.initial,np.split(colscale,len(factor.initial))):
        right *= block[None,:]
    identity=np.eye(n,dtype=a.dtype)
    reconstructed=factor.apply(identity)
    errors=relative_errors(a,reconstructed)
    # Scale back to report raw physical errors in addition to the production-scaled metric.
    rscale=np.load(base.with_suffix('.'+pol+'_rscale.npy'))
    cscale=np.load(base.with_suffix('.'+pol+'_cscale.npy'))
    unscaled=relative_errors(a/rscale[:,None]/cscale[None,:],
                             reconstructed/rscale[:,None]/cscale[None,:])
    row_l1 = np.abs(a-reconstructed).sum(1)/np.abs(a).sum(1)

    (u,s,v), svd_clock = cpu_wall(lambda: svd_arrays(train))
    def ordinary(limit):
        # Absolute scales across traces differ greatly. Test each trace directly.
        def at_rank(rank):
            left = (u[:,:rank] * s[:rank]).copy(order='C')
            right = (v[:rank]*colscale[None,:]).copy(order='C')
            err = relative_errors(a,left@right)
            return (left,right,rank,err), all(err[k]<=limit[k] for k in (err if args.balance else ('coupled',)))

        rank=rank_for_frobenius(s,limit['coupled'])
        best, passed=at_rank(rank)
        if passed:
            return best
        step=8
        lo=rank
        while rank<n:
            rank=min(rank+step,n)
            best, passed=at_rank(rank)
            if passed:
                break
            lo=rank
            step*=2
        if not passed:
            return best
        hi=rank
        while hi-lo>1:
            middle=(hi+lo)//2
            trial, passed=at_rank(middle)
            if passed:
                hi=middle
                best=trial
            else:
                lo=middle
        return best

    (standard_left,standard_right,standard_rank,standard_errors), tstd = cpu_wall(
        lambda: ordinary({k:tol for k in errors}))
    (matched_left,matched_right,matched_rank,matched_errors), tmatch = cpu_wall(
        lambda: ordinary(errors))
    rng=np.random.default_rng(120126)
    rhs=rng.standard_normal((n,180))+1j*rng.standard_normal((n,180))
    methods={'butterfly':factor.apply,'ordinary':lambda x: standard_left@(standard_right@x),
             'matched_ordinary':lambda x: matched_left@(matched_right@x)}
    timings={k:[] for k in methods}
    rhs_error={}
    exact=a@rhs
    for name,apply in methods.items():
        field=apply(rhs)
        rhs_error[name]=float(np.linalg.norm(field-exact)/np.linalg.norm(exact))
    for i in range(7):
        names=list(methods)
        for name in names[i%3:]+names[:i%3]:
            _, t=cpu_wall(lambda: methods[name](rhs))
            timings[name].append(t)
    mbytes=lambda x:x.nbytes
    result=dict(shape=list(a.shape), balance=args.balance,column_scales=[float(colscale[0]),float(colscale[1])], depth=args.depth, tol=tol, local_tol=tol*args.local_fraction,
        exact_dense_bytes=a.nbytes, butterfly=dict(build=build,storage=factor.storage(),
        rank_range=[[int(np.min(r)),int(np.max(r))] for r in factor.ranks],
        scaled_error=errors,unscaled_error=unscaled,max_scaled_row_relative_l1=float(max(row_l1))),
        ordinary=dict(rank=standard_rank, factor_bytes=mbytes(standard_left)+mbytes(standard_right),
                      scaled_error=standard_errors,svd_build=svd_clock,rank_selection_and_check=tstd),
        matched_ordinary=dict(rank=matched_rank,factor_bytes=mbytes(matched_left)+mbytes(matched_right),
                       scaled_error=matched_errors,svd_build=svd_clock,rank_selection_and_check=tmatch),
        application={'columns':180,'seed':120126,'field_type':'synthetic standard complex normal',
                     'rel_fro_error':rhs_error,'repeats':timings,
                     'median_cpu_s':{k:float(np.median([t['cpu_s'] for t in v])) for k,v in timings.items()},
                     'median_wall_s':{k:float(np.median([t['wall_s'] for t in v])) for k,v in timings.items()}},
        high_water_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base',type=Path);parser.add_argument('pol',choices=('TE','TM'))
    parser.add_argument('output',type=Path);parser.add_argument('--depth',type=int,default=4)
    parser.add_argument('--tolerance',type=float,default=1e-12)
    parser.add_argument('--balance',action='store_true')
    parser.add_argument('--local-fraction',type=float,default=0.2)
    options=parser.parse_args()
    result=run(options,options.pol)
    options.output.write_text(json.dumps(result,indent=2)+'\n')
    print(options.pol,result['butterfly']['storage']['total'],result['matched_ordinary']['factor_bytes'],
          max(result['butterfly']['scaled_error'].values()),result['application']['median_cpu_s'],flush=True)
