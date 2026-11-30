"""Observe parent-clock complete-job timing and /proc peak. Original public entry is untouched."""
import subprocess,time,json,sys,os
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
jobs=[('twin','0.3','4',0,0,'1e-4'),('twin','0.3','4',8,4,'1e-3'),('twin','0.3','4',12,6,'1e-4'),('fresh','0.1','3.2',0,0,'1e-3'),('fresh','0.5','3.2',0,0,'1e-4'),('fresh','1.0','3.2',8,4,'1e-4'),('old','0.24','3',0,0,'1e-3')]
for kind,g,f,h,l,t in jobs:
    name=f'{kind}_{g}_{f}_w20h{h}d{l}_{t}'; out=here/'replay'/name; out.mkdir(exist_ok=True,parents=True)
    if (out/'host.json').exists():continue
    cmd=['taskset','-c',os.environ.get('CPU','3'),sys.executable,str(here/'native.py'),sys.argv[1],kind,g,f,'20',str(h),str(l),'B',t,str(out)]; env=dict(os.environ,GAP_OBSERVE='0',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1')
    t0=time.monotonic();rss=0
    with (out/'stdout.log').open('w') as log:
        proc=subprocess.Popen(cmd,env=env,stdout=log,stderr=subprocess.STDOUT)
        while proc.poll() is None:
            try:rss=max([rss]+[int(row.split()[1]) for row in Path(f'/proc/{proc.pid}/status').read_text().splitlines() if row.startswith(('VmHWM:','VmRSS:'))])
            except (ProcessLookupError,FileNotFoundError):pass
            time.sleep(.06)
    wall=time.monotonic()-t0; d=json.loads((out/'record.json').read_text()); origin=here/'runs'/name; old=json.loads((origin/'record.json').read_text()); assert old['published']==d['published']
    equal=None
    if d['published']:
        with np.load(out/'fields.npz') as z,np.load(origin/'fields.npz') as y:equal=all(np.array_equal(z[p],y[p]) for p in ['TE','TM']);assert equal
    (out/'host.json').write_text(json.dumps(dict(parent_wall=wall,rss_mib=max(rss/1024,d['peak_mib']),exit=proc.returncode,same_decision=True,bits_equal=equal))+'\n');print(name,d['published'],wall,rss/1024,flush=True)
