import argparse
import json
import os
from pathlib import Path
import resource
import time

import numpy as np
from independent import solve
from methods import run

p=argparse.ArgumentParser()
p.add_argument('case', type=Path)
p.add_argument('output',type=Path)
p.add_argument('--field-only',action='store_true',help='Export identical data in both timing arms')
a=p.parse_args()
tic=time.perf_counter()
s=json.loads(a.case.read_text())
x=np.array(s['endpoints'])
assert x.tolist()==[[-1.,0.],[1.,0.]]
angles=np.deg2rad(np.arange(s['start_deg'],s['stop_deg']+0.5,s['step_deg']))
k=s['k']
method=s['method']
if method=='independent':
    field,dimension=solve(k,angles)
    r=dict(field=field,rank=dimension,condition=None,rows=dimension)
else:
    r=run(k,method,s['degree'],s['integration_nodes'],angles)
a.output.parent.mkdir(exist_ok=True, parents=True)
save={'field':r['field'],'angles_rad':angles}
if not a.field_only and method in ('hna','no_po','polynomial_po') and r['coefficients'] is not None:
    save['coefficients']=r['coefficients']
np.savez_compressed(a.output.with_suffix('.npz'), **save)
elapsed=time.perf_counter()-tic
row={**s, 'geometry_read_to_field_export_s':elapsed, 'peak_rss_MiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
     'condition':r['condition'],'effective_rank':r['rank'],'collocation_equations':r['rows']}
a.output.with_suffix('.json').write_text(json.dumps(row,indent=2)+'\n')
