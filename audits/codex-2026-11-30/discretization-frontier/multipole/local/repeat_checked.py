"""Alternate the complete checked local-map and production Standard operations."""
import os,sys,subprocess,time,json
from pathlib import Path
repo=Path(sys.argv[1]).resolve();root=Path(__file__).resolve().parent;os.chdir(root);results=root/'results'
env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'}
for case in ('six','six_unique','pair'):
    f,sub,L=(15,8,9) if case.startswith('six') else (5,6,7)
    for repeat,seq in enumerate([('standard','checked'),('checked','standard'),('standard','checked')],1):
        for method in seq:
            degree=L if method=='checked' else 0
            stem=f'{case}-{f}-{method}-l{degree}-s{sub}-q40'
            start=time.perf_counter()
            proc=subprocess.run([sys.executable,'local_job.py',str(repo),case,method,str(degree),str(sub),str(f)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env,text=True,timeout=180)
            record={'exit':proc.returncode,'elapsed_process_s':time.perf_counter()-start,'log':proc.stdout}
            if proc.returncode==0:
                for ext in ('.npz','.json'):
                    (results/(stem+'-r'+str(repeat)+ext)).write_bytes((results/(stem+ext)).read_bytes())
            (results/(stem+'-r'+str(repeat)+'.host.json')).write_text(json.dumps(record,indent=2)+'\n')
            print(stem,repeat,proc.returncode,record['elapsed_process_s'],flush=True)
