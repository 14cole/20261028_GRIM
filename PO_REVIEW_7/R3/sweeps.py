"""Replicate selected 5 GHz mirror discrepancies on complete azimuth cuts."""
import sys,time,resource
from trial import old,body,settings,HERE
from cases import *

def sweep(method):
    results={}
    # Include every 5 degrees plus both exact development directions and close neighbors.
    az=np.unique(np.r_[np.arange(0,360,5),[160.9,161.,161.1,212.9,213.,213.1]])
    with settings(method):
        for i in DEV:
            t=old.fixture(i)[0]
            start=time.process_time()
            wall=time.perf_counter()
            for label,xyz,angles in [('base',t,az),('mirror',t*[-1,1,1],180-az)]:
                b=body(xyz,method)
                results[f'{i}_{label}']=old.fields(b,angles,np.array([5.]))[:,0]
                del b
            results[f'{i}_cpu_s']=time.process_time()-start
            results[f'{i}_wall_s']=time.perf_counter()-wall
            results[f'{i}_peak_MiB']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
            print(method,i,results[f'{i}_cpu_s'],flush=True)
    np.savez_compressed(HERE/f'sweep_{method}.npz',az_deg=az,**results)
    old.origin()

if __name__=='__main__':sweep(sys.argv[1])
