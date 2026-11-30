import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

root=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description='Run all jobs serially at one BLAS/OpenMP thread')
p.add_argument('--quick',action='store_true',help='Only the 32, 192 cases and the first timed pair')
a=p.parse_args()
cases=root/'cases'; out=root/'results'
cases.mkdir(exist_ok=True); out.mkdir(exist_ok=True)
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
for k in ((32,192) if a.quick else (8,32,96,192,500,960)):
    full=2*k+100
    opts={
        'reference':('nystrom',0,full),
        'independent':('independent',0,0),
        'n100':('nystrom',0,k+2),
        'n110':('nystrom',0,math.ceil(1.1*k)+2),
        'n130':('nystrom',0,math.ceil(1.3*k)+2),
        'hna':('hna',15,full),
        'hna-low':('hna',10,full),
        'no-po':('no_po',15,full),
        'po':('po_only',0,full),
        'polynomial-po':('polynomial_po',15,full)}
    schedule=list(opts)
    if not a.quick and k in (192,500,960):
        schedule+=['hna','n110','n110','hna','n110','hna','hna','n110']
    counts={}
    for key in schedule:
        counts[key]=counts.get(key,0)+1
        rep=counts[key]
        method,degree,qi=opts[key]
        config=dict(k=k,degree=degree,integration_nodes=qi,method=method,
                    endpoints=[[-1.0,0.0],[1.0,0.0]],start_deg=0.0,stop_deg=179.0,step_deg=1.0)
        name='k%d-%s'%(k,key)
        fixture=cases/(name+'.json')
        fixture.write_text(json.dumps(config,indent=2)+'\n')
        destination=out/(name+'-'+str(rep))
        tic=time.perf_counter()
        subprocess.run([sys.executable,str(root/'job.py'),str(fixture),str(destination)],env=env,check=True)
        elapsed=time.perf_counter()-tic
        rec=json.loads(destination.with_suffix('.json').read_text())
        rec['process_launch_to_exit_s']=elapsed
        destination.with_suffix('.json').write_text(json.dumps(rec,indent=2)+'\n')
        if rep>1:
            # Repetitions of deterministic solves retain raw fields once, after an exact check.
            import numpy as np
            with np.load(destination.with_suffix('.npz')) as now, np.load(out/(name+'-1.npz')) as orig:
                np.testing.assert_array_equal(now['field'],orig['field'])
            destination.with_suffix('.npz').unlink()
        print(name,rep,round(rec['geometry_read_to_field_export_s'],4),round(rec['peak_rss_MiB'],1),flush=True)
