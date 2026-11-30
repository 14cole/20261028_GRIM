"""Repeat target-adjacent cases with both complex RMS and max strict, and test the axis-aligned control."""
import os,sys,json,subprocess,time
from pathlib import Path
root=Path(__file__).resolve().parent
jobs=[('axis',n,t,0,False) for n in (0,5,9,15,25,36) for t in (1e-3,1e-4)]
jobs += [('axis',n,0,degree,False) for n,degree in ((36,3),(64,3),(92,3),(92,2))]
jobs += [('kite',n,1e-4,0,True) for n in (26,28,30,32,34,36,38,40,42,48,52,64,80,-32,-44)]
jobs += [('kite',n,1e-3,0,True) for n in (0,7,8,10)]+[('axis',n,t,0,True) for n in (0,5,9,15,25,36) for t in (1e-3,1e-4)]
env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1');tree=sys.argv[1]
for shape,n,t,degree,rms in jobs:
 label=f'{shape}-n{n}-{t:g}-main'+(f'-p{degree}' if degree else '')+('-rms' if rms else '');out=root/'results'/label;out.mkdir(parents=True,exist_ok=True)
 if (out/'host.json').exists():continue
 cmd=['taskset','-c','0',sys.executable,str(root/'run.py'),tree,shape,str(n),str(t),label,'--reference-order',str(degree)]+(['--strict-rms'] if rms else [])
 with (out/'stdout').open('w') as log:
  tic=time.perf_counter();proc=subprocess.Popen(cmd,env=env,stdout=log,stderr=log);timed=False
  try:proc.wait(timeout=(100 if degree else 30))
  except subprocess.TimeoutExpired:timed=True;proc.kill();proc.wait()
 (out/'host.json').write_text(json.dumps(dict(wall=time.perf_counter()-tic,returncode=proc.returncode,timeout=timed))+'\n');print(label,'timed' if timed else (out/'stdout').read_text().strip()[-220:],flush=True)
