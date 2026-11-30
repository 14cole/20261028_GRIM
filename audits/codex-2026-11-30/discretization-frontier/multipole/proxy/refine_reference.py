"""Compare a further monolithic P3 mesh on the same literal closer pair."""
from pathlib import Path
import sys,os,shutil,subprocess,time,json
root=Path(__file__).resolve().parent;repo=Path(sys.argv[1]).resolve(); env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'}
t=time.perf_counter()
proc=subprocess.run([sys.executable,str(root.parent/'local/local_job.py'),str(repo),'near','fine','0','48','5','--q','48'],
    env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=200)
stem='near-5-fine-l0-s48-q48'
if proc.returncode:raise RuntimeError(proc.stdout)
for ext in ('.npz','.json'):
    original=root.parent/'local/results'/(stem+ext)
    shutil.move(original,root/'results'/(stem+ext))
(root/'results'/(stem+'.host.json')).write_text(json.dumps(dict(exit=proc.returncode,elapsed_process_s=time.perf_counter()-t,log=proc.stdout),indent=2)+'\n')
