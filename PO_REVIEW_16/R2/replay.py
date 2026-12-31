"""Isolate the band matrix change after eliminating the round ends."""
import sys
from pathlib import Path
import numpy as np
from scipy.sparse import load_npz
from samples import HERE,orbit

def select(ed,root,panels):
    # Include each coefficient from the 38 local tests, every root diagonal,
    # cross-sector links between roots, and a fixed long-range control.
    x,y=(np.abs(ed[panels[:,i]])-1 for i in [0,1])
    x,y=np.broadcast_arrays(x[:,:,None],y[:,None,:])
    q=np.abs(root)-1
    p=np.arange(0,len(ed),83)
    u,v=np.abs(ed[p,0])-1,np.abs(ed[(p+7001)%len(ed),2])-1
    return np.unique(np.stack([np.r_[x.ravel(),q,q,u],np.r_[y.ravel(),q,np.roll(q,42),v]],1),axis=0)

def compare(base,higher):
    with np.load(base/'operator.npz') as z,np.load(higher/'operator.npz') as y:
        repeat=[]
        for k in ('drives','fixed','audit','body_cond'):
            x,b=z[k],y[k]
            gap=np.linalg.norm(x-b)/np.linalg.norm(x)
            assert gap<(1.e-8 if k=='body_cond' else 1.e-10),(k,gap)
            repeat.append(gap)
        for k in ('ed','root','root_xyz','mask','N','sides','points','ratio'):
            np.testing.assert_array_equal(z[k],y[k])
        ed=z['ed'];root=z['root']
        cost=[float(z[k]) for k in ('cpu_s','wall_s','peak_MiB','assembly')]
    t=np.load(HERE/'mesh.npz')['t']
    sampled=np.load(HERE/'samples.npz')['pairs'][:,:2].astype(int)
    locations=select(ed,root,sampled)
    x,y=locations.T
    changes=[]
    for j in range(4):
        U,V=[load_npz(work/f'U{j}.npz') for work in (base,higher)]
        assert (U-V).nnz==0 and (np.diff(U.indptr)==1).all()
        i,l=U.indices[x],U.indices[y]
        A,B=[np.load(work/f'Z{j}.npy',mmap_mode='r') for work in (base,higher)]
        changes.append(U.data[x]*(B[i,l]-A[i,l])*U.data[y].conj())
    data=np.load(HERE/'mesh.npz')
    k=float(data['k'])
    rule=[[data[p+s] for s in ('far','near','hi')] for p in ['base_','']]
    # Reassemble each entry on the full mesh using only its support.
    # Both halves of a shared flux may be present and have opposite signs.
    cache={}
    rows=[]
    for a,b in locations:
        z=np.zeros(2,dtype=complex)
        for i,ia in zip(*np.where(abs(ed)==a+1)):
            for j,ib in zip(*np.where(abs(ed)==b+1)):
                if (i,j) not in cache:
                    cache[i,j]=np.stack([orbit(higher,t[[i,j]],k,q) for q in rule])
                z+=cache[i,j][:,ia,ib]*np.sign(ed[i,ia]*ed[j,ib])
        rows.append(z)
    np.savez_compressed(HERE/'entries.npz',ed=ed,root=root,locations=locations,
           changes=changes,values=rows,cost=cost,repeat=repeat)

if __name__=='__main__':compare(*map(Path,sys.argv[1:]))
