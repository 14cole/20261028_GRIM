from pathlib import Path
import json,os,sys,time,subprocess
repo=Path(sys.argv[1]).resolve();root=Path(__file__).resolve().parent;os.chdir(root)
subprocess.run([sys.executable,'make_inputs.py'],check=True)
env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'}
original=[('checked',9,8),('standard',0,8),('map',9,32)]
follow=[('checked',9,16),('fine',0,8),('fine',0,12)]
for mode,L,n in (follow if '--follow' in sys.argv else original):
    tag=f'twenty-15-{mode}-l{L}-s{n}-q40'; t=time.perf_counter()
    proc=subprocess.run([sys.executable,'local_job.py',str(repo),'twenty',mode,str(L),str(n),'15'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=240)
    row={'elapsed_process_s':time.perf_counter()-t,'exit':proc.returncode,'log':proc.stdout}
    (root/'results'/(tag+'.host.json')).write_text(json.dumps(row,indent=2)+'\n')
    print(tag,row['elapsed_process_s'],proc.returncode,proc.stdout[-400:],flush=True)
