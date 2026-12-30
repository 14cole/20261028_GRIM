"""Reassemble all angular blocks on the fixed 871-interval wall at 10 GHz + 28 kHz."""
from pathlib import Path
from tempfile import TemporaryFile
from unittest.mock import patch
import sys,time,resource
import numpy as np
from scipy.fft import fft
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_12/R3'))
from control import geometry,stream_half,whole

def run(folder):
    whole.library(folder)
    MHz=10000.028
    k=2*np.pi*MHz/299.792458
    p,ix=geometry(56,True)
    M,L=p.shape[:2]
    h=2*L-1
    assert (M,L)==(96,871)
    az=np.arange(0.,90.,5.)
    el=np.array([-60.,0.,60.])
    d,e=whole.looks(az,el)
    cpu=time.process_time()
    wall=time.perf_counter()
    source=whole.matrix
    def high(a,b,c,d,k,r):
        assert r==(2,4,6)
        return source(a,b,c,d,k,(3,4,6))
    with TemporaryFile() as file:
        with patch.object(whole,'matrix',high):
            width=stream_half(file,p,ix,k,h)
        disk=(M//2+1)*width
        built=time.process_time()-cpu
        print('assembled',MHz,L,disk,built,flush=True)
        b=fft(whole.drive(p,ix,d,e,k,4).reshape(M,h,-1),axis=0,overwrite_x=True)
        diag=[]
        fields=np.empty((M//2+1,18,3,2),complex)
        current=np.empty(fields.shape,float)
        for m in range(M//2+1):
            block=np.memmap(file,mode='r',dtype=complex,offset=m*width,shape=(h,h))
            sol=whole.solve(block,b[m],diag)
            value=-np.sum(b[-m]*sol,axis=0)/(M*4*np.pi)
            fields[m]=value.reshape(18,3,2)*(1 if m in (0,M//2) else 2)
            current[m]=np.linalg.norm(sol,axis=0).reshape(18,3,2)
            del block,sol
    t=time.process_time()-cpu
    w=time.perf_counter()-wall
    peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    bare=np.tile(fields.sum(0),(4,1,1))
    print('complete',t,w,peak,np.max(diag,axis=0),flush=True)
    print(10*np.log10(4*np.pi*abs(bare[0])**2),flush=True)
    np.savez_compressed(HERE/'wall.npz',n=56,meridian=L,M=M,panels=M*L,unknowns=M*h,
        bare=bare,orders=fields,current=current,diag=diag,coordinates=p[0],indices=ix[0],cpu_s=t,wall_s=w,
        setup_cpu_s=built,peak_MiB=peak,disk_bytes=disk,az=np.arange(0.,360.,5.),el=el,MHz=MHz,rule=[3,4,6],drive_order=4)

if __name__=='__main__':run(sys.argv[1])
