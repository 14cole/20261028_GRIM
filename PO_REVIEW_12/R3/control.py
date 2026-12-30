"""Bare independent controls for the frozen aft section and globally refined meshes."""
import sys,time,resource
from tempfile import TemporaryFile
from pathlib import Path
import numpy as np
from scipy.fft import fft
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_9/R1'))
import mesh,whole

def geometry(n,frozen):
    line=mesh.profile(n)[0]
    aft=mesh.profile(32)[0]
    if frozen=='cylinder':
        line=np.concatenate([aft[aft[:,1]<=.254],line[(line[:,1]>.254)&(line[:,1]<=1.8288)],aft[aft[:,1]>1.8288]])
    elif frozen=='ogive':
        line=np.concatenate([aft[aft[:,1]<=1.8288],line[line[:,1]>1.8288]])
    elif frozen:
        line=np.concatenate([aft[aft[:,1]<=.254],line[line[:,1]>.254]])
        if frozen=='aft':
            lo=mesh.profile(32)[1]
            hi=lo+32
            ids=np.r_[0:lo-1,hi+1:68]
            line=np.insert(line,ids+1,(line[ids]+line[ids+1])/2,axis=0)
            assert len(line)==906
    assert np.count_nonzero(line[:,1]==.254)==1
    return mesh.strip(line,96,10.125)

def stream_half(file,p,i,k,h):
    M,L=p.shape[:2]
    width=h*h*16
    file.truncate((M//2+1)*width)
    for lo in range(0,L,96):
        cut=slice(lo,lo+96)
        original=i[0,cut]
        ids=np.unique(abs(original))
        ids=ids[ids>0]
        ix=np.sign(original)*(1+np.searchsorted(ids,abs(original)))
        raw=whole.matrix(p[0,cut],ix,p,i,k,(2,4,6)).reshape(len(ids),M,h)
        pos=ids-1
        n=(pos<h).sum()
        rows=pos[:n]
        other=pos[n:]-h
        ix0=np.searchsorted(rows,other)
        np.testing.assert_array_equal(rows[ix0],other)
        raw[ix0]+=np.roll(raw[n:],-1,axis=1)
        coeff=fft(raw[:n],axis=1,overwrite_x=True)
        for order in range(M//2+1):
            view=np.memmap(file,mode='r+',dtype=complex,offset=order*width,shape=(h,h))
            view[rows]+=coeff[:,-order]
            del view
        del coeff,raw
    return width

def calculate(folder,n,frozen):
    whole.library(folder)
    p,ix=geometry(n,frozen)
    M,L=p.shape[:2]
    h=2*L-1
    az=np.arange(0.,90.,5.)
    el=np.array([-60.,0.,60.])
    d,e=whole.looks(az,el)
    k=2*np.pi*10/.299792458
    cpu=time.process_time()
    wall=time.perf_counter()
    with TemporaryFile() as file:
        width=stream_half(file,p,ix,k,h)
        disk=(M//2+1)*width
        built=time.process_time()-cpu
        print('assembled',n,frozen,L,disk,built,flush=True)
        b=fft(whole.drive(p,ix,d,e,k,4).reshape(M,h,-1),axis=0,overwrite_x=True)
        diag=[]
        fields=np.empty((M//2+1,18,3,2),complex)
        for order in range(M//2+1):
            block=np.memmap(file,mode='r',dtype=complex,offset=order*width,shape=(h,h))
            sol=whole.solve(block,b[order],diag)
            value=-np.sum(b[-order]*sol,axis=0)/(M*4*np.pi)
            fields[order]=value.reshape(18,3,2)*(1 if order in (0,M//2) else 2)
            del block,sol
    t=time.process_time()-cpu
    w=time.perf_counter()-wall
    peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    bare=np.tile(fields.sum(0),(4,1,1))
    print('done',n,frozen,L,disk,t,w,peak,np.max(diag,axis=0),flush=True)
    print(10*np.log10(4*np.pi*abs(bare[0])**2),flush=True)
    label=frozen if isinstance(frozen,str) else ('frozen' if frozen else 'uniform')+str(n)
    np.savez_compressed(HERE/f'{label}.npz',n=n,frozen=frozen,meridian=L,M=M,panels=M*L,unknowns=M*h,
         bare=bare,orders=fields,diag=diag,coordinates=p[0],indices=ix[0],cpu_s=t,wall_s=w,setup_cpu_s=built,
         peak_MiB=peak,disk_bytes=disk,az=np.arange(0.,360.,5.),el=el,GHz=10.,rule=[2,4,6],drive_order=4)

if __name__=='__main__':
    tag=sys.argv[3]
    assert tag in ('frozen','uniform','cylinder','ogive','aft')
    calculate(sys.argv[1],int(sys.argv[2]),dict(frozen=True,uniform=False).get(tag,tag))
