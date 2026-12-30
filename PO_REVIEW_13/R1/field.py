"""Complex angle-pair contribution and condition of the bare wall."""
from pathlib import Path
import sys,ctypes as ct,resource,time
import numpy as np
from scipy.fft import fft
HERE=Path(__file__).resolve().parent
R12=HERE.parents[1]/'PO_REVIEW_12'
sys.path.insert(0,str(R12/'R1'))
import stream
from stream import whole
def geo():
    wall,ix=stream.make(32,16,56)[:2]
    assert wall.shape[:2]==(96,871)
    p=wall[0,:,0,2]
    lo=np.where(p==.254)[0].item()
    hi=np.where(p==1.8288)[0].item()
    r=wall[0,lo:hi].copy()
    r[:,:,2]-=r[:,:1,2]
    np.testing.assert_allclose(r,np.broadcast_to(r[0],r.shape),atol=1.e-14,rtol=0)
    return np.ascontiguousarray(wall),ix,lo,hi

def matrix(lib,wall,lo,hi,k,rule,m=6):
    L=wall.shape[1]
    fn=ct.CDLL(str(Path(lib).resolve())).projected
    I=ct.c_int
    fn.argtypes=[ct.c_void_p,I,I,I,I,ct.c_double,I,I,I,ct.c_void_p]
    fn.restype=None
    z=np.zeros((2*L-1,2*L-1),complex)
    fn(wall.ctypes.data,L,lo,hi,m,k,*rule,z.ctypes.data)
    return z

def drive(wall,ix,k,m,az):
    d,e=whole.looks(az,np.array([-60,0,60]))
    L=wall.shape[1]
    b=fft(whole.drive(wall,ix,d,e,k,4).reshape(96,2*L-1,-1),axis=0)
    b[m,:L]*=1j*np.exp(1j*np.pi*m/96)
    b[-m,:L]*=-1j*np.exp(-1j*np.pi*m/96)
    return b[m].copy(),b[-m].copy()

def solve(z,b,c):
    diag=[]
    x=whole.solve(z,b,diag)
    y=-2*np.sum(c*x,0)/(96*4*np.pi)
    return y.reshape(-1,3,2),diag[0],np.linalg.norm(x,axis=0).reshape(-1,3,2)
def run(lib,order,freq,aux=None):
    t,w=time.process_time(),time.perf_counter()
    wall,ix,lo,hi=geo()
    k=2*np.pi*freq/299.792458
    rule=[int(x) for x in order]
    Z=matrix(lib,wall,lo,hi,k,rule)
    print('matrix',order,freq,time.process_time()-t,flush=True)
    if aux:np.save(Path(aux)/f'm{order}_{freq:.10g}.npy',Z)
    az=np.arange(0,90,5) if freq==10000 else np.array([0])
    b,c=drive(wall,ix,k,6,az)
    y,diag,current=solve(Z,b,c)
    y=np.tile(y,(4,1,1)) if len(az)>1 else y
    data=dict(MHz=freq,order=rule,amp=y,current=current,diag=diag,sym=whole.relative(Z,Z.T),
        elapsed=time.perf_counter()-w,cpu=time.process_time()-t,MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    output=Path(aux) if aux and freq==10000 and Path.cwd().name=='R7' else (HERE if freq==10000 else HERE.parent/'R7')
    np.savez_compressed(output/f'p{order}_{freq:.10g}.npz',**data)
    print('complete',order,freq,data['cpu'],data['MiB'],diag,data['sym'],y[0,-1],flush=True)
    if freq==10000 and order in ['246','346','358']:
        p=R12/('R3/frozen56.npz' if order=='246' else 'R9/346.npz' if order=='346' else 'R6/order.npz')
        h=np.load(p)['bare_modes' if order=='358' else 'orders'][6]
        print('vs archived',h[0,-1],np.max(abs(h-y[:18])),flush=True)
if __name__=='__main__':run(sys.argv[1],sys.argv[2],float(sys.argv[3]),sys.argv[4] if len(sys.argv)>4 else None)
