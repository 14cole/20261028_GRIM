"""Fixed-geometry, bare, quadrilateral EFIE scan with harmonic diagnostics."""
from pathlib import Path
import resource,sys,time
import numpy as np
from scipy.fft import fft
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_9/R1'))
import whole

def solve(path,n,f,high,sweep):
    whole.library(path)
    M=96
    p,i,*_=whole.make(n,M)
    az=np.arange(0,90,5)
    el=np.array([-60,0,60])
    if sweep:
        az=np.array([0])
        el=np.r_[np.arange(-66,-53.9,.5),np.arange(54,66.1,.5)]
    d,e=whole.looks(az,el)
    rule=(3,5,8) if high else (2,4,6)
    k=2*np.pi*f/.299792458
    L=p.shape[1]
    h=2*L-1
    cpu=time.process_time()
    wall=time.perf_counter()
    # The body-only path in PO_REVIEW_9/R1/whole.run, retaining every mode.
    A=whole.matrix(p[0],i[0],p,i,k,rule).reshape(h+L,M,h)
    A[:L]+=np.roll(A[h:],-1,axis=1)
    A=fft(A[:h],axis=1,overwrite_x=True)
    b=fft(whole.drive(p,i,d,e,k,4).reshape(M,h,-1),axis=0,overwrite_x=True)
    diag=[];sym=[];modes=[]
    for m in range(M):
        block=A[:,(-m)%M]
        sym.append(whole.relative(block,A[:,m].T))
        x=whole.solve(block,b[m],diag)
        modes.append(-np.einsum('ij,ij->j',b[-m],x)/(M*4*np.pi))
    cpu=time.process_time()-cpu
    wall=time.perf_counter()-wall
    peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    modes=np.asarray(modes).reshape(M,len(az),len(el),2)
    bare=modes.sum(0)
    if not sweep:
        bare=np.tile(bare,(4,1,1))
        az=np.arange(0,360,5)
    print(n,f,high,'CPU',cpu,'wall',wall,'peak',peak,'checks',np.max(diag,axis=0),np.max(sym),flush=True)
    label="sweep" if sweep else "shell"
    np.savez_compressed(HERE/f'{label}_{n}_{f:g}{"_high" if high else ""}.npz',
                  bare=bare,modes=modes,diag=diag,symmetry=sym,rule=rule,
                  cpu_s=cpu,wall_s=wall,peak_MiB=peak,
                  GHz=f,M=M,n=n,panels=L*M,meridian=L,unknowns=2*M*L-M,
                  coordinates=p[0],az=az,el=el)
if __name__=='__main__':
    solve(sys.argv[1],int(sys.argv[2]),float(sys.argv[3]),"high" in sys.argv[4:],"sweep" in sys.argv[4:])
