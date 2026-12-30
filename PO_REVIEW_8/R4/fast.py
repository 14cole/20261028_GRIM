"""Lower-cost external solver. A current path at every real root is retained."""
from pathlib import Path
import sys,time,resource,importlib
import numpy as np
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
sys.path.insert(0,str(REPO/'PO_REVIEW_7/R5'))
import fixed
import direct_sector as ds
import inspect
# Keep the boundary of each index sector off geometric midpoints.
exec(inspect.getsource(ds.fundamental).replace("deg2rad(33)","deg2rad(33.137)"),vars(ds))

def short(shape,n,f,offset=0,high=False):
    g=importlib.reload(ds.geo)
    if shape=='series':
        g.CASES[shape]=(4,[(p,h,a+offset,b+offset,m) for p,h,a,b,m in g.CASES['quad'][1]])
    if shape=='offset':
        import mix
        return mix.solve(shape,n,f,M=8,quality=int(high))
    g.CASES['full']=g.CASES[shape]
    return fixed.compress.run(n,f,8,cap2=4,accurate=high)

def run(shape,n,f,high=False):
    if shape=='full':
        fixed.HERE=HERE
        normal=fixed.compress.run
        def cheap(n,f,M,**kwargs):
            kwargs['cap2']=12
            kwargs['accurate']=high
            return normal(n,f,16,**kwargs)
        fixed.compress.run=cheap
        fixed.solve(n,f,8,'high' if high else 'reduced')
    else:
        start=time.process_time(),time.perf_counter()
        v=short(shape,n,f,high=high)
        if high:shape+='high'
        np.savez_compressed(HERE/f'{shape}_{n}_{f}.npz',**v,elapsed=time.perf_counter()-start[1],
                          used=time.process_time()-start[0],rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)

if __name__=='__main__':run(sys.argv[2],*map(int,sys.argv[3:5]),high=len(sys.argv)>5)
