"""Independent 3D cross-check using the external Round 1 Galerkin kernels."""
from common import *
import time,sys,resource
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import combined as c

def solid(case,n,pitch):
    mer=mesh(path(case),pitch*.001)
    phi=np.arange(n)*2*np.pi/n
    vertices=np.stack([mer[:,0,None]*np.cos(phi),mer[:,0,None]*np.sin(phi),
                       np.tile(mer[:,1,None],(1,n))],axis=-1)
    tris=[]
    for a,b in zip(vertices,vertices[1:]):
        aft,fore=np.roll(a,-1,axis=0),np.roll(b,-1,axis=0)
        if np.any(b!=fore):tris.append(np.stack([a,b,fore],axis=1))
        if np.any(a!=aft):tris.append(np.stack([a,fore,aft],axis=1))
    t=np.round(np.concatenate(tris),14)
    h,r=CASES[case]
    expected=.5*n*np.sin(2*np.pi/n)*(20**2*50+r**2*10)*1.e-9
    np.testing.assert_allclose(np.linalg.det(t).sum()/6,expected,rtol=1.e-10)
    return t

def rotate(t,n):
    # The underlying assembly numbers RWG edges by sorted 11-place vertex keys.
    v,ix=np.unique(t.reshape(-1,3).round(11),axis=0,return_inverse=True)
    co,si=np.cos(2*np.pi/n),np.sin(2*np.pi/n)
    distance,turn=cKDTree(v).query(v@np.array([[co,si,0],[-si,co,0],[0,0,1]]))
    assert distance.max()<3.e-11 and len(np.unique(turn))==len(v)
    ix=ix.reshape(-1,3)
    assert set(map(tuple,np.sort(ix,axis=-1)))==set(map(tuple,np.sort(turn[ix],axis=-1)))
    edges=np.unique(np.sort(np.stack([ix,np.roll(ix,1,axis=1)],2).reshape(-1,2),axis=1),axis=0)
    ids={tuple(q):j for j,q in enumerate(edges)}
    nxt=np.array([ids[tuple(q)] for q in np.sort(turn[edges],axis=1)])
    sign=np.sign(np.diff(turn[edges],axis=1).ravel())
    mid=v[edges].mean(axis=1)
    # Prefer neighboring representatives so each panel is integrated fewer times.
    visit=np.argsort(np.arctan2(mid[:,1],mid[:,0])%(2*np.pi))
    perm=np.zeros(len(edges),np.int32)
    count=len(edges)//n
    k=0
    for j in visit:
        if perm[j]:continue
        k+=1
        a,s=j,1
        for p in range(n):
            assert not perm[a]
            perm[a]=s*(k+p*count)
            s*=sign[a]
            a=nxt[a]
        assert a==j and s==1
    assert k*n==len(edges)
    index=np.argsort(abs(perm)).reshape(n,count)
    return perm,index,np.sign(perm[index])

def radar(az,el):
    # Flatten the two cuts to avoid a redundant azimuth-by-elevation Cartesian grid.
    a,e=np.deg2rad(LOOKS).T
    d=np.stack([np.cos(e)*np.cos(a),np.cos(e)*np.sin(a),np.sin(e)],axis=1)
    h=np.stack([-np.sin(a),np.cos(a),np.zeros(len(d))],axis=1)
    return d,np.cross(h,d),h

c.grid=radar
c.order=rotate

def calculate(case,f,n,pitch,dense=False):
    t=solid(case,n,pitch)
    tic,wall=time.process_time(),time.perf_counter()
    b,cost=c.system(t,f,N=1 if dense else n,az=np.arange(len(LOOKS)),el=[0],weights=(1.,.5),cond=True)
    elapsed=time.process_time()-tic
    diag=dict(case=case,GHz=f,N=n,pitch_mm=pitch,dense=int(dense),triangles=len(t),
              RWG=int(cost[0,1]),max_edge_mm=1.e3*np.linalg.norm(t-np.roll(t,1,axis=1),axis=2).max(),
              rcond_E=cost[0,4],rcond_C=cost[1,4],max_asym=max(cost[:,6]),
              cpu_s=elapsed,wall_s=time.perf_counter()-wall,
              peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    print(diag,flush=True)
    return b[:,:,0,:2],diag

if __name__=='__main__':
    rows=[]
    for dense in [True,False]:
        v,s=calculate('center',3,12,12.,dense)
        rows.append(s)
        if dense:ref=v
        else:
            np.testing.assert_allclose(v,ref,rtol=0,atol=1.e-11)
            print('dense delta',abs(v-ref).max(),np.max(abs(db(v)-db(ref))),flush=True)
            np.savez(HERE/'dense_check.npz',looks=LOOKS,dense=ref,reduced=v)
    for case in CASES:
        for f in FREQ:
            data={}
            for n,pitch in [(24,6.),(48,3.),(64,2.)]:
                v,s=calculate(case,f,n,pitch)
                data[f'n{n}']=v
                rows.append(s)
                write('tri_cost.csv',rows)
            np.savez(HERE/f'tri_{case}_{f}.npz',looks=LOOKS,**data)
