"""External dense whole-conductor EFIE and CFIE. No contact thresholds."""
import sys,time,resource
from cases import *
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from combined import system
for case in N:
    for level in (list(map(int,sys.argv[2:])) or range(3)):
        for um in (0,1):
            t,cut,step,f,el=exterior(case,um,level)
            print(case,level,um,len(t),flush=True)
            s=time.perf_counter()
            a,diag=system(t,f,N=1,az=AZ,el=[el],weights=(1.,.5),cond=True)
            wall=time.perf_counter()-s
            assert np.isfinite(a).all()
            np.savez(HERE/f'{case}_{level}_{um}.npz',amp=a,diag=diag,wall_s=wall,
                     el=el,GHz=f,az=AZ,cutoff_mm=cut,step_mm=step,faces=len(t),
                     area_volume=surface_stats(t),
                     edge_mm=np.percentile(1000*np.linalg.norm(t-np.roll(t,1,1),axis=2),[50,100]),
                     peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
