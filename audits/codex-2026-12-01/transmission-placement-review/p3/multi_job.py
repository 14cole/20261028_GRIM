"""Replay the exact proposed ladder on the two held-out literal geometries."""
import time,sys,json,resource
from pathlib import Path
start=time.perf_counter()
import numpy as np
from fixtures import geometry,multi,ROOT
case=sys.argv[1];out=ROOT/'results'/(case+'-multi-ladder')
ch,media,ghz=geometry(case);A=np.arange(0.,360.,2.)
t=time.perf_counter();sig=multi.air_sigma(ch,media,ghz);arr={'angles':A};levels=[]
states={str(targ):None for targ in (1e-3,1e-4)}
for i,(order,depth) in enumerate(((6,6),(8,10),(10,14))):
    if sig<.01 or all(s is not None for s in states.values()):break
    t=time.perf_counter();f,info=multi.run(ch,media,ghz,order,depth,A)
    arr.update({str(i)+'_'+p:f[p] for p in ('TE','TM')})
    if i:
        change={p:float(np.max(abs(f[p]-arr[str(i-1)+'_'+p]))/np.max(abs(f[p]))) for p in ('TE','TM')}
        info['pair_change']=change
        for targ in (1e-3,1e-4):
            if states[str(targ)] is None and max(change.values())<=targ/2:
                states[str(targ)]=i
    info['full_worker_elapsed_at_level']=time.perf_counter()-start;levels.append(info)
np.savez_compressed(out.with_suffix('.npz'),**arr)
out.with_suffix('.json').write_text(json.dumps(dict(guard=sig,levels=levels,accepted=states,seconds=time.perf_counter()-start,rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024),indent=2)+'\n')
