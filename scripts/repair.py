"""Research contrast. Move a redundant sample to an unrepresented DOF block."""
import numpy as np
def blocks(first):
    pairs=sorted(first.oracle.layout['dof_map'].values())
    starts,counts=np.array(pairs,dtype=np.int64).T
    assert (starts==np.r_[0,np.cumsum(counts)[:-1]]).all() and counts.sum()==first.n
    return starts,starts+counts
def plan(first,rows):
    starts,ends=blocks(first)
    tree=first.tree
    leaves=np.flatnonzero(tree.left<0)
    stops=tree.stop[leaves]
    def where(x):return np.searchsorted(stops,x,side='right')
    leaf=where(rows)
    dof=np.searchsorted(ends,first.order[rows],side='right')
    count=np.bincount(dof,minlength=len(ends))
    missing=np.flatnonzero(count==0)
    if not len(missing):return rows
    trial=rows.copy()
    occupancy=np.bincount(leaf,minlength=len(leaves))
    for target in missing:
        # Limit the search. Prefer a redundant sample in the same leaf,
        # otherwise a leaf with two or more samples may donate one.
        probe=np.linspace(starts[target],ends[target]-1,min(32,ends[target]-starts[target]),dtype=int)
        positions=first.position[probe]
        groups=where(positions)
        spare=count[dof]>1
        local=np.flatnonzero(spare & np.isin(leaf,groups))
        available=local if len(local) else np.flatnonzero(spare & (occupancy[leaf]>1))
        if not len(available):continue
        i=available[np.argmax(count[dof[available]])]
        j=np.flatnonzero(groups==leaf[i])[0] if len(local) else len(groups)//2
        count[dof[i]]-=1
        count[target]+=1
        occupancy[leaf[i]]-=1
        occupancy[groups[j]]+=1
        trial[i]=positions[j]; dof[i]=target; leaf[i]=groups[j]
    return np.sort(trial)
