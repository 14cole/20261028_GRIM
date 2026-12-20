"""Minimum sample size on actual layouts, with a constructive row witness."""
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import maximum_bipartite_matching
import json
from pathlib import Path

def certificate(name,t,leaves,ends,budget):
    tree=t.tree
    assert tree.start[leaves[0]]==0 and tree.stop[leaves[-1]]==t.n
    assert (tree.stop[leaves[:-1]]==tree.start[leaves[1:]]).all()
    g=np.searchsorted(ends,t.order,side='right')
    L=len(leaves)
    D=len(ends)
    assert L*D<1000000
    first=np.full((D,L),t.n,dtype=int)
    leaf=np.searchsorted(tree.stop[leaves],np.arange(t.n),side='right')
    np.minimum.at(first,(g,leaf),np.arange(t.n))
    present=first<t.n
    assert present.any(axis=0).all() and present.any(axis=1).all()
    match=maximum_bipartite_matching(csr_matrix(present),perm_type='column')
    paired=int(sum(match>=0))
    pairs=[(i,j) for i,j in enumerate(match) if j>=0]
    for i in np.flatnonzero(match<0):
        pairs.append((i,np.flatnonzero(present[i])[0]))
    for j in sorted(set(range(L))-set(match)):
        pairs.append((np.flatnonzero(present[:,j])[0],j))
    witness=sorted(int(first[i,j]) for i,j in pairs)
    assert len(set(witness))==len(witness)==D+L-paired
    assert set(g[witness])==set(range(D)) and set(leaf[witness])==set(range(L))
    # With D<=6 here, exhaustively check the largest Hall deficiency.
    deficit=max(0,max(len(s)-int(sum(present[s].any(axis=0))) for s in
        ([i for i in range(D) if mask&(1<<i)] for mask in range(1,1<<D))))
    assert L+deficit==len(witness)
    entry=dict(case=name,budget=budget,leaves=L,blocks=D,matching=paired,minimum=len(witness),
               additional=max(0,len(witness)-budget),leaf_ids_by_block=[list(map(int,np.flatnonzero(r))) for r in present],witness=witness)
    with Path(name+'.json').open('x') as j:
        json.dump(entry,j,sort_keys=True)
        j.write('\n')
