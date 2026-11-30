"""Add two-method checks for published off-frequency exploratory jobs and the maximum facing-field response."""
from pathlib import Path
import sys,json,subprocess,os
from fixtures import HERE
root=sys.argv[1]; base=HERE/'scan'; recs=sorted(base.glob('N*/record.json')); assert len(recs)==9
peak=max(recs,key=lambda p:json.loads(p.read_text())['slot_TE_max']).parent.name[1:]
for f in [p.parent.name[1:] for p in recs]:
    decision=json.loads((base/('B'+f)/'record.json').read_text());
    if not decision['published'] and f!=peak:continue
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1');cpu=env.get('CPU','3')
    for lev in [(4,8,5,36),(5,10,6,42)]:
        dst=base/f'check_{f}_N{lev[1]}'
        if not (dst/'record.json').exists():subprocess.run(['taskset','-c',cpu,sys.executable,'reference.py','twin','.3',f,*map(str,lev),str(dst)],check=True,env=env)
    for h in [14,20]:
        dst=base/f'check_{f}_G{h}'
        if not (dst/'record.json').exists():subprocess.run(['taskset','-c',cpu,sys.executable,'native.py',root,'twin','.3',f,'20',str(h),'7','P3','1e-3',str(dst)],check=True,env=env)
