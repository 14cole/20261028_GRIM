"""Check corner-order dependence on the same 336 physical wall–fin joins."""
from pathlib import Path
import sys,time,resource
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_16/R2'))
from samples import orbit

def junction(case,work):
    c,start=time.process_time(),time.perf_counter()
    with np.load(HERE/case/'mesh.npz') as m:
        t,k=m['t'],m['k'].item()
        rules=[[m[p+x] for x in ('far','near','hi')] for p in ['base_','']]
    with np.load(HERE/case/'edge_blocks.npz') as z:
        pairs=z['pairs']
    sub=np.where((pairs[:,0]<4176)&(pairs[:,1]>=4176))[0]
    assert len(sub)==168
    out=np.empty((2,len(sub),3,3,3,3),complex)
    for n,(i,j) in enumerate(pairs[sub]):
        for a in range(3):
            for b in range(3):
                u=(np.arange(3)+a)%3
                v=(np.arange(3)+b)%3
                panels=np.stack([t[i,u],t[j,v]])
                for r,q in enumerate(rules):
                    x=orbit(work,panels,k,q)
                    out[r,n,a,b]=x[np.argsort(u)][:,np.argsort(v)]
    cost=[time.process_time()-c,time.perf_counter()-start,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024]
    np.savez_compressed(HERE/case/'cyclic.npz',index=sub,pairs=pairs[sub],blocks=out,cost=cost)
    print(case,'168 junctions, nine cyclic orderings, two rules',cost,flush=True)

if __name__=='__main__':
    for c in 'AB':junction(c,Path(sys.argv[1]))
