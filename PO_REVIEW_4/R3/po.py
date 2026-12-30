"""Full angular cuts, constant physical input per approach, with repeat probes."""
import time,resource,csv
from unittest.mock import patch
from taper import *
from experiments import radar_frame_basis

def solve(case,offset,bounces,method,extra=False):
    t,f,el,cut,step=geometry(case,offset)
    if method=='union':t=exterior(case,offset,-1)[0]
    cls={'stock':joints.Joints,'checked':CheckedJoints,'unstable':Taper,'taper':StableTaper,'union':joints.Joints,
         'kept':CheckedJoints,'suppressed':CheckedJoints}[method]
    reach={'kept':.94,'suppressed':1.06}.get(method,1.)
    fs=[1.11,f] if extra else [f]
    wall=time.perf_counter()
    cpu=time.process_time()
    with patch.object(m,'Joints',cls),patch.object(joints,'JOINED',joints.JOINED*reach):
        shape=m.MeshShape(m.to_axis_frame(t))
        assert not shape.open_part_count and shape.part_count==(1 if method=='union' else 2)
        body=m.MeshBody(shape,bounces=bounces)
        d,basis=radar_frame_basis(AZ,[el],90.)
        edges=body.edges_at(fs)
        a=body.fields(d,fs,workers=1,edges=edges)
        scatter=a[:,-1,[0,2,2,1]].reshape(len(AZ),2,2)
        out=np.einsum('nai,nab,nbi->ni',basis,scatter,basis)
    cpu=time.process_time()-cpu
    wall=time.perf_counter()-wall
    z,x,y=edges.middle.T
    use=(abs(x)<1.e-10)&(abs(z-t[...,2].max())<1.e-10)&(abs(edges.along[:,2])>.9999)
    seam=edges.length[use]@edges.share[use]@edges.rungs[:,-1]*1000
    lift=edges.low.height@edges.low.share@edges.rungs[:,-1]*1000
    return out,[case,offset,step,cut,bounces or 'auto',method,extra,len(t),f,el,
                seam,lift,cpu,wall,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024]

def job(case):
    cut=geometry(case,0)[3]
    # 0.5% of the cutoff per increment, with 1 um and endpoint probes.
    offsets=np.sort(np.r_[np.arange(-12,13)*cut*5., -1., 1.])
    stack={}
    for bounce in (1,None):
        for method in ('stock','checked','taper','union','kept','suppressed'):
            for extra in ([False,True] if method in ('stock','checked','taper') else [False]):
                subset=(offsets if bounce==1 and not extra else np.array([0.,1.]))
                result=[]
                for um in subset:
                    out,report=solve(case,um,bounce,method,extra)
                    result.append(out)
                    writer.writerow(report)
                key=method+('_batch' if extra else '')+('_auto' if bounce is None else '')
                amp=np.stack(result)
                stack[key]=amp
                print(case,key,len(amp),'max step',np.max(abs(np.diff(db(amp),axis=0))),
                      'cpu',time.process_time(),flush=True)
                log.flush()
    np.savez(HERE/f'{case}_po.npz',offsets=offsets,az=AZ,**stack)

if __name__=='__main__':
    with (HERE/'po_cost.csv').open('w') as log:
        writer=csv.writer(log,lineterminator='\n')
        writer.writerow('case offset_um step_mm cutoff_mm bounce method batch faces GHz el_deg rim_mm lift_mm cpu_s wall_s peak_MiB'.split())
        for name in N:job(name)
