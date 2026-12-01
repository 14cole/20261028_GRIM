from pathlib import Path
import time,json,subprocess,os,sys
from fixtures import geometry,ROOT,multi
for case in ('step','slot'):
 ch,med,f=geometry(case);(ROOT/'inputs'/f'{case}.geo').write_text(multi.geo(ch,med))
for repeat in range(2):
 for split,variant,ppw,d in [(1,'auto',20,0),(1,'rule',5,8),(1,'uniform',12,0),(1,'corners',5,8),(4,'canonical',5,8),(4,'rule',5,8),(1,'uniform',48,0),(4,'auto',20,0),(1,'rule',8,12),(1,'rule',9,11),(1,'uniform',100,0)]:
    if repeat and (split,variant,ppw) not in [(1,'rule',5),(4,'rule',5),(4,'canonical',5),(1,'auto',20)]:continue
    for case in ('step','slot'):
        out=ROOT/'results'/f'{case}-{split}-{variant}-{ppw}-{d}-r{repeat}'
        if out.with_suffix('.host.json').exists():continue
        t=time.perf_counter()
        with out.with_suffix('.log').open('w') as log:
            ret=subprocess.call([sys.executable,str(ROOT/'job.py'),case,str(split),variant,str(ppw),str(d),str(out)],stdout=log,stderr=log)
        out.with_suffix('.host.json').write_text(json.dumps(dict(seconds=time.perf_counter()-t,exit=ret))+'\n')
        print(out.name,round(time.perf_counter()-t,2),ret,flush=True)
