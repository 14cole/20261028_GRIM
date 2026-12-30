"""Solve a single paired azimuthal order on the smooth hull with the R1 MFIE."""
from pathlib import Path
import ctypes as ct
import sys,time,resource
import numpy as np
from scipy.linalg.lapack import zgetrf,zgetrs,zgecon
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R1'))
from magnetic import waves,profile,C0,gl

def one(lib,f,m=9):
    t,w=time.process_time(),time.perf_counter()
    k=2*np.pi*f/C0
    panels=profile('hull',.82*C0/10,12)
    p=8
    n=p*len(panels)
    b,obs=waves(panels,p,m,k)
    raw=np.empty((n,n,2,2),np.complex128)
    ptr=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS')
    fn=ct.CDLL(str(Path(lib).resolve())).one_order
    fn.argtypes=[ct.c_double,ct.c_int,ct.c_int,ct.c_int,ptr,ct.c_int,ptr,
        ct.c_int,ptr,ct.c_int,ptr,np.ctypeslib.ndpointer(np.complex128,flags='C_CONTIGUOUS')]
    if fn(k,m,54,len(panels),panels,p,gl(p),15,gl(15),11,gl(11),raw)!=0:
        raise RuntimeError('Invalid input to angular kernel')
    A=raw.transpose(0,2,1,3).copy().reshape(2*n,2*n)
    del raw
    lu,piv,info=zgetrf(A)
    assert info==0
    sol,info=zgetrs(lu,piv,b[m])
    assert info==0
    rc,info=zgecon(lu,np.linalg.norm(A,1))
    assert info==0
    residual=np.linalg.norm(A@sol-b[m])/np.linalg.norm(b[m])
    amp=(-1j*k/(2*np.pi))*np.sum(obs[m]*sol,axis=0).reshape(3,2)
    stats=dict(cpu_s=time.process_time()-t,wall_s=time.perf_counter()-w,
        peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,residual=residual,cond=1/rc)
    print(f,m,stats,flush=True)
    np.savez_compressed(HERE/f'one_{f:g}.npz',GHz=f,m=m,n=n,panels=panels,amp=amp,**stats)

if __name__=='__main__':one(sys.argv[1],float(sys.argv[2]))
