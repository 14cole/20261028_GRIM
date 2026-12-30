"""Trace missing tip segments and check inserted fans on new panels."""
from fixes import *
from motion import U
old=[39,787,851]
fresh=[1280,1296,1312,1328,1344]
FS=np.array([5.,10.])

def insert(t,p,ratio,span):
    """Place an interior vertex in one triangle of every long tip edge."""
    out=t.copy()
    extra=[]
    for j,edge in enumerate(p):
        incident=np.any(np.linalg.norm(t[:,:,None]-edge,axis=3)<1e-11,axis=1).all(axis=1)
        assert incident.sum()==2
        # On a regular fixture, the end panel is the narrow one of the two.
        choices=np.flatnonzero(incident)
        a=t[choices]
        area=np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)
        k=choices[area.argmin()]
        assert np.array_equal(t[k],out[k])
        o=np.argmax(np.linalg.norm(t[k,:,None]-edge,axis=2).min(axis=1))
        v,b,c=np.roll(t[k],-int(o),axis=0)
        h=area.min()/np.linalg.norm(c-b)
        z=ratio*m._NARROW_STRIP*span/h
        assert z<.2
        x=z*v+(1.-z)*(.43*b+.57*c)
        out[k]=[b,c,x]
        extra.extend([[v,b,x],[c,v,x]])
    return np.concatenate([out,np.array(extra)])

def remove(t,p):
    """Recover a fan's unsplit parent from the three triangles sharing its interior vertex."""
    face=np.flatnonzero(np.any(np.linalg.norm(t[:,:,None]-p,axis=3)<1e-11,axis=1).all(axis=1))
    a=t[face]
    area=np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)
    i=face[area.argmin()]
    o=np.argmax(np.linalg.norm(t[i,:,None]-p,axis=2).min(axis=1))
    center,b,c=np.roll(t[i],-int(o),axis=0)
    fan=(t==center).all(axis=2).any(axis=1)
    assert fan.sum()==3
    v=np.unique(t[fan].reshape(-1,3),axis=0)
    opposite=v[~(v[:,None]==np.array([center,b,c])).all(axis=2).any(axis=1)]
    assert len(opposite)==1
    out=t.copy()
    out[i]=[opposite[0],b,c]
    fan[i]=False
    return out[~fan]

def measure():
    poses=[]
    for i in old+fresh:
        t,d,meta=reg.case(i)
        s=m.MeshShape(t)
        for ratio in ([0.] if i in old else [.2,.5,.95,1.25]):
            if i in old:
                bad=tips(s,d,i,meta)
                assert len(bad)==1
                x,ref=t,remove(t,d[bad[0]])
            else:
                ref=t
                x=insert(t,d,ratio,s.extent)
            np.testing.assert_allclose(invariants(x),invariants(ref),rtol=1.e-11,atol=0)
            poses.append((i,d,meta,x,ref,ratio))
    return poses

def fields(s):
    d,p=reg.radar_frame_basis(U,[13.],90.)
    b=m.MeshBody(s)
    h=b.fields(d,FS,workers=1)[:,:,[0,2,2,1]].reshape(len(d),len(FS),2,2)
    return np.einsum('nai,nfab,nbi->nfi',p,h,p)

def run(mode):
    summary=[]
    raw={}
    for i,d,meta,t,ref,ratio in measure():
        cpu,wall=time.process_time(),time.perf_counter()
        z=ref if mode=='parent' else t
        with protect() if mode=='trial' else nullcontext():s=m.MeshShape(z)
        missing=tips(s,d,i,meta)
        if ratio in (0.,.5):
            raw[str(i)]=fields(s)
        for j,p in enumerate(d):
            incident=np.any(np.linalg.norm(s.triangles[:,:,None]-p,axis=3)<1e-11,axis=1).all(axis=1)
            a=s.triangles[incident]
            def degrees(n):return np.rad2deg(np.arccos(np.clip(n[0]@n[1],-1.,1.)))
            height=2*s.area[incident]/np.linalg.norm(a-np.roll(a,1,axis=1),axis=2).max(axis=1)
            summary.append([mode,i,len(z),ratio,j,1000*min(height),1000*s.extent*m._NARROW_STRIP,
                degrees(s.plane_normals[incident]),degrees(s.normals[incident]),int(j in missing),
                len(s.edges),time.process_time()-cpu if j==len(d)-1 else 0.,
                time.perf_counter()-wall if j==len(d)-1 else 0.,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024])
        print(mode,i,ratio,len(missing),flush=True)
    with (HERE/f'corners_{mode}.csv').open('w') as fp:
        w=csv.writer(fp,lineterminator='\n')
        w.writerow('method case triangles ratio tip altitude_mm limit_mm raw_deg smooth_deg missing edges cpu_s wall_s peak_MiB'.split())
        w.writerows(summary)
    np.savez_compressed(HERE/f'corners_{mode}.npz',**raw)
if __name__=='__main__':run(sys.argv[1])
