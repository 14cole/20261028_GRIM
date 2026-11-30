"""Bounded one-job pulse comparison, charging each tested mesh and output."""
import argparse,json,resource,sys,time
from pathlib import Path
import numpy as np
import run

p=argparse.ArgumentParser()
p.add_argument('case')
p.add_argument('tone')
p.add_argument('target',type=float)
p.add_argument('--suffix',default='')
a=p.parse_args()
root=Path(__file__).resolve().parent
label=f'{a.case}-{a.tone}-{a.target}'+a.suffix
out=root/'check';out.mkdir(exist_ok=True)
started=time.perf_counter();old=None;steps=[];passed=False;cause='resolution cap'
for n in (8,16,32,64,128):
    prefix=root/'runs'/f'{a.case}-{a.tone}-graded-{n}-check'
    sys.argv=['run.py',a.case,a.tone,str(n),'graded','--suffix=-check']
    run.main()
    meta=json.loads(prefix.with_suffix('.json').read_text())
    diag=meta['diagnostics']
    with np.load(prefix.with_suffix('.npz'),allow_pickle=False) as z:
        current={key:z[key].copy() for key in z.files}
    changes=None if old is None else {k:float(np.max(abs(current[k]-old[k]))/np.max(abs(current[k]))) for k in ['TE','TM']}
    steps.append(dict(n=n,changes=changes,metrics=diag))
    if max(v['cond_1_est'] for v in diag.values())>1e6 or max(v['residual_max'] for v in diag.values())>1e-8:
        cause='condition or residual';break
    if changes is not None and max(changes.values())<=a.target:
        passed=True;cause='two successive complex fields within comparison limit';break
    old=current
if passed:
    np.savez_compressed(out/(label+'.npz'),**current)
record=dict(case=a.case,freq=a.tone,target=a.target,published=passed,reason=cause,steps=steps,panels=meta['unknowns_per_polarization'],
    wall_s=time.perf_counter()-started,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
(out/(label+'.json')).write_text(json.dumps(record,indent=2)+'\n')
print(label,passed,record['wall_s'],flush=True)
