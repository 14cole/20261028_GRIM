"""New direct EFIE and CFIE on the entire union for each shifted discontinuity."""
import resource,time
from fixtures5 import *
sys.path.insert(0,sys.argv[1])
from combined import system
def full(case,offset,level):
    t,cut,step,f,el=exterior(case,offset,level)
    assert len(t)<=2700
    wall=time.perf_counter()
    a,diag=system(t,f,N=1,az=AZ,el=[el],weights=(1.,.5),cond=True)
    wall=time.perf_counter()-wall
    assert np.isfinite(a).all()
    name=HERE/f'whole_{case}_{offset}_{level}.npz'
    np.savez(name,amp=a,diag=diag,wall_s=wall,
             el=el,GHz=f,az=AZ,cutoff_mm=cut,step_mm=step,faces=len(t),
             area_volume=surface_stats(t),
             edge_mm=np.percentile(1000*np.linalg.norm(t-np.roll(t,1,axis=1),axis=2),[50,100]),
             peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    print(name.name,len(t),wall,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,flush=True)
for c in ['B','D','E']:
    for off in sorted({STARTS[c],STARTS[c]+1,*([0,1] if c=='E' else [])}):
        for j in (1,2 if c=='E' else 3):
            full(c,off,j)
