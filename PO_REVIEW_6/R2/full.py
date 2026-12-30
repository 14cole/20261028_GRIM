"""Exterior of two thin shelves, with no contact surfaces, solved independently."""
from body import CASES,AZ,HERE,geometry,np,sys,time,resource
sys.path.insert(0,sys.argv[1])
from combined import system


def exterior(key,spacing):
    a,b,w,h,lip,d,f,el,taper,_=CASES[key]
    assert taper==0
    def seq(start,stop):
        return np.linspace(start,stop,1+int(np.ceil((stop-start)/spacing)))
    x=np.r_[seq(-a,0)[:-1],seq(0,b)]
    y=seq(0,w)
    z=np.r_[seq(0,h-lip)[:-1],h-lip,seq(h,h+d)]
    v=np.stack(np.meshgrid(x,y,z,indexing='ij'),axis=-1)
    cells=(x[:-1,None,None]>=0)|((z[None,None,:-1]>=h-lip)&(z[None,None,:-1]<h))
    cells=np.repeat(cells,len(y)-1,axis=1)
    faces=[]
    for k in range(3):
        for s in (-1,1):
            occupied=np.roll(cells,-s,axis=k)
            occupied.swapaxes(0,k)[0 if s<0 else -1]=False
            ix=np.argwhere(cells&~occupied)
            ix[:,k]+=int(s>0)
            da,db=np.eye(3,dtype=int)[[(k+s)%3,(k-s)%3]]
            ix=ix[:,None,:]+np.array([0*da,da,da+db,db])
            q=v[tuple(ix.transpose(2,0,1))]
            faces.append(q[:,[[0,1,2],[0,2,3]]].reshape(-1,3,3))
    t=np.ascontiguousarray(np.concatenate(faces)/1000)
    def properties(m):
        return (np.linalg.det(m).sum()/6,np.linalg.norm(np.cross(m[:,1]-m[:,0],m[:,2]-m[:,0]),axis=1).sum()/2)
    np.testing.assert_allclose(properties(t),properties(geometry(key,True)),rtol=1.e-12)
    assert len(np.unique(t.reshape(-1,3),axis=0))==len(t)//2+2
    return t

for key in ('F','G'):
    f,el=CASES[key][6:8]
    for n,d in enumerate([6.0,4.0] if key=='F' else [6.0,4.0,3.0]):
        t=exterior(key,d)
        print(key,n,len(t),flush=True)
        assert len(t)<2700
        wall=time.perf_counter()
        a,diag=system(t,f,N=1,az=AZ,el=[el],weights=(1.,.5),cond=True)
        wall=time.perf_counter()-wall
        assert np.isfinite(a).all()
        np.savez_compressed(HERE/f'whole_{key}_{n}.npz',amp=a,diag=diag,wall_s=wall,
                            el=el,GHz=f,az=AZ,triangles=len(t),
                            edge_mm=np.percentile(1000*np.linalg.norm(t-np.roll(t,1,axis=1),axis=2),[50,100]),
                            peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
