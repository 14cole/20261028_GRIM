"""Check the imaginary part of the projected EFIE with a plane-wave Gram matrix."""
import numpy as np
from scipy.special import roots_legendre
from pathlib import Path
import time,sys,resource
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R1'))
import field
from field import whole
def radiation(p,ix,k,n,shift,g):
    s,w=roots_legendre(n)
    L=p.shape[1]
    alpha=2*np.pi*6/96
    # Project the test plane wave in the same bisector convention as R1.
    v=np.exp(-1j*alpha*np.arange(96))
    out=[]
    for start in range(0,n,10):
        el=np.rad2deg(np.arcsin(s[start:start+10]))
        d,e=whole.looks(np.array([shift]),el)
        b=whole.drive(p,ix,d,e,k,g).reshape(96,2*L-1,-1)
        q=np.tensordot(v,b,axes=1)
        q[:L]*=1j*np.exp(.5j*alpha)
        out.append(q)
        if start%100==0:print('nodes',start,'CPU',time.process_time(),flush=True)
    b=np.column_stack(out)*np.sqrt(np.repeat(w,2))[None,:]
    return k/(8*np.pi*96)*(b@b.conj().T)

def run(root,n,shift,g):
    p,i,lo,hi=field.geo()
    k=2*np.pi*10/.299792458
    c,w=time.process_time(),time.perf_counter()
    R=radiation(p,i,k,n,shift,g)
    cpu,wall=time.process_time()-c,time.perf_counter()-w
    imag=whole.relative(R.real,R)
    print('imaginary residue',imag,flush=True)
    assert imag<1.e-9
    np.save(Path(root)/f'rad{n}.npy',R.real)
    print('CPU',cpu,'wall',wall)
    np.savez_compressed(HERE/f'rule{n}.npz',nodes=n,shift=shift,order=g,cpu=cpu,wall=wall,
        imag=imag,MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]),float(sys.argv[3]),int(sys.argv[4]))
