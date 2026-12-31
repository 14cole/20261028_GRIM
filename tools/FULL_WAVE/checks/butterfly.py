"""Reference complementary low-rank butterfly with nested transfer matrices.

This experiment starts with an available matrix. It measures complete
storage and application costs, including all transfer levels. Full SVD
is intentional here, to separate rank limits from fast sampling error.
"""
from __future__ import annotations
import numpy as np
from scipy.linalg import svd


class Butterfly:
    def __init__(self,z,tolerance=1.e-5,depth=3):
        self.m,self.n = z.shape
        if not 0<=depth or 2**depth>min(z.shape) or not 0<tolerance<1:
            raise ValueError("Invalid complementary tree depth or tolerance")
        self.depth = depth
        self.entries = 0
        self.levels = []
        self.max_rank = []
        self.orthogonal_loss = 0.
        budget = tolerance/np.sqrt(depth+1)

        def truncate(a):
            u,s,v = svd(a,full_matrices=False,check_finite=False,lapack_driver='gesdd')
            tail = np.r_[0.,np.cumsum(s[::-1]**2)]
            dropped = min(len(s)-1,np.searchsorted(tail,budget**2*tail[-1],side='right')-1)
            rank = len(s)-dropped
            # With no savings in this transfer, propagate the identity.
            if rank==a.shape[1]:
                return a,None
            self.entries += rank*a.shape[1]
            self.orthogonal_loss += tail[dropped]
            return u[:,:rank]*s[:rank],v[:rank].copy()

        width = 2**depth
        self.cuts = np.arange(width+1)*self.n//width
        active = [[z[:,a:b] for a,b in zip(self.cuts,self.cuts[1:])]]
        for level in range(depth+1):
            if level:
                split = []
                for row in active:
                    h = len(row[0])//2
                    for indices in (slice(None,h),slice(h,None)):
                        split.append([np.column_stack((a[indices],b[indices]))
                                      for a,b in zip(row[::2],row[1::2])])
                active = split
                del split
            transfers = []
            ranks = []
            for row in active:
                weights = []
                for i,a in enumerate(row):
                    row[i],v = truncate(a)
                    ranks.append(row[i].shape[1])
                    weights.append(v)
                transfers.append(weights)
            self.max_rank.append(max(ranks))
            self.levels.append(transfers)
        self.last = [row[0].copy() for row in active]
        self.entries += sum(a.size for a in self.last)
        self.ratio = self.entries/z.size
        self.error_bound = float(np.sqrt(self.orthogonal_loss)/max(np.linalg.norm(z),1.e-100))

    def apply(self,x):
        def mul(v,t):
            return t if v is None else v@t
        old = [[x[a:b] for a,b in zip(self.cuts,self.cuts[1:])]]
        for level,transfers in enumerate(self.levels):
            if level:
                joined = [[np.concatenate([a,b]) for a,b in zip(row[::2],row[1::2])] for row in old]
                old = [r for r in joined for _ in range(2)]
            old = [[mul(v,t) for v,t in zip(weights,row)] for weights,row in zip(transfers,old)]
        return np.concatenate([a@b[0] for a,b in zip(self.last,old)])
