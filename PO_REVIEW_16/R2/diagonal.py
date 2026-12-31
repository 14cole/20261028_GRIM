"""Independent local self terms by integration on a difference simplex."""
from pathlib import Path
import sys,time,resource
import ctypes as ct
import numpy as np
from scipy.sparse import coo_matrix,load_npz
from samples import HERE

def build(work):
    cpu,wall=time.process_time(),time.perf_counter()
    P,I,D=ct.c_void_p,ct.c_int,ct.c_double
    raw=ct.CDLL(str(work/'orbit.so')).orbit
    raw.argtypes=[P,I,I,P,P,I,P,I,P,I,D,P,P,I];raw.restype=None
    exact=ct.CDLL(str(work/'pairs.so')).pairblock
    exact.argtypes=[P,P,I,D,P,P,I,P];exact.restype=None
    z=dict(np.load(HERE/'mesh.npz'))
    t=z['t'];k=float(z['k'])
    out=np.zeros((4,len(t),3,3),complex)
    ids=np.arange(1,4,dtype=np.int32)
    orders=[24,48,96,144,216]
    nodes=[]
    used=np.zeros((len(t),2),int)
    for n in orders:
        x,w=np.polynomial.legendre.leggauss(n)
        nodes.append(((x+1)/2,w/2))
    for j,key in enumerate(['base_','']):
        q=[z[key+s] for s in ('far','near','hi')]
        args=[b for a in q for b in (a.ctypes.data,len(a))]
        for a,panel in enumerate(t):
            raw(panel.ctypes.data,1,3,ids.ctypes.data,*args,k,out[j,a].ctypes.data,ids.ctypes.data,3)
    for a,panel in enumerate(t):
        last=None
        for j,(x,w) in enumerate(nodes):
            b=np.zeros((3,3),complex)
            exact(panel.ctypes.data,panel.ctypes.data,3,k,x.ctypes.data,w.ctypes.data,len(x),b.ctypes.data)
            if j and (np.linalg.norm(b-last)<1.e-9*np.linalg.norm(b) or j==len(nodes)-1):
                out[2,a]=last;out[3,a]=b
                used[a]=orders[j-1:j+1]
                break
            last=b
    err=np.linalg.norm(out[:3]-out[3],axis=(2,3))/np.linalg.norm(out[3],axis=(1,2))
    assert np.isfinite(err).all()
    cost=[time.process_time()-cpu,time.perf_counter()-wall,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024]
    print('diagonal',np.unique(used[:,1],return_counts=True),np.max(err,1),cost,flush=True)
    np.savez_compressed(HERE/'self_blocks.npz',terms=out,orders=used,cost=cost)

def recover(work,edge=False,base_rule=False):
    sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_15/R1'))
    import trial,flux
    from types import SimpleNamespace
    cpu,wall=time.process_time(),time.perf_counter()
    z=dict(np.load(work/'operator.npz'))
    anchor=(HERE.parents[1]/'PO_REVIEW_15/R1') if base_rule else HERE
    base=dict(np.load(anchor/'A_S.npz'))
    for key in ('root_xyz','points','sides','ratio'):
        np.testing.assert_array_equal(z[key],base[key])
    N=int(z['N'])
    U=[load_npz(work/f'U{j}.npz') for j in range(4)]
    t=np.load(HERE/'mesh.npz')['t']
    q=np.load(HERE/'self_blocks.npz')['terms']
    diff=q[3]-q[0 if base_rule else 1]
    ids=z['ed'];sign=np.sign(ids)
    rows,cols=np.broadcast_arrays(abs(ids[:,:,None])-1,abs(ids[:,None,:])-1)
    vals=sign[:,:,None]*sign[:,None,:]*diff
    matrix=coo_matrix((vals.ravel(),(rows.ravel(),cols.ravel())),shape=(N,N)).tocsr()
    def rel(A,B):
        return np.linalg.norm((A-B).data)/np.linalg.norm(B.data)
    name='touching' if edge else 'self'
    if edge:
        from edges import correction
        matrix=matrix+correction(ids,N,base_rule)
    if base_rule:
        assert edge
        name='base_touching'
    # An independent signed contraction checks both orientations and
    # both orders of each off-diagonal block before sector reduction.
    rng=np.random.default_rng(2316)
    l,r=rng.standard_normal((2,N))+1j*rng.standard_normal((2,N))
    f,g=l[abs(ids)-1]*sign,r[abs(ids)-1]*sign
    def contract(a,x,b):return np.einsum('ni,nij,nj->',a,x,b)
    expected=contract(f,diff,g)
    if edge:
        with np.load(HERE/'edge_blocks.npz') as h:
            i,j=h['pairs'].T
            delta=h['terms'][2]-(np.load(HERE/'base_edges.npz')['terms'] if base_rule else h['terms'][0])
        expected+=contract(f[i],delta,g[j])+contract(g[i],delta,f[j])
    action=abs(l@(matrix@r)-expected)/abs(expected)
    assert action<1.e-10
    symmetry=rel(matrix.T,matrix)
    assert symmetry<1.e-9
    corrections=[];dev=[]
    for H in U:
        prod=matrix@H
        val=(H.conj().T@prod).tocsr()
        dev.append(rel(H@val,prod))
        corrections.append(val)
    assert max(dev)<1.e-7,dev
    for j,P in enumerate(corrections):assert rel(P,corrections[-j].T)<1.e-9
    class Sectors:
        def __iter__(self):
            for j,P in enumerate(corrections):
                # Private copy-on-write. Never change the archived higher-order operator.
                b=np.load(work/f'Z{j}.npy',mmap_mode='c')
                y=P.tocoo()
                b[y.row,y.col]+=y.data
                yield b
    def log(*a):print(name,*a,round(time.process_time()-cpu,2),flush=True)
    split=SimpleNamespace(**{k:z[k] for k in ('mask','sides','ratio','points')})
    flux.spaces=lambda fine:['T','L','G','F']
    fields=flux.solve(t,ids,N,U,split,Sectors(),z['drives'],z['fixed'],z['root'],z['root_xyz'],log)
    cost=[time.process_time()-cpu,time.perf_counter()-wall,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024]
    np.savez_compressed(HERE/(name+'.npz'),**fields,cost=cost,symmetry=symmetry,rotation=dev,action=action)
    print(name,'done',cost,flush=True)

if __name__=='__main__':
    work=Path(sys.argv[1]).resolve()
    if sys.argv[2]=='build':build(work)
    elif sys.argv[2]=='solve':recover(work)
    elif sys.argv[2]=='edge':recover(work,True)
    elif sys.argv[2]=='original':recover(work,True,True)
    else:raise ValueError(sys.argv)
