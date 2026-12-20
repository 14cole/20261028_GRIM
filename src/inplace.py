"""Compare the two kernels on the same incoming panels, always returning the baseline."""
import os,json,sys,time
from pathlib import Path
import numpy as np
from unittest.mock import patch
from corner import old,new
from mono import mono
from scenes import spec
from large import sizes
which='_integrate_linear_touching_pairs_sk_batched'
oldfn=getattr(old,which)
newfn=getattr(new,which)
result=[]
def measure(*args,**kwargs):
    order=[0,1,1,0] if len(result)%2==0 else [1,0,0,1]
    times=[[],[]]
    out=None
    for q in order:
        t=time.thread_time_ns()
        y=(oldfn,newfn)[q](*args,**kwargs)
        times[q].append(time.thread_time_ns()-t)
        if out is None: out=y
        else:
            assert len(y)==len(out)
            for a,b in zip(y,out):
                assert a.shape==b.shape and a.dtype==b.dtype and a.tobytes()==b.tobytes()
        if not q:baseline=y
    result.append([int(len(args[1])),*times[0],*times[1]])
    return baseline
case=sys.argv[1]
with patch.object(old,which,measure):
    _,r=mono(case,sizes[case],spec[case][1],np.arange(361.),'standard','auto',1)
assert r['digest']==json.load(open(f'mono/{case}-standard-base.json'))['digest']
assert result
q=np.array(result)
print(case,len(q),q[:,0].sum(),q[:,1:].sum(axis=0)/1e9,flush=True)
with open(f'bench/{case}-panels.json','x') as f:
    json.dump(dict(case=case,digest=r['digest'],cols=['pairs','base_ns1','base_ns2','fast_ns1','fast_ns2'],rows=result),f,separators=(',',':'))
