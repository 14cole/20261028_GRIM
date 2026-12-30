"""Smooth body of revolution, azimuthal order 6 at fixed nodes."""
from pathlib import Path
import time,sys,resource
import numpy as np
HERE=Path(__file__).resolve().parent
PREV=HERE.parents[1]/'PO_REVIEW_11'
sys.path.insert(1,str(PREV/'R1'))
sys.path.insert(1,str(PREV/'R2'))
import magnetic as mf
MHz=np.r_[9995.,np.arange(9999.,10001.1,.25),10005.]
EL=np.array([-60.,0.,60.])
def magnetic(lib,f,grade):
    k=2*np.pi*f/mf.C0
    p=8
    panels=mf.profile('hull',.82*mf.C0/10,grade)
    N=len(panels)*p
    waves,obs=mf.waves(panels,p,6,k)
    Z=mf.operators(lib,panels,k,6,p,15,11,54)
    A=np.ascontiguousarray(Z[6]).reshape(2*N,2*N)
    del Z
    b=waves[6]
    lu,piv,info=mf.zgetrf(A)
    assert info==0
    sol,info=mf.zgetrs(lu,piv,b)
    assert info==0
    rc,info=mf.zgecon(lu,np.linalg.norm(A,1))
    assert info==0
    residual=np.linalg.norm(A@sol-b)/np.linalg.norm(b)
    term=(-1j*k/(2*np.pi))*np.sum(obs[6]*sol,axis=0).reshape(3,2)
    return dict(amp=term,cond=1/rc,residual=residual,n=N,nodes=panels)

def run(tag,backend):
    values=[]
    for f in MHz:
        t,w=time.process_time(),time.perf_counter()
        v=backend(f/1000)
        v.update(cpu_s=time.process_time()-t,wall_s=time.perf_counter()-w,
            peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
        print(tag,f,v['cpu_s'],v['peak_MiB'],v['cond'],flush=True)
        if values:np.testing.assert_array_equal(values[0]['nodes'],v['nodes'])
        values.append(v)
    data={name:np.stack([row[name] for row in values]) for name in values[0] if name!='nodes'}
    np.savez_compressed(HERE/(tag+'.npz'),MHz=MHz,el=EL,order=6,nodes=values[0]['nodes'],**data)
if __name__=='__main__':
    lib,grade=sys.argv[1:]
    run('M'+grade,lambda f:magnetic(lib,f,int(grade)))
