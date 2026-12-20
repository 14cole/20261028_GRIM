"""Charge the extra 8 KiB only on confirmed multi-region H-matrix plans."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()))
from ghost_backend.execution import frequency_retry as fr
old=fr._result_estimate
def price(n,plan):
    value=old(n,plan)
    if (plan['selected']=='compressed' and plan['candidates']['compressed'].get('hmatrix')
            and any(m.get('formulation')=='multi_region' for m in plan.get('meshes',()))):
        value+=8192
    return value
def main():
    commands=sys.argv[1:]
    sys.argv=sys.argv[:1]
    fr._result_estimate=price
    import preflight
    for spec in commands:preflight.check(spec)
if __name__=='__main__':main()
