"""Run specified fresh child jobs serially, measuring full launch-to-exit wall time."""
import os,sys,subprocess,time,json
from pathlib import Path
for i in range(1,len(sys.argv),4):
    par=sys.argv[i:i+4]
    dst=Path('results')/('-'.join(par)+'.host.json')
    t=time.monotonic()
    with dst.with_suffix('.log').open('w') as log:
        proc = subprocess.run([sys.executable,'run.py',*par],stdout=log,stderr=subprocess.STDOUT, env={**os.environ, 'OPENBLAS_NUM_THREADS':'1', 'OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'})
    dst.write_text(json.dumps(dict(launch_to_exit=time.monotonic()-t,returncode=proc.returncode),indent=2)+'\n')
