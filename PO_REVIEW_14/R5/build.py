"""Reassemble electric blocks on the unchanged bare wall in temporary storage."""
from pathlib import Path
from unittest.mock import patch
import sys,time,resource
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'PO_REVIEW_12/R3'))
from control import geometry,stream_half,whole
def build(out,tag,freq,grid=None,rule=(3,4,6)):
    t=time.process_time();w=time.perf_counter()
    whole.library(out/'enhanced')
    p,i=geometry(56,True) if grid is None else grid
    h=2*p.shape[1]-1
    nominal=whole.matrix
    def high(a,b,c,d,k,r):
        return nominal(a,b,c,d,k,rule)
    with (out/(tag+'.raw')).open('w+b') as fp,patch.object(whole,'matrix',high):
        n=stream_half(fp,p,i,2*np.pi*freq/299.792458,h)
    elapsed=[time.process_time()-t,time.perf_counter()-w,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,n*49]
    np.savez(out/(tag+'.npz'),MHz=freq,cost=elapsed)
    print('assembled',tag,freq,elapsed,flush=True)
if __name__=='__main__':build(Path(sys.argv[1]),sys.argv[2],float(sys.argv[3]))
