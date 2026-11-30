"""Run each public-entry comparison in a fresh process, with a wall budget."""
import json,os,subprocess,sys,time
from pathlib import Path
root=Path(__file__).resolve().parent
for label,tree in zip(['main','fixed'],sys.argv[1:3]):
    for mode in ['stock','compressed','dense']:
        stem=root/'results'/f'regular-{label}-{mode}'
        cmd=['taskset','-c','0',sys.executable,str(root/'regular_entry.py'),tree,str(root/'fixtures/notch-primitive-n0.geo'),mode,str(stem)]
        st=time.perf_counter();peak=0
        with stem.with_suffix('.log').open('w') as log:
            p=subprocess.Popen(cmd,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1'),stdout=log,stderr=log)
            timed=False
            while p.poll() is None:
                try: peak=max(peak,next(int(r.split()[1])/1024 for r in (Path('/proc')/str(p.pid)/'status').read_text().splitlines() if r.startswith('VmRSS:')))
                except (StopIteration,OSError): pass
                if time.perf_counter()-st>(16 if label=='main' else 60):p.kill();timed=True;break
                time.sleep(.05)
            p.wait()
        record=dict(wall=time.perf_counter()-st,peak_mib=peak,returncode=p.returncode,timed_out=timed)
        stem.with_suffix('.host.json').write_text(json.dumps(record,indent=2)+'\n');print(label,mode,record,flush=True)
