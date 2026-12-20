"""Measure actual groups before and after the minimum sample augmentation."""
import numpy as np
def install(hm,rec):
    old=hm._sample
    def sample(oracle,targets,count,*,validation=False):
        out=old(oracle,targets,count,validation=validation)
        t=targets[0]
        ends=np.array([a+m for a,m in sorted(t.oracle.layout['dof_map'].values())])
        def occ(rows):
            return np.bincount(np.searchsorted(ends,t.order[rows],side='right'),minlength=len(ends)).tolist()
        leaves=np.flatnonzero(t.tree.left<0)
        starts=t.tree.start[leaves]
        mid=(starts+t.tree.stop[leaves])//2
        alt=mid.copy()
        alt[1::2]=np.maximum(starts[1::2],alt[1::2]-1)
        rec.setdefault('calibration',[]).append(dict(validation=validation,ends=ends.tolist(),actual=occ(t.sample_rows),mid=occ(mid),alt=occ(alt),scale=[v.compression_norm for v in targets]))
        return out
    hm._sample=sample
