"""Test positions and thicknesses close to the confirmation distance. All lengths in mm."""
from replay import *
from nearby7 import trial
from scipy.spatial.transform import Rotation
import warnings

def random_lips(count=72):
    rng=np.random.default_rng(720715)
    for k in range(count):
        a,b,w=rng.uniform([160.,1060.,91.],[720.,1850.,212.])
        f=rng.uniform(1.2,9.8)
        limit=100*m.rungs_of([m.C0/(f*1.e9)])[0].max()
        slope=rng.uniform(-.16,.16)*limit
        step=rng.uniform(.24,1.11)*limit
        gap=[0.,.12,3.5][k%3]
        height=122.
        sizes=[(.016,.05),(.061,.125),(.19,.32)]
        thickness=rng.uniform(*sizes[k//3%3])
        # The second strip sits farther down. It is disjoint from strip 1.
        strips=[(step,gap,thickness)]
        if k%2==1:strips.append((step+.245*limit+1.,0.,.48))
        turn=Rotation.random(random_state=rng).as_matrix()
        origin=rng.uniform(-120.,120.,3)
        meshes=[checks.box([0,0,0],[b,w,height],k%2)]
        for i,(depth,g,t) in enumerate(strips):
            x=checks.box([-a/(i+1),0,height-depth-t],[-g,w,height-depth],(k+i)%2)
            x[...,2]-=slope*(x[...,1]/w-.5)
            meshes.append(x)
        def frame(p):return m.to_axis_frame((np.asarray(p)@turn.T+origin)*.001)
        def vec(p):return m.to_axis_frame(np.asarray(p)@turn.T)
        shape=m.MeshShape(frame(np.concatenate(meshes)))
        assert shape.open_part_count==0 and shape.part_count==len(meshes)
        j=m.MeshBody(shape,bounces=1)._joints
        us=(np.arange(4)+.5)/4
        points=frame([[0.,u*w,height] for u in us])
        into=vec([[0.,0.,-1.],[1.,0.,0.]])
        normals=vec([[-1.,0.,0.],[0.,0.,1.]])
        part=np.array([shape.part[0]])
        # Slab 1 has exact contact normals opposite the queried face. Compare
        # the true triangle normals with the set prepared for scattering.
        true=shape.area_normals/shape.area[:,None]
        front=(shape.part==shape.part[12])&(true@normals[0]<-.99999)
        assert front.sum()==2
        prepared=shape.normals[front]@normals[0]
        face_count=int(np.count_nonzero(prepared<=-.5))
        def ask(freq):
            limit=.1*m.rungs_of([m.C0/(freq*1.e9)])[0].max()
            t0=time.process_time()
            foot,off=j._feet(points[None],into[None],normals[None],np.zeros((1,2)),part,limit)
            return foot[0,:,0]*1e3,off[0,:,0]*1e3,(time.process_time()-t0)/len(us)
        results={}
        for method in ['new','retry','local','raw']:
            with trial(method):
                results[method]=(*ask(f),ask(1.)[0])
        for i,u in enumerate(us):
            first=min([depth+slope*(u-.5) for depth,g,t in strips if g<=j.play*1.e3],default=np.inf)
            target=first if first<=limit else np.inf
            assert target>j.level*1000
            for method,(values,offsets,cpu,batch) in results.items():
                a,best=values[i],batch[i]
                yield dict(case=k,triangles=len(shape.triangles),method=method,fraction=u,GHz=f,parts=len(meshes),
                           prepared_faces=face_count,prepared_dot_min=prepared.min(),prepared_dot_max=prepared.max(),
                           thickness_mm=thickness,step_mm=step,slope_mm=slope,gap_mm=gap,play_mm=j.play*1000,
                           skip_mm=j.level*250,weld_mm=shape.extent*.001,cut_mm=limit,first_mm=first,
                           target_mm=target,found_mm=a,batch_mm=best,reported_gap_mm=offsets[i],cpu_s=cpu,
                           expected=np.isfinite(target),miss=np.isfinite(target) and not np.isfinite(a),
                           wrong_place=np.isfinite(target) and np.isfinite(a) and abs(a-target)>1.e-7,
                           false_hit=not np.isfinite(target) and np.isfinite(a),list_change=(a<=limit)!=(best<=limit))

def short_lips():
    for d in [0.,.05,.1,.2,.4,.49,.50,.6,.65,.8,7.4]:
        CASES['near']=(600,1900,130,52,.15,d,2.8,37.,0.,0)
        for method in ['new','retry','local','raw','union']:
            with trial(method):
                t=body.geometry('near',method=='union')
                shape=m.MeshShape(m.to_axis_frame(t))
                assert shape.open_part_count==0
                b=m.MeshBody(shape,bounces=1)
                with warnings.catch_warnings(record=True) as log:
                    warnings.simplefilter('always')
                    e=b.edges_at([2.8])
                z,x,_=e.middle.T
                rim=(abs(x)<1e-10)&(abs(z-t[...,2].max())<1e-10)&(abs(e.along[:,2])>.9999)
                length=e.length[rim]@e.share[rim]@e.rungs[:,0]
                yield dict(method=method,step_mm=d,triangles=len(shape.triangles),level_mm=b._joints.level*1e3,
                           rim_mm=length*1e3,warning_count=len(log),warning=str(log[0].message) if log else '')

def guard():
    for method in ['new','retry','local','raw']:
        with trial(method):
            t=body.geometry('foil')
            b=m.MeshBody(m.MeshShape(m.to_axis_frame(t)),bounces=1)
            err=''
            where=''
            with np.errstate(invalid='raise'):
                try:b.edges_at([2.8])
                except FloatingPointError as exc:
                    import traceback
                    last=traceback.extract_tb(exc.__traceback__)[-1]
                    err=str(exc)
                    where=f'{Path(last.filename).name} line {last.lineno}'
            yield dict(method=method,case='foil',GHz=2.8,error=err,where=where)

if __name__=='__main__':
    from lips7 import EXTRA
    CASES.update(EXTRA)
    q=pd.DataFrame(guard());print(q,flush=True)
    q.to_csv(HERE/'guard.csv',index=False)
    s=pd.DataFrame(short_lips());print(s.pivot(index='step_mm',columns='method',values='rim_mm'),flush=True)
    s.to_csv(HERE/'short.csv',index=False)
    r=pd.DataFrame(random_lips());r.to_csv(HERE/'pressure.csv',index=False)
    print(r.groupby('method')[['expected','miss','wrong_place','false_hit','list_change']].sum())
