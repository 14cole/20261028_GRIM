"""Cross term on a shortened body, 4.5 GHz PEC."""
from generate import *
def task(key):
    span,name,l=key
    dest=Path(f'cache/mixed{span}_{name}_{l}.npz')
    if dest.exists():return
    t=time.time()
    F,e,(N,M)=solve_body(shape(l,cases[name],cut=span*299792458/4.5e9/.0254),
                            4.5,az,0.,12 if l==1.45 else 16,7 if l==1.45 else 10)
    np.savez(dest,F=F,rms=e,N=N,M=M,rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,seconds=time.time()-t)
    print(span,name,l,e,N,M,time.time()-t,flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:
        list(pool.map(task,[(s,c,l) for s in [.5,2.] for c in ['AB','A','B','0'] for l in [1.45,1.85]]))
