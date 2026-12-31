"""Nested flux coordinates on an unchanged 12-cell carrier surface."""
from pathlib import Path
import sys
import numpy as np
from scipy.sparse import coo_matrix,eye,load_npz
HERE=Path(__file__).resolve().parent
R15=HERE.parents[1]/'PO_REVIEW_15'
sys.path.insert(0,str(R15/'R1'))
import flux
# The primary ladder bisects the root and tip groups first. The second
# ladder starts at midspan. All widths are counts of the very same cells.
GRIDS={'3':[4]*3,'6':[2]*6,'8':[1,1,2,2,2,2,1,1],
       '10':[1]*4+[2,2]+[1]*4,'12':[1]*12,
       '8c':[2,2,1,1,1,1,2,2],'10c':[2]+[1]*8+[2]}
PATHS=[['3','6','8','10','12'],['3','6','8c','10c','12']]
MODES={'T':1,'L':1,'G':2}
def peak(z):return np.max(np.abs(z),initial=0.)
def error(mat):return peak(mat.data)
def idx(e):return abs(e)-1
def flat(v):return v.reshape(-1)
def read(work):
    z=dict(np.load(work/'operator.npz'))
    U=[load_npz(work/f'U{j}.npz') for j in range(4)]
    return z,U

def embedding(z,kind):
    """Full microcell interpolation. Coordinates on boundary edges are
    physical directed fluxes. Interior coordinates use signed carrier IDs."""
    N=int(z['N'])
    e=z['ed'][z['mask']].reshape(-1,4,3)
    np.testing.assert_array_equal(e[:,:,0],-np.roll(e[:,:,1],-1,axis=1))
    h,w,xy,f,_=flux.coefficients(z['sides'])
    d=MODES[kind]
    if kind=='L':
        C=w[:,:,:1]
    elif kind=='G':
        # The two charge slopes span a plane in the four-dimensional
        # ray space. Pick a continuous frame by polar projection of the
        # same two contrasts on every panel. This removes QR sign choices.
        A=np.array([[1,0],[0,1],[-1,0],[0,-1]])/np.sqrt(2)
        W=w[:,:,1:]
        B=W@(W.transpose(0,2,1)@A)
        u,s,v=np.linalg.svd(B,full_matrices=False)
        assert s.min()>.7
        C=u@v
        assert peak(C@C.transpose(0,2,1)-W@W.transpose(0,2,1))<1.e-11
    elif kind=='T':
        # Diagonal A-C. Delta is the excess divergence integral of
        # triangle ABC above its projected area share. The other half
        # receives minus delta. A free delta spans the original T space.
        r=z['ratio'][0];a=f[:,0]+f[:,1]
        h=np.zeros_like(h)
        D=a[:,None]-np.array([1.,1.,0.,0.])
        h[:,0,0]=r-1;h[:,0,1]=r
        h[:,1,:]=(1-r[:,None])*D
        h[:,2,2]=-r;h[:,2,3]=1-r
        h[:,3,:]=-r[:,None]*D
        C=np.stack([r*0,1-r,r*0,-r],axis=1)[:,:,None]
    else:raise ValueError(kind)
    assert np.linalg.svd(C,compute_uv=False).min()>.65
    ext=e[:,:,2];rad=e[:,:,0]
    inn=rad[:,:d]
    active=np.ones(N,bool)
    active[idx(rad)]=False
    assert len(np.unique(idx(rad)))==4*len(e) and active[idx(ext)].all()
    outside=np.flatnonzero(active)
    rows=[outside];cols=[outside];vals=[np.ones(len(outside))]
    for j,A in [(ext,h),(inn,C)]:
        a,b=np.broadcast_arrays(rad[:,:,None],j[:,None,:])
        rows.append(flat(idx(a)));cols.append(flat(idx(b)))
        vals.append(flat(np.sign(a)*np.sign(b)*A))
    E=coo_matrix((np.concatenate(vals),(np.concatenate(rows),np.concatenate(cols))),
                 shape=(N,N)).tocsr()
    E.eliminate_zeros()
    active[idx(inn)]=True
    assert np.all(np.diff(E.tocsc().indptr)[active]>0)
    return E,active,ext,inn,f

def coordinates(ext,inn):
    # Strip s has 18 chords on two broad sides and three cells on each
    # end. After the 12 strips each fin ends in 54 untouched tip patches.
    ids=np.arange(len(ext)).reshape(4,558)[:,:504].reshape(4,12,42)
    rev=np.r_[np.tile([False,True],18),np.tile([True,False],3)]
    k=np.arange(42)
    def col(a,b):return ext[ids,np.where(rev,b,a)]
    high=col(1,0);low=col(3,2)
    np.testing.assert_array_equal(high[:,:-1],-low[:,1:])
    # There are two signs of each lateral boundary in every span strip.
    side=np.stack([col(0,1),col(2,3)],axis=-1)
    np.testing.assert_array_equal(np.sort(flat(side)),np.sort(-flat(side)))
    return ids,low,high,side,inn[ids]

