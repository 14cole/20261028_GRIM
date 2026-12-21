"""Historical 8 GHz passing draw, stress case outside the blind set."""
import numpy as np, sys, json, time, hashlib, resource
from pathlib import Path
from screen import request
from transaction import install
from validate import compare

policy,out,ref=sys.argv[1:]
ref=Path(ref)
events=install(777,policy,'none','foil',None,'',False)
start=time.perf_counter()
r=request(8,2)
wall=time.perf_counter()-start
m=r['metadata']
field=np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in r['samples']]).reshape(361,2)
digest=lambda a:hashlib.sha256(a.tobytes()).hexdigest()
result=dict(policy=policy,events=events,digest=digest(field),gate=m['quality_gate']['passed'],
            condition=m['condition_est_max'],n=m['dense_largest_system'],backend=m['linear_backend'],
            wall=wall,rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,comparisons={})
for key in ('air-control','air-repair'):
    a=np.load(ref/(key+'.npy'),allow_pickle=False)
    assert digest(a)==json.loads((ref/(key+'.json')).read_text())['fields']
    result['comparisons'][key]=compare(field,a)
Path(out).write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')
print(policy,result['backend'],result['gate'],events[0]['triggered'],result['digest'],flush=True)
