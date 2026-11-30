"""Replay and charge the refusal and accepted retry. Also collect kernel high-water RSS on refusal."""
import json,os,sys,subprocess,tempfile,time
from pathlib import Path
repo=Path(sys.argv[1]).resolve();root=Path(__file__).resolve().parent;os.chdir(root)
env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'}
rows=[]
for sub in (8,16):
    tag=f'twenty-15-checked-l9-s{sub}-q40'
    with tempfile.TemporaryFile(mode='w+') as out:
        t=time.perf_counter()
        proc=subprocess.Popen([sys.executable,'local_job.py',str(repo),'twenty','checked','9',str(sub),'15'],env=env,stdout=out,stderr=subprocess.STDOUT,text=True)
        _,status,usage=os.wait4(proc.pid,0)
        proc.returncode=os.waitstatus_to_exitcode(status)
        elapsed=time.perf_counter()-t;out.seek(0);peak=usage.ru_maxrss/1024
        row=dict(sub=sub,elapsed_process_s=elapsed,peak_process_MiB=peak,exit=proc.returncode,log=out.read())
        print(sub,elapsed,peak,proc.returncode,flush=True)
        assert (proc.returncode!=0)==(sub==8)
        rows.append(row)
        if sub==16:
            for ext in ('.json','.npz'):
                (root/'results'/(tag+'-retry'+ext)).write_bytes((root/'results'/(tag+ext)).read_bytes())
(root/'results/twenty-retry-accounting.json').write_text(json.dumps({'attempts':rows,'total_fresh_process_s':sum(r['elapsed_process_s'] for r in rows),'highest_peak_MiB':max(r['peak_process_MiB'] for r in rows)},indent=2)+'\n')
