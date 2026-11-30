"""Measured accuracy-matched sensitivity with identical external I/O and alternating order."""
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
import numpy as np

root=Path(__file__).resolve().parent
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
for k in (192,500,960):
    seen={'reduced':0,'ordinary':0}
    for key in ('ordinary','reduced','reduced','ordinary','ordinary','reduced','reduced','ordinary','ordinary','reduced'):
        head='matched-'+str(k)+'-'+key
        config=dict(k=k,degree=15 if key=='reduced' else 0,
                    method='hna' if key=='reduced' else 'nystrom',
                    integration_nodes=2*k+100 if key=='reduced' else k+math.ceil(2*k**(1/3)),
                    endpoints=[[-1.,0.],[1.,0.]],start_deg=0.,stop_deg=179.,step_deg=1.)
        cfg=root/'cases'/(head+'.json'); cfg.write_text(json.dumps(config,indent=2)+'\n')
        rep=seen[key]=seen[key]+1
        dest=root/'results'/(head+'-'+str(rep))
        tic=time.perf_counter()
        subprocess.run([sys.executable,str(root/'job.py'),str(cfg),str(dest),'--field-only'],env=env,check=True)
        elapsed=time.perf_counter()-tic
        rec=json.loads(dest.with_suffix('.json').read_text())
        rec['process_launch_to_exit_s']=elapsed
        dest.with_suffix('.json').write_text(json.dumps(rec,indent=2)+'\n')
        if rep>1:
            with np.load(dest.with_suffix('.npz')) as now,np.load(root/'results'/(head+'-1.npz')) as first:
                np.testing.assert_array_equal(now['field'],first['field'])
            dest.with_suffix('.npz').unlink()
        print(k,key,rep,rec['geometry_read_to_field_export_s'],flush=True)
