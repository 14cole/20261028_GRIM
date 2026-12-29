"""Use OPENBLAS_NUM_THREADS=1 python generate.py. Run from this directory."""
from tube import *
from concurrent.futures import ProcessPoolExecutor
az=np.arange(-90,91,dtype=float)
fs=[.75,2.,4.5]
cases={'0':[], 'A':[-20.], 'B':[-18.], 'AB':[-20.,-18.]}
def case(key):
    f,Z,l,c=key
    dest=Path(f'cache/{f}_{Z}_{l}_{c}.npz')
    if dest.exists(): return
    t=time.time()
    prof=shape(l,cases[c])
    F,e,(N,M)=solve_body(prof,f,az,Z,12 if l==1.45 else 16,7 if l==1.45 else 10)
    rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    print(key,'N M',N,M,'rms',e,'s',round(time.time()-t,1),'peakMiB',round(rss),flush=True)
    np.savez(dest,F=F,rms=e,N=N,M=M,rss=rss,seconds=time.time()-t)
if __name__=='__main__':
    Path('cache').mkdir(exist_ok=True)
    with ProcessPoolExecutor(3) as pool:
        list(pool.map(case,[(f,z,l,c) for f in fs for z in [0.,.35]
                            for c in ['AB','A','B','0'] for l in [1.45,1.85]]))
