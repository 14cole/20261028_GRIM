"""Recompute the local coefficients of every edge-sharing pair."""
from pathlib import Path
import ctypes as ct
import sys,time,resource,subprocess
import numpy as np
from scipy.sparse import coo_matrix
from samples import HERE

def mapping(t):
    _,idx=np.unique(t.reshape(-1,3),axis=0,return_inverse=True)
    vertices=idx.reshape(-1,3)
    q=np.stack([np.roll(vertices,-1,1),np.roll(vertices,1,1)],axis=2).reshape(-1,2)
    _,i,n=np.unique(np.sort(q,axis=1),axis=0,return_inverse=True,return_counts=True)
    assert (n==1).sum()==192 and (n==2).sum()==19560 and len(n)==19752
    order=np.argsort(i.ravel(),kind='stable')
    k=(np.cumsum(n)-n)[n==2]
    ids=order[k[:,None]+np.arange(2)[None,:]]
    assert np.all(ids[:,0]<ids[:,1]) and np.all(q[ids[:,0]]==q[ids[:,1],::-1])
    a,b=ids.T%3
    f=lambda s,sign:(s[:,None]+np.array([sign,-sign,0]))%3
    return ids//3,f(a,1),f(b,-1)

def matrix(work,count=-1):
    subprocess.run(['g++','-O3','-march=native','-std=c++17','-fPIC','-shared',HERE/'edges.cpp','-o',work/'direct_edges.so'],check=True)
    cpu,wall=time.process_time(),time.perf_counter()
    P,I,D=ct.c_void_p,ct.c_int,ct.c_double
    raw=ct.CDLL(str(work/'orbit.so')).orbit
    raw.argtypes=[P,I,I,P,P,I,P,I,P,I,D,P,P,I];raw.restype=None
    exact=ct.CDLL(str(work/'direct_edges.so')).edgeblock
    exact.argtypes=[P,P,D,P,P,I,P,P,I,P];exact.restype=None
    z=dict(np.load(HERE/'mesh.npz'))
    t=z['t'];k=float(z['k'])
    pairs,first,second=mapping(t)
    if count>0:
        h=np.linspace(0,len(pairs)-1,count,dtype=int)
        pairs,first,second=pairs[h],first[h],second[h]
    out=np.zeros((3,len(pairs),3,3),complex)
    ids=np.arange(1,7,dtype=np.int32)
    orders=[(16,10),(24,12),(36,14),(54,16),(81,18),(122,20)]
    nodes={}
    def rule(n):
        if n not in nodes:
            x,w=np.polynomial.legendre.leggauss(n)
            nodes[n]=((x+1)/2,w/2)
        return nodes[n]
    used=np.zeros((len(pairs),2),int)
    q=[z[s] for s in ('far','near','hi')]
    args=[b for a in q for b in (a.ctypes.data,len(a))]
    for a,(i,j) in enumerate(pairs):
        panels=t[[i,j]]
        base=np.zeros((6,6),complex)
        raw(panels.ctypes.data,2,6,ids.ctypes.data,*args,k,base.ctypes.data,ids.ctypes.data,6)
        out[0,a]=base[:3,3:]
        X,Y=panels[0,first[a]],panels[1,second[a]]
        assert np.all(X[:2]==Y[:2])
        invX,invY=np.argsort(first[a]),np.argsort(second[a])
        last=None
        for p,(n,m) in enumerate(orders):
            x,w=rule(n)
            r,v=rule(m)
            b=np.zeros((3,3),complex)
            exact(X.ctypes.data,Y.ctypes.data,k,x.ctypes.data,w.ctypes.data,n,r.ctypes.data,v.ctypes.data,m,b.ctypes.data)
            if p and (np.linalg.norm(b-last)<1.e-9*np.linalg.norm(b) or p==len(orders)-1):
                out[1,a]=last[invX][:,invY]
                out[2,a]=b[invX][:,invY]
                used[a]=[n,m]
                break
            last=b
        if a%2000==0:print('edge',a,round(time.process_time()-cpu,2),flush=True)
    err=np.linalg.norm(out[:2]-out[2],axis=(2,3))/np.linalg.norm(out[2],axis=(1,2))
    assert np.isfinite(err).all()
    cost=[time.process_time()-cpu,time.perf_counter()-wall,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024]
    print('all edges',np.unique(used[:,0],return_counts=True),np.max(err,1),cost,flush=True)
    if count<0:np.savez_compressed(HERE/'edge_blocks.npz',terms=out,pairs=pairs,orders=used,cost=cost)

def correction(ids,N,base=False):
    with np.load(HERE/'edge_blocks.npz') as z:
        x,y=z['pairs'].T
        b=z['terms']
        if base:
            with np.load(HERE/'base_edges.npz') as original:
                np.testing.assert_array_equal(z['pairs'],original['pairs'])
                b[0]=original['terms']
    i,j=ids[x],ids[y]
    rows,cols=np.broadcast_arrays(abs(i[:,:,None])-1,abs(j[:,None,:])-1)
    vals=np.sign(i)[:,:,None]*np.sign(j)[:,None,:]*(b[2]-b[0])
    half=coo_matrix((vals.ravel(),(rows.ravel(),cols.ravel())),shape=(N,N)).tocsr()
    return half+half.T



def baseline(work):
    cpu,wall=time.process_time(),time.perf_counter()
    P,I,D=ct.c_void_p,ct.c_int,ct.c_double
    raw=ct.CDLL(str(work/'orbit.so')).orbit
    raw.argtypes=[P,I,I,P,P,I,P,I,P,I,D,P,P,I];raw.restype=None
    z=dict(np.load(HERE/'mesh.npz'))
    t=z['t'];k=float(z['k'])
    pairs,_,_=mapping(t)
    out=np.zeros((len(pairs),3,3),complex)
    ids=np.arange(1,7,dtype=np.int32)
    q=[z['base_'+s] for s in ('far','near','hi')]
    args=[b for a in q for b in (a.ctypes.data,len(a))]
    for a,(i,j) in enumerate(pairs):
        panels=t[[i,j]]
        base=np.zeros((6,6),complex)
        raw(panels.ctypes.data,2,6,ids.ctypes.data,*args,k,base.ctypes.data,ids.ctypes.data,6)
        out[a]=base[:3,3:]
    cost=[time.process_time()-cpu,time.perf_counter()-wall,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024]
    print('base edges',cost,flush=True)
    np.savez_compressed(HERE/'base_edges.npz',terms=out,pairs=pairs,cost=cost)

if __name__=='__main__':
    work=Path(sys.argv[1]).resolve()
    matrix(work)
    baseline(work)
