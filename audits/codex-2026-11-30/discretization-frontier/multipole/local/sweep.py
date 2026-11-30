"""Each case is a fresh process, including isolated shape calculations."""
import json,os,subprocess,sys,time
from pathlib import Path
repo=Path(sys.argv[1]).resolve();root=Path(__file__).resolve().parent;os.chdir(root)
env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'}
subprocess.run([sys.executable,'make_inputs.py'],check=True)
cases=[]
for c in ('pair','near','six','six_unique'):
    for L in (3,5,7,9,12,16):
        cases.append((c,'map',L,6,5,40))
    cases.extend([(c,'direct',0,6,5,40),(c,'fine',0,6,5,40),(c,'map',7,12,5,40),(c,'map',7,24,5,40),(c,'fine',0,12,5,40)])
cases.extend([('pair','bi',0,6,5,40),('six','bi',0,6,5,40),('overlap','map',7,6,5,40)])
for c in ('six','six_unique'):
    for route,L in [('map',5),('map',7),('map',9),('map',12),('map',16),('direct',0),('fine',0)]:
        cases.append((c,route,L,8,15,40))
for c,route,L,sub,f,q in cases:
    stem=f'{c}-{f:g}-{route}-l{L}-s{sub}-q{q}'; t=time.perf_counter()
    proc=subprocess.run([sys.executable,'local_job.py',str(repo),c,route,str(L),str(sub),str(f),'--q',str(q)],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=165,text=True)
    row={'elapsed_process_s':time.perf_counter()-t,'exit':proc.returncode,'log':proc.stdout}
    (root/'results'/(stem+'.host.json')).write_text(json.dumps(row,indent=2)+'\n')
    print(stem,round(row['elapsed_process_s'],3),proc.returncode,proc.stdout[-80:] if proc.returncode else '',flush=True)
