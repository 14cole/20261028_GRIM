"""Put a new coplanar interior point next to each first outer edge, leaving both endpoints fixed."""
from geometry import *
sys.path.insert(0,str(HERE.parent/'R2'))
from regressions import radar_frame_basis
def extra(t,tips,meta):
    triangles=list(t)
    for a,b in tips[::2]:
        use=(t==a).all(axis=-1)&(np.roll(t,-1,axis=1)==b).all(axis=-1)
        idx,v=np.argwhere(use).T
        if not len(idx):continue
        k,j=idx[0],v[0]
        c=t[k,(j+2)%3]
        alt=np.linalg.norm(np.cross(b-a,c-a))/np.linalg.norm(b-a)
        u=.4*m._NARROW_STRIP*meta['length_m']/alt
        assert 0<u<.5
        p=(1-u)*.5*(a+b)+u*c
        triangles[k]=np.array([a,b,p])
        triangles.extend([[b,c,p],[c,a,p]])
    alt=np.array(triangles)
    def area(x):return np.linalg.norm(np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0]),axis=1).sum()
    assert abs(area(alt)-area(t))<1e-11
    assert abs(np.linalg.det(alt).sum()-np.linalg.det(t).sum())<1e-11
    return alt

def fields(shape):
    d,basis=radar_frame_basis(az,el,90.)
    s=m.MeshBody(shape).fields(d,[3.],workers=1)
    a=s[:,:,[0,2,2,1]].reshape(len(d),1,2,2)
    return np.einsum('nai,nfab,nbi->nfi',basis,a,basis).reshape(len(az),len(el),2)

az=np.arange(0.,360.,12.)
el=[13.]
if __name__=='__main__':
    with (HERE/'subdivision.csv').open('w') as file:
        for i in range(1200,1280,2):
            t,tips,_,_,info=fixture(i)
            modified=extra(t,tips,info)
            targets=m.to_axis_frame(tips)
            responses=[]
            for alt,x in enumerate([t,modified]):
                for trial in [0,1]:
                    start=time.perf_counter()
                    with patch.object(m.MeshShape,'_straighten',protected if trial else m.MeshShape._straighten):
                        shape=m.MeshShape(m.to_axis_frame(x))
                    def dist(edges):
                        return abs(edges[None]-targets[:,None]).max(axis=(2,3))
                    e=shape.edges
                    miss=(np.minimum(dist(e),dist(e[:,::-1])).min(axis=1)>1e-6*info['length_m']).sum()
                    y=dict(case=i,family=info['family'],subdivided=alt,trial=trial,faces=len(x),n=len(tips),
                        missing=miss,all_raw=len(e),shape_s=time.perf_counter()-start,field_s='')
                    if i in [1200,1216]:
                        start=time.perf_counter()
                        responses.append(fields(shape))
                        y.update(field_s=time.perf_counter()-start)
                    y.update(peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
                    if not file.tell():
                        w=csv.DictWriter(file,fieldnames=list(y),lineterminator='\n')
                        w.writeheader()
                    w.writerow(y)
                    file.flush()
            if responses:
                amp=np.stack(responses)[[0,2,1,3]]
                np.savez(HERE/f'split_{i}.npz',amp=amp,az=az,el=el)
                print(i,np.max(abs(20*np.log10(abs(amp[1::2]/amp[::2]))),axis=(1,2,3)),flush=True)
