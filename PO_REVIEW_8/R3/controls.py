"""Sector interventions on the actual connected full-size conductor. No GRIM edits."""
from pathlib import Path
import sys,inspect,time,resource
import numpy as np
from scipy.linalg import lu_solve,lu_factor
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
sys.path.insert(0,str(REPO/'PO_REVIEW_7/R5'))
import fixed as driver
import direct_sector as ds
out={}

def load_geometry(t,ed,U,N,root,az,el,f,bands):
    global R,K,W,phase,local,receive
    # Each row of a sector basis has only one nonzero. Select complete
    # interior RWG functions whose two triangles both belong to one fin.
    mask=ds.geo._fins
    arms=abs(ed[mask])-1
    idx=U[0].indices
    counts=np.bincount(arms.ravel(),minlength=N)
    rows=np.flatnonzero(counts==2)
    K=np.unique(idx[rows])
    R=np.unique(idx[abs(root)-1])
    assert len(rows)==4*len(K) and not set(K)&set(R)
    W=np.setdiff1d(np.arange(N//4),K)
    xy=np.zeros((N,2))
    xy[arms.ravel()]=((np.roll(t[mask],1,1)+np.roll(t[mask],-1,1))/2)[:,:,:2].reshape(-1,2)
    first=rows[(np.rad2deg(np.arctan2(xy[rows,1],xy[rows,0]))+33)%360<90]
    first=first[np.argsort(idx[first])]
    np.testing.assert_array_equal(idx[first],K)
    # Rephase every fin unknown to start at the same physical fin.
    phase=[2*u.data[first] for u in U]
    local=[a[np.ix_(K,K)] for a in bands]
    out.update(root_count=len(R)*4,internal=len(rows))
    # Restrict the receiving integral to fin half-bases. Keep the fin
    # half of every physical root, with its sign.
    d,v,h=ds.fw.grid(az,el)
    B=np.zeros((N,len(d),2),complex)
    tri=t[mask]
    for a,b,c,w in ds.fw.q7:
        x=tri[:,0]*a+tri[:,1]*b+tri[:,2]*c
        wave=np.exp(2j*np.pi*f/.299792458*(x@d.T))*w*.5
        for j in range(3):
            e=ed[mask,j]
            for pol,F in enumerate([v,h]):
                np.add.at(B[:,:,pol],abs(e)-1,((x-tri[:,j])@F.T)*wave*np.sign(e[:,None]))
    receive=[u.conj().T@B.reshape(N,-1) for u in U]

def diag_blocks(A):
    same=sum(g[:,None]*a*g.conj()[None,:] for g,a in zip(phase,A))/4
    return [g.conj()[:,None]*same*g[None,:] for g in phase]

def controls(bands,drives,fixed,shape):
    def rx(d,x):return (-np.sum(d*x,axis=0)/(4*np.pi)).reshape(shape)
    def solve(a,v):return lu_solve(lu_factor(a),v)
    base=np.broadcast_to(fixed,shape).copy()
    def expand(v):return np.tile(v,(4,1,1))
    result={name:base.copy() for name in ['connected','root_block','no_direct','no_mutual','uncoupled']}
    result['fins']=np.zeros(shape,complex)
    S=[];Y=[];X=[];Z=[]
    # Eliminate the rest of the conductor exactly. Off-diagonal blocks
    # now include paths via the root and skin as well as direct interaction.
    for j,(A,v) in enumerate(zip(bands,drives)):
        y=solve(A[np.ix_(W,W)],np.column_stack((v[W],A[np.ix_(W,K)])))
        q,t=np.split(y,[v.shape[1]],axis=1)
        C=A[np.ix_(K,W)]
        S.append(A[np.ix_(K,K)]-C@t)
        Y.append(v[K]-C@q)
        X.append(q);Z.append(t)
    self_block=diag_blocks(S)
    self_direct=diag_blocks(local)
    defects=[]
    for j,(A,v) in enumerate(zip(bands,drives)):
        def evaluate(label,mat):
            i=solve(mat,Y[j])
            current=np.zeros_like(v)
            current[K]=i
            current[W]=X[j]-Z[j]@i
            result[label]+=rx(drives[-j],current)
            return current
        c=evaluate('connected',S[j])
        defects.append(np.linalg.norm(A@c-v)/np.linalg.norm(v))
        result['fins']+=rx(receive[-j],c)
        evaluate('no_mutual',self_block[j])
        evaluate('no_direct',S[j]-local[j]+self_direct[j])
        # Cut root flux and solve again. This is a diagnostic constraint.
        free=np.setdiff1d(np.arange(len(v)),R)
        result['root_block']+=rx(drives[-j][free],solve(A[np.ix_(free,free)],v[free]))
        # Zero both cross blocks between interior fin unknowns and all
        # other band functions. Reservoir and root rows stay on the wall side.
        result['uncoupled']+=rx(drives[-j][W],X[j])+rx(drives[-j][K],solve(A[np.ix_(K,K)],v[K]))
    result['wall']=result['connected']-result['fins']
    assert max(defects)<1.e-9
    out.update({k:expand(a) for k,a in result.items()},error=max(defects))

def main(n,f):
    src=inspect.getsource(ds.solve)
    def insert(a,b):
        nonlocal src
        assert src.count(a)==1
        src=src.replace(a,b)
    insert('    assembly=time.', '    load_geometry(t,ed,U,N,root,az,el,f,bands)\n    assembly=time.')
    insert('    for o in ss+[cross]', '    controls(bands,drives,fixed,(na,len(el),2))\n    for o in ss+[cross]')
    ds.load_geometry,ds.controls=load_geometry,controls
    exec(src,vars(ds))
    driver.HERE=HERE
    start=time.process_time(),time.perf_counter()
    driver.solve(n,f,12,'check')
    with np.load(REPO/f'PO_REVIEW_7/R5/fields_{n}_{f}_12_std.npz') as a:
        np.testing.assert_allclose(out['connected'],a['amp'][-1],atol=5e-10,rtol=1e-9)
    np.savez_compressed(HERE/f'controls_{n}_{f}.npz',**out,cpu_s=time.process_time()-start[0],
             wall_s=time.perf_counter()-start[1],peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
if __name__=='__main__':main(*map(int,sys.argv[2:]))
