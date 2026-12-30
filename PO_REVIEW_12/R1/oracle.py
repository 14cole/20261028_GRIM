"""Dense direct reference for the short, deliberately coarse 10 GHz control."""
from geometry import HERE,incidence,physical,mesh
import sys,time
import numpy as np
import whole

def direct(p,i,k,rule,d,e):
    a=whole.matrix(p,i,p,i,k,rule)
    b=whole.drive(p,i,d,e,k,g=4)
    diag=[]
    x=whole.solve(a,b,diag)
    amp=-np.einsum('ij,ij->j',b,x)/(4*np.pi)
    return amp.reshape(72,3,2),x,diag[0],whole.relative(a,a.T)

def run(path):
    whole.library(path)
    model=mesh.make(2,96,False,compact=True,radial=2)
    p,i,ids,mapped,_=physical(model)
    wall=model[0].reshape(-1,4,3)
    wi,_,_=incidence(wall)
    az=np.arange(0,360,5)
    el=np.array([-60,0,60])
    d,e=whole.looks(az,el)
    f=10
    k=2*np.pi*f/.299792458
    rule=(2,4,6)
    t=time.process_time()
    w=time.perf_counter()
    amp,x,adiag,asym=direct(p,i,k,rule,d,e)
    phys=x[abs(mapped)-1]*np.sign(mapped)[:,:,None]
    roots=np.fft.fft(phys,axis=0)
    bare,_,bdiag,bsym=direct(wall,wi,k,rule,d,e)
    stats=dict(cpu_s=time.process_time()-t,wall_s=time.perf_counter()-w,
        peak_MiB=whole.rss(),diag=np.array([adiag,bdiag]),symmetry=np.array([asym,bsym]))
    print(stats,flush=True)
    np.savez_compressed(HERE/'oracle.npz',amp=amp,bare=bare,roots=roots,root_ids=ids,root_physical=phys,
        az=az,el=el,GHz=f,panels=len(p),unknowns=abs(i).max(),rule=rule,drive_order=4,**stats)
if __name__=='__main__':run(sys.argv[1])
