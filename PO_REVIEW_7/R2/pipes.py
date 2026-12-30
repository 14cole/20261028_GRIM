"""Higher aspect ratio pipe extension of the submitted short pipe test, meshes in meters."""
from replay import *
from nearby7 import trial
from GRIM_Backend.tests.test_assembly_mesh import round_mesh
import resource

def pipe(sides,wall,method,flip=False):
    outer=.1016-.0074/np.cos(np.pi/sides)
    inner=outer-wall*.001
    end=2.3984
    top=[(inner,2.4384),(outer,2.4384)]
    main=[(0.,end),(.1016,end),(.1016,0.),(0.,0.)]
    tube=[*top,(outer,end),(inner,end),top[0]]
    union=[main[0],(inner,end),*top,(outer,end),*main[1:]]
    t=round_mesh(union,sides) if method.startswith('union') else np.concatenate([round_mesh(main,sides),round_mesh(tube,sides)])
    if flip:
        t[...,1]*=-1
        t=t[:,::-1].copy()
    wanted=.5*sides*np.sin(2*np.pi/sides)*(.1016**2*end+(outer**2-inner**2)*.04)
    np.testing.assert_allclose(np.linalg.det(t).sum()/6,wanted,rtol=1e-11)
    m0=m.MeshShape(t)
    assert not m0.open_part_count and m0.part_count==(1 if method.startswith('union') else 2)
    b=m.MeshBody(m0,bounces=1)
    e=b.edges_at([2.8])
    here=(abs(e.middle[:,2]-end)<1.e-6)&(np.linalg.norm(e.middle[:,:2],axis=1)>(.1016-.001)*np.cos(np.pi/sides))
    rim=e.length[here]@e.share[here]@e.rungs[:,0]
    return dict(wall_mm=wall,sides=sides,method=method,triangles=len(t),rim_mm=1000*rim,
                total_mm=2*1000*.1016*sides*np.sin(np.pi/sides),GHz=2.8),b,e

if __name__=='__main__':
    methods=['new','retry','union','union_flip','raw']
    fields={}
    rows=[]
    directions,basis=radar_frame_basis(AZ,[23.],90.)
    for method in methods:
        with trial(method):
            for sides in [12,24,36]:
                for wall in [.075,.150,.18]:
                    start,cpu=time.perf_counter(),time.process_time()
                    info,b,e=pipe(sides,wall,method,method=='union_flip')
                    if sides==24 and wall!=.075:
                        a=b.fields(directions,[2.8],workers=1,edges=e)[:,0,[0,2,2,1]].reshape(len(AZ),2,2)
                        amp=np.einsum('nai,nab,nbi->ni',basis,a,basis)
                        fields[method+'_'+str(round(wall*1000))]=amp
                        info.update(el_deg=23.,cpu_s=time.process_time()-cpu,wall_s=time.perf_counter()-start,
                                    peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
                    rows.append(info)
                    print(info,flush=True)
    pd.DataFrame(rows).to_csv(HERE/'pipes.csv',index=False)
    np.savez_compressed(HERE/'pipes.npz',**fields)
