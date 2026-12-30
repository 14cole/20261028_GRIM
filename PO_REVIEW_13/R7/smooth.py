"""One-frequency smooth ±6 comparison, using the R2 operators."""
from pathlib import Path
import sys,time,resource
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R2'))
from modes import magnetic,EL
from ghost import both

def timed(fn,*args):
    t,w=time.process_time(),time.perf_counter()
    result=fn(*args)
    timing=[time.process_time()-t,time.perf_counter()-w,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024]
    print(fn.__name__,timing,flush=True)
    return result,timing

def main(lib):
    f=10000.028
    m16,mt=timed(magnetic,lib,f/1000,16)
    (c12,e12),gt=timed(both,f/1000,12)
    fields=[c12,e12,m16]
    d={key:np.stack([v[key] for v in fields]) for key in ['amp','cond','residual','n']}
    np.testing.assert_array_equal(c12['nodes'],e12['nodes'])
    np.savez_compressed(HERE/'peak.npz',MHz=f,order=6,el=EL,method=['C12','E12','M16'],
        t_magnetic=mt,t_ghost=gt,**d)
    print('C12, E12, M16',d['amp'],d['cond'],flush=True)
if __name__=='__main__':main(sys.argv[1])
