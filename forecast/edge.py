"""Find a two-frequency boundary independent of returned metadata, then do live checks."""
import sys, io, contextlib, json
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from ghost_backend.execution import frequency_retry as fr
old=fr._result_estimate
def estimate(n,plan):
    value=old(n,plan)
    return value+1024*(kib-192) if plan['selected']=='compressed' and plan['candidates']['compressed'].get('hmatrix') else value
fr._result_estimate=estimate
sys.argv=sys.argv[:1]
import preflight
for geom,size in [('trap2',128),('bridge60',70)]:
    kib=192
    lo,hi=0.15,0.3
    def spec(action):return f'{kib}:{b}:{size}:2:1:lists:{action}:{geom}'
    for j in range(17):
        b=(lo+hi)/2
        out=io.StringIO()
        with contextlib.redirect_stdout(out):preflight.check(spec('plan'))
        if json.loads(out.getvalue())['outcome']=='refused':lo=b
        else:hi=b
    b=hi+0.000009
    for kib in (192,200):
        preflight.check(spec('full'))
