"""Probe recovery of weak exterior modes from isolated far-field samples."""
import json,os,subprocess,sys,time
from pathlib import Path
repo=Path(sys.argv[1]).resolve();os.chdir(Path(__file__).resolve().parent)
for q in (40,64,80):
    for L in ([7,12,16,19] if q==40 else (12,16,19)):
        stem=f'near-5-map-l{L}-s6-q{q}'
        t=time.perf_counter()
        run=subprocess.run([sys.executable,'local_job.py',str(repo),'near','map',str(L),'6','5','--q',str(q)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'},timeout=60)
        row={'elapsed_process_s':time.perf_counter()-t,'exit':run.returncode,'log':run.stdout}
        Path('results',stem+'.host.json').write_text(json.dumps(row,indent=2)+'\n')
        print(stem,run.returncode,run.stdout[-120:],flush=True)
