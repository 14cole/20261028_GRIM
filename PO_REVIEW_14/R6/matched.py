"""Repeat the cone at the original ogive quadrature, with a second drive replay."""
import time,resource,sys
from cone import HERE,Path,geometry,build,test,probes,np

def replay(out):
    t=time.process_time();w=time.perf_counter()
    z=build.whole
    p,i=geometry();M,L=p.shape[:2];h=2*L-1
    k=2*np.pi*10/.299792458
    d,e=z.looks(np.arange(0,90,5),np.array([-60,0,60]))
    b=np.fft.fft(z.drive(p,i,d,e,k,4).reshape(M,h,-1),axis=0)
    diag=[];orders=[]
    for m in range(M//2+1):
        mat=np.memmap(out/'matched.raw',mode='r',dtype=complex,shape=(h,h),offset=16*m*h*h)
        x=z.solve(mat,b[m],diag)
        f=-np.sum(x*b[-m],axis=0)/(M*4*np.pi)
        orders.append(f.reshape(-1,3,2)*(1 if m==0 or m==M//2 else 2))
        del mat
    np.savez_compressed(HERE/'baseline.npz',orders=orders,diag=diag,cpu=time.process_time()-t,
        wall=time.perf_counter()-w,peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    print('18-angle comparison',time.process_time()-t,np.max(diag,0),flush=True)
    return np.array(orders)[:,:3]

if __name__=='__main__':
    out=Path(sys.argv[1])
    build.build(out,'matched',10000.,geometry(),(3,4,6))
    ref=replay(out)
    test.run(out,'matched',geometry(),probes(),ref,HERE)
