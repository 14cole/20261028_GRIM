"""Offline candidate. Only change how much estimated metadata accumulates."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from ghost_backend.execution import frequency_retry as fr
old=fr._result_estimate
def estimate(n,plan):
    global count
    amount=old(n,plan)
    if plan['selected']=='compressed' and plan['candidates']['compressed'].get('hmatrix'):
        count+=1
        if count>hold:
            return amount+8192
    return amount
fr._result_estimate=estimate
commands=sys.argv[1:]
sys.argv=sys.argv[:1]
import preflight
for spec in commands:
    count=0
    hold=int(spec.split(':')[0][1:])
    preflight.check(spec)
