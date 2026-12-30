"""External regression. Import the selected application from a scratch archive only."""
from pathlib import Path
import csv,os,sys,resource,time
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
OUT=HERE/'evidence'
OUT.mkdir(exist_ok=True)
APP=Path(os.environ['GRIM_ROOT']).resolve()
assert APP!=REPO
sys.path[:0]=[str(REPO/'PO_REVIEW_3/R2'),str(REPO/'PO_REVIEW_3/R5')]
import regressions as checks
from experiments import AZ,BLIND,OFFSETS,geometry,db,np
from ghost_backend.assembly.fields import radar_frame_basis
m=checks.m

def origin():
    assert m.Joints.__module__=='GRIM_Backend.po.calculation.joints'
    for name,mod in list(sys.modules.items()):
        if name.split('.')[0] in ('GRIM_Backend','ghost_backend') and getattr(mod,'__file__',None):
            assert Path(mod.__file__).resolve().is_relative_to(APP),(name,mod.__file__,APP)
origin()

def run(t,az,el,f,bounce=1):
    cpu,wall=time.process_time(),time.perf_counter()
    shape=m.MeshShape(m.to_axis_frame(t))
    assert not shape.open_part_count
    body=m.MeshBody(shape,bounces=bounce)
    direction,basis=radar_frame_basis(az,[el],90.)
    edges=body.edges_at(f)
    fields=body.fields(direction,f,workers=1,edges=edges)
    scatter=fields[:,:,[0,2,2,1]].reshape(len(az),len(f),2,2)
    amp=np.einsum('nai,nfab,nbi->nfi',basis,scatter,basis)
    return db(amp),edges,(time.process_time()-cpu,time.perf_counter()-wall,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)

def tabulate(name,source):
    def output(suffix,columns):
        f=(OUT/(name+'_'+suffix+'.csv')).open('w')
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(columns.split())
        return f,writer
    f1,levels=output('levels','case triangles GHz az_deg el_deg pol standalone_dBsm grouped_dBsm delta_dB depth_dB')
    f2,cost=output('cost','case triangles el_deg bounces target_GHz list_GHz upper_rim_mm step_mm cpu_s wall_s peak_MiB')
    with f1,f2:
        for label,t,f,el,az,batch,bounce in source:
            values=[]
            for ff in [[f],batch]:
                y,e,c=run(t,az,el,ff,bounce)
                k=ff.index(f)
                values.append(y[:,k])
                z,x,_=e.middle.T
                rim=(abs(x)<1e-10)&(abs(z-t[:24,:,2].max())<1e-10)&(abs(e.along[:,2])>.9999)
                w=e.rungs[:,k]
                length=e.length[rim]@e.share[rim]@w
                height=e.low.height@e.low.share@w
                cost.writerow([label,len(t),el,str(bounce or 'auto'),f,'/'.join(map(str,ff)),
                               length*1000,height*1000,*c])
            a,b=values
            for (j,k),v in np.ndenumerate(a):
                levels.writerow([label,len(t),f,az[j],el,('VV','HH')[k],v,b[j,k],b[j,k]-v,a[:,k].max()-v])
            f1.flush();f2.flush()
            print(label,el,np.max(abs(a-b)),(abs(a-b)>3).sum(),flush=True)
    origin()
