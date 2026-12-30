"""Reassemble the same quadrilateral EFIE by slabs with harmonic blocks on disk."""
import sys,time,resource
from tempfile import TemporaryFile
from pathlib import Path
import numpy as np
from scipy.fft import fft
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from shell import whole

def assemble(stream,p,i,k,h,rule):
    M,L=p.shape[:2]
    unit=h*h*16
    stream.truncate(M*unit)
    for lo in range(0,L,96):
        panels=slice(lo,lo+96)
        # Give the receiver edges in the slab contiguous local numbers.
        idx=i[0,panels]
        ids=np.unique(abs(idx))
        ids=ids[ids>0]
        loc=np.sign(idx)*(np.searchsorted(ids,abs(idx))+1)
        raw=whole.matrix(p[0,panels],loc,p,i,k,rule).reshape(len(ids),M,h)
        pos=ids-1
        inside=pos<h
        count=inside.sum()
        assert inside[:count].all()
        rows=pos[:count]
        # As in whole.run, shift the contribution of the right panel edge.
        wrapped=pos[count:]-h
        order=np.searchsorted(rows,wrapped)
        np.testing.assert_array_equal(rows[order],wrapped)
        raw[order]+=np.roll(raw[count:],-1,axis=1)
        a=fft(raw[:count],axis=1,overwrite_x=True)
        # A shared axial edge can receive a contribution from two slabs.
        for m in range(M):
            view=np.memmap(stream,mode='r+',dtype=complex,offset=m*unit,shape=(h,h))
            view[rows]+=a[:,m]
            del view
        del a,raw
    return unit

def run(path,n,f):
    whole.library(path)
    M=96
    p,i,*_=whole.make(n,M)
    L=p.shape[1]
    h=2*L-1
    az=np.arange(0,90,5)
    el=np.array([-60,0,60])
    d,e=whole.looks(az,el)
    k=2*np.pi*f/.299792458
    rule=(2,4,6)
    cpu=time.process_time()
    wall=time.perf_counter()
    with TemporaryFile() as stream:
        unit=assemble(stream,p,i,k,h,rule)
        print('Assembled',M*unit,'bytes in',time.process_time()-cpu,'CPU seconds',flush=True)
        b=fft(whole.drive(p,i,d,e,k,4).reshape(M,h,-1),axis=0,overwrite_x=True)
        diag=[];sym=[];modes=[]
        for m in range(M):
            block=np.memmap(stream,mode='r',dtype=complex,offset=((-m)%M)*unit,shape=(h,h))
            other=np.memmap(stream,mode='r',dtype=complex,offset=m*unit,shape=(h,h))
            sym.append(whole.relative(block,other.T))
            x=whole.solve(block,b[m],diag)
            modes.append(-np.einsum('ij,ij->j',b[-m],x)/(M*4*np.pi))
            del other,block
    cpu=time.process_time()-cpu
    wall=time.perf_counter()-wall
    peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    modes=np.asarray(modes).reshape(M,18,3,2)
    bare=np.tile(modes.sum(0),(4,1,1))
    print(n,f,'CPU',cpu,'wall',wall,'peak',peak,'checks',np.max(diag,axis=0),np.max(sym),flush=True)
    if n==20:
        with np.load(HERE.parent/f'shell_20_{f:g}.npz') as ref:
            np.testing.assert_allclose(modes,ref['modes'],rtol=1.e-9,atol=1.e-12)
    np.savez_compressed(HERE/f'slab_{n}_{f:g}.npz',bare=bare,modes=modes,diag=diag,symmetry=sym,rule=rule,
                cpu_s=cpu,wall_s=wall,peak_MiB=peak,disk_bytes=M*unit,GHz=f,M=M,n=n,panels=L*M,
                meridian=L,unknowns=M*h,coordinates=p[0],az=np.arange(0,360,5),el=el)
if __name__=='__main__':
    run(sys.argv[1],int(sys.argv[2]),float(sys.argv[3]))
