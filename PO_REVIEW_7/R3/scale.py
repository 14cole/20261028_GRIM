"""Compare in-memory mirror trials against the Round 6 whole-vehicle references."""
import sys,time,resource
import numpy as np
from trial import old,body,settings,HERE
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_6/R5'))
import vehicle as g

def solve(key,method):
    triangles=g.exterior(key,4)
    freq=np.array([3.,5.])
    d,P=old.radar_frame_basis(g.AZ,g.EL,90.)
    with settings(method):
        clock=time.perf_counter()
        start=time.process_time()
        b=body(triangles,method)
        y=b.fields(d,freq,workers=1)
        full=y[:,:,[0,2,2,1]].reshape(len(d),len(freq),2,2)
        a=np.einsum('nai,nfab,nbi->nfi',P,full,P).reshape(len(g.AZ),len(g.EL),2,2)
        elapsed=time.perf_counter()-clock
        cpu=time.process_time()-start
        np.savez_compressed(HERE/f'scale_{key}_{method}.npz',amp=a,triangles=len(triangles),
                              cpu_s=cpu,wall_s=elapsed,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
        print(key,method,cpu,elapsed,flush=True)
    old.origin()

if __name__=='__main__':solve(*sys.argv[1:3])