def tie(z,active,parts,widths):
    N=len(active)
    ids,low,high,side,local=parts
    assert sum(widths)==12
    free=active.copy();rows=[];cols=[];vals=[]
    def put(a,b,t):
        a,b=np.broadcast_arrays(a,b)
        rows.append(idx(flat(a)));cols.append(idx(flat(b)))
        vals.append(flat(t*np.sign(a)*np.sign(b)))
        free[idx(a)]=False
    p=0
    for w in widths:
        for i in range(1,w):
            # Integrated transverse flux is linear between the two
            # macro boundaries. q_low and q_high have outward signs.
            a=high[:,p+i-1]
            put(a,low[:,p],-(1-i/w));put(a,high[:,p+w-1],i/w)
            # Uniform longitudinal edge flux and interior amplitudes
            # in the parametric span coordinate. Include one sign only.
            u,v=side[:,p+i],side[:,p]
            first=np.unique(abs(flat(u)),return_index=True)[1]
            put(flat(u)[first],flat(v)[first],1.)
            put(local[:,p+i],local[:,p],1.)
        p+=w
    out=np.flatnonzero(free);rows.append(out);cols.append(out);vals.append(np.ones(len(out)))
    C=coo_matrix((np.concatenate(vals),(np.concatenate(rows),np.concatenate(cols))),
                 shape=(N,N)).tocsr()
    expected=int(active.sum())-4*42*(2+local.shape[-1])*(12-len(widths))
    assert free.sum()==expected
    assert np.all(np.diff(C.indptr)[active]>0)
    assert error(C@C-C)<1.e-13
    assert (free[idx(z['root'])]).all()
    return C,free

def basis(z,kind):
    E,active,ext,inn,area=embedding(z,kind)
    parts=coordinates(ext,inn)
    maps={g:tie(z,active,parts,w) for g,w in GRIDS.items()}
    # Independent checks on signed boundary fluxes, divergence and
    # the two nesting paths. Each new subspace must contain the old one.
    nest=max(error(maps[b][0]@maps[a][0]-maps[a][0]) for chain in PATHS for a,b in zip(chain,chain[1:]))
    assert nest<1.e-12
    rng=np.random.default_rng(1601)
    sample=rng.normal(size=len(active))+1j*rng.normal(size=len(active))
    ids,low,high,side,local=parts
    e=z['ed'][z['mask']].reshape(-1,4,3)
    stats={}
    for g,(M,keep) in maps.items():
        P=E@M
        y=P@sample
        np.testing.assert_array_equal(y[idx(z['root'])],sample[idx(z['root'])])
        eu=y[idx(e)]*np.sign(e)
        q=eu[:,:,2]
        div=eu.sum(2)
        err=peak(div.sum(1)-q.sum(1))
        x=M@sample
        if kind=='T':
            delta=x[idx(inn[:,0])]*np.sign(inn[:,0])
            err=max(err,peak(div[:,:2].sum(1)-q.sum(1)*area[:,:2].sum(1)-delta))
        if kind=='L':err=max(err,peak(div-q.sum(1)[:,None]*area))
        p=0
        for w in GRIDS[g]:
            sl=slice(p,p+w)
            # Equal charge per strip and no leak across internal edges.
            mass=div.sum(1)[ids[:,sl]]
            err=max(err,peak(mass-mass[:,:1]))
            along=y[idx(side[:,sl])]*np.sign(side[:,sl])
            err=max(err,peak(along-along[:,:1]))
            p+=w
        assert err<1.e-10,err
        stats[g]=[nest,err]
    return E,maps,stats
def sectors(U,E,mapping):
    M,keep=mapping
    P=E@M
    out=[];dev=0.
    for H in U:
        count=np.bincount(H.indices,weights=keep)
        assert np.all((count==0)|(count==4))
        R=P@H[:,count>0]
        Q=(H.conj().T@R).tocsr()
        dev=max(dev,error(H@Q-R))
        out.append(Q)
    assert dev<1.e-9,dev
    return out,dev
if __name__=='__main__':
    z,U=read(Path(sys.argv[1]))
    for kind in MODES:
        E,maps,stats=basis(z,kind)
        for g,mapping in maps.items():
            q,dev=sectors(U,E,mapping)
            print(kind+g,4*q[0].shape[1],dev,stats[g])
