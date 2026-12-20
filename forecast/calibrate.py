"""Override only the estimate in the caller for a controlled PR 78 preflight."""
import os,sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from ghost_backend.execution import frequency_retry as fr
old = fr._result_estimate
def estimate(n,plan):
    extra=0
    if plan['selected']=='compressed' and plan['candidates']['compressed'].get('hmatrix'):
        extra=1024*(kib-192)
    return old(n,plan)+extra
fr._result_estimate=estimate
commands=sys.argv[1:]
sys.argv=sys.argv[:1]
import preflight
for spec in commands:
    kib=int(spec.split(':')[0])
    preflight.check(spec)
