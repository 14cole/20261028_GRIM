"""Measure shipping far-panel oversampling inherited from grouping. No change to any blocks."""
import json
import sys
import time
from collections import Counter
from functools import lru_cache
import numpy as np

def install():
    from ghost_backend.twod import operators
    from ghost_backend.twod.assembly.native import far as native
    call = native.far_block
    summary = dict(calls=0,pairs=0,tile_samples=0,pair_samples=0,far_cpu_s=0.,optimistic_s=0.)
    bins=Counter()
    # Thresholds are exactly the union of the shipping S/K and W rule tables.
    bounds=np.array([.15,.5,1.,1.5,3.,np.inf])
    ratios=np.array([3.,5.,10.])
    @lru_cache(None)
    def lookup(degree, cap1, cap2, rule_floor, attenuating, use_w, wfloor, wexp):
        table=np.zeros((len(bounds),4), dtype=int)
        for i,kl in enumerate(bounds):
            for j,sep in enumerate((2.,3.,5.,10.)):
                order=max(rule_floor,operators._graded_far_order(kl,sep,cap1,degree,attenuating),
                             operators._graded_far_order(kl,sep,cap2,degree,attenuating))
                if use_w:
                    order=max(order, operators._graded_w_far_order(wfloor,kl,sep,degree),wexp)
                table[i,j]=order
        return table
    def far_block(*args):
        loc=sys._getframe(1).f_locals
        q=len(args[4]); mask=np.asarray(args[8],dtype=bool)
        n=int(np.count_nonzero(mask))
        t0=time.thread_time()
        result=call(*args)
        cpu=time.thread_time()-t0
        if result is None or not n:
            return result
        idx=np.nonzero(mask)
        kl=abs(complex(args[1]))*np.maximum(loc['obs_len'][idx[0]],loc['src_len'][idx[1]])
        kl_index=np.searchsorted(bounds,kl,side='left')
        sep_index=np.searchsorted(ratios,loc['ratio'][mask],side='right')
        floor=loc['rule_floor']; want=loc['want_w']
        table=lookup(loc['width']-1,loc['far_obs_order'],loc['far_src_order'],floor,loc['attenuating'],
                     want,loc.get('w_far_floor',0),loc.get('explicit',0) if loc.get('explicit',0)>8 else 0)
        per=table[kl_index,sep_index]
        assert np.all(per<=q),(q,per.max())
        summary['calls']+=1;summary['pairs']+=n
        original=q*q*n; projected=int(np.sum(per*per))
        summary['tile_samples']+=original;summary['pair_samples']+=projected;summary['far_cpu_s']+=cpu
        summary['optimistic_s']+=cpu*(1-projected/original)
        for v,count in zip(*np.unique(per,return_counts=True)):
            bins[f'{q}->{v}']+=int(count)
        return result
    native.far_block=far_block
    summary['pair_bins']=bins
    return summary
