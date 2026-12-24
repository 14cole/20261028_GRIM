"""timed.py ARM SPEC OUT: one fresh, uninstrumented Compressed (or Dense) request. ARM: rc1, both, waves, ends, rc1-dense, both-dense."""
import sys,os;arm,path,out=sys.argv[1:4];sys.argv=['x',path,'compressed','x']
import json,time,resource,hashlib,numpy as np
from solve import build,request,spec
if not arm.startswith('rc1'):
    from ghost_backend.twod.assembly.native import construction as c
    if arm=='waves':c.shared=lambda *a:None
    if arm=='ends':c.recurrence=c.moments=lambda *a:None
s=build(spec);t=time.perf_counter();u=time.process_time();y,m,_=request(s,spec['ghz'],np.arange(361.),'dense' if arm.endswith('dense') else 'compressed',1,8.,spec['degree'],True)
print(json.dumps(dict(case=spec['name'],arm=arm,wall=time.perf_counter()-t,cpu=time.process_time()-u,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,stages={k:round(v,4) for k,v in m['runtime_profile']['stage_seconds'].items()},sha=hashlib.sha256(y.tobytes()).hexdigest()[:16])),file=open(out,'a'))
