"""Compare exact calibration row membership on the actual tree, before assembly."""
import numpy as np

def choices(first, rows, leaves):
    # Candidate keeps every row in its leaf, preserves the row count.
    starts=first.tree.start[leaves]
    alt=rows.copy()
    alt[1::2]=np.maximum(starts[1::2],rows[1::2]-1)
    blocks=sorted(first.oracle.layout['dof_map'].values())
    assert blocks[0][0]==0 and sum(m for o,m in blocks)==first.n
    ends=np.array([o+m for o,m in blocks])
    def occupancy(r):
        return np.bincount(np.searchsorted(ends,first.order[r],side='right'),minlength=len(ends))
    a,b=occupancy(rows),occupancy(alt)
    # Retain original if coverage ties or deteriorates.
    change=np.count_nonzero(b)>np.count_nonzero(a)
    return alt if change else rows,a,b,change
