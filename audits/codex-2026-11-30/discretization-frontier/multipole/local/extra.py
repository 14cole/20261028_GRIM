import json,os,subprocess,sys,time
from pathlib import Path
repo=Path(sys.argv[1]).resolve();root=Path(__file__).resolve().parent;os.chdir(root)
env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'}
runs=[('pair',5,'fine',24,0),('near',5,'fine',24,0),('six',5,'fine',24,0),('six',15,'fine',16,0),('six',15,'fine',24,0),('six',15,'map',16,9),('six',15,'map',24,9),('six_unique',15,'fine',16,0)]
for c in ('pair','near','six','six_unique'):
    runs.append((c,5,'standard',6,0))
    if c.startswith('six'):runs.append((c,15,'standard',8,0))
for c,f,route,sub,L in runs:
    q=40;stem=f'{c}-{f:g}-{route}-l{L}-s{sub}-q{q}'
    t=time.perf_counter()
    proc=subprocess.run([sys.executable,'local_job.py',str(repo),c,route,str(L),str(sub),str(f),'--q',str(q)],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=180,text=True)
    row={'elapsed_process_s':time.perf_counter()-t,'exit':proc.returncode,'log':proc.stdout}
    (root/'results'/(stem+'.host.json')).write_text(json.dumps(row,indent=2)+'\n')
    print(stem,round(row['elapsed_process_s'],3),proc.returncode,proc.stdout[-80:] if proc.returncode else '',flush=True)
