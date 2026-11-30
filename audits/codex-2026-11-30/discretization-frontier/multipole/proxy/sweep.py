from pathlib import Path
import os,sys,json,time,subprocess
repo=Path(sys.argv[1]).resolve();root=Path(__file__).resolve().parent;os.chdir(root)
env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'}
runs=[('near',5,19,6,32),('near',5,7,6,32),('near',5,12,6,32),('near',5,16,6,32),('near',5,24,6,32),('near',5,32,6,32),('near',5,48,6,48),('near',5,19,12,32),('near',5,19,24,32),('near',5,19,24,48),('pair',5,19,6,32),('six',15,9,16,32),('six',15,19,16,32),('twenty',15,19,16,32),('overlap',5,19,6,32)]
if '--finish' in sys.argv: runs=[('near',5,19,48,32),('near',5,32,24,32)]
for case,f,L,s,q in runs:
    stem=f'{case}-{f:g}-l{L}-s{s}-q{q}'
    start=time.perf_counter()
    proc=subprocess.run([sys.executable,'direct_moments.py',str(repo),case,str(L),str(s),str(f),'--quadrature',str(q)],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=100)
    row=dict(elapsed_process_s=time.perf_counter()-start,exit=proc.returncode,log=proc.stdout)
    (root/'results'/(stem+'.host.json')).write_text(json.dumps(row,indent=2)+'\n')
    print(stem,proc.returncode,row['elapsed_process_s'],flush=True)
