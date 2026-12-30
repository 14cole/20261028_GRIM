"""Independent numerical reference qualification on measured and faceted PEC cases."""
from pathlib import Path
import resource,sys,time
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PREV=ROOT/'PO_REVIEW_2'
sys.path[:0]=[str(Path(sys.argv[1]).resolve()),str(ROOT),str(ROOT/'tools/GHOST'),str(PREV/'R5')]
import almond,combined as c

def exact_symmetry(t,n):
    # A half turn of the almond is about x. Preserve the world axes and the edge numbering.
    if target!='almond':return original(t,n)
    verts, ix=np.unique(t.reshape(-1,3).round(11),axis=0,return_inverse=True)
    ids={tuple(v):i for i,v in enumerate(verts)}
    turn=np.array([ids[tuple(q)] for q in verts*[1,-1,-1]])
    ix=ix.reshape(-1,3)
    assert set(map(tuple,np.sort(ix,axis=1)))==set(map(tuple,np.sort(turn[ix],axis=1)))
    edge=np.unique(np.sort(np.stack([np.roll(ix,1,1),np.roll(ix,-1,1)],2).reshape(-1,2),axis=1),axis=0)
    emap={tuple(v):i for i,v in enumerate(edge)}
    nxt=np.array([emap[tuple(sorted(q))] for q in turn[edge]])
    a=np.flatnonzero(np.arange(len(edge))<nxt)
    b=nxt[a]
    assert len(a)*2==len(edge)
    index=np.array([a,b])
    sign=np.stack([np.ones(len(a),int),np.sign(np.diff(turn[edge[a]],axis=1)[:,0])])
    perm=np.zeros(len(edge),dtype='i')
    perm[index]=sign*np.arange(1,len(edge)+1).reshape(index.shape)
    return perm,index,sign

target=sys.argv[2]
original=c.order
c.order=exact_symmetry
for job in sys.argv[3:]:
    f,grid=job.split('/')
    freq=float(f)
    n=int(grid)
    if target=='almond':
        mesh=almond.almond(*almond.MESHES[n-1]); group=2
        az,el=almond.AZ,[0.]
    else:
        mesh=c.model(target,n);group=2 if target=='wing' else 4
        az,el=np.arange(0,360,12),[0.,15.]
    start=time.perf_counter()
    y,diags=c.system(mesh,freq,N=group,az=az,el=el,weights=(1.,.5),cond=True)
    cost=[time.perf_counter()-start,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024]
    print(target,f,n,cost,flush=True)
    assert np.isfinite(y).all()
    np.savez(HERE/f'{target}_{f}_{n}.npz',amp=y,diagnostics=diags,cost=cost,az=az,el=el,triangles=len(mesh))
