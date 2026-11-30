import argparse,subprocess,sys,os,time,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('main');p.add_argument('fixed');p.add_argument('group',choices=['initial','extra','refs']);a=p.parse_args();root=Path(__file__).resolve().parent
if a.group=='initial':
 jobs=[('kite',n,target,'main',0) for n in (0,8,16,26,40) for target in (1e-3,1e-4)]
 jobs += [('notch',n,t,v,0) for n,v in [(0,'main'),(0,'fixed'),(5,'main'),(9,'main'),(15,'main')] for t in (1e-3,1e-4)]
elif a.group=='extra':jobs=[(shape,n,t,version,0) for shape,ns,version in [('kite',[6,10,13,20,32,52],'main'),('notch',[0,4,6,12,18,25,36],'fixed')] for n in ns for t in (1e-3,1e-4)]
else:jobs=[('notch',n,0,'main',degree) for n,degree in [(36,3),(64,3),(92,3),(92,2)]]
env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
for shape,n,t,v,degree in jobs:
 label=f'{shape}-n{n}-{t:g}-{v}'+(f'-p{degree}' if degree else ''); out=root/'results'/label;out.mkdir(parents=True,exist_ok=True)
 if (out/'host.json').exists():continue
 with (out/'stdout').open('w') as log:
  tic=time.perf_counter();proc=subprocess.Popen(['taskset','-c','0',sys.executable,str(root/'run.py'),a.main if v=='main' else a.fixed,shape,str(n),str(t),label,'--reference-order',str(degree)],env=env,stdout=log,stderr=log);timed=False
  try:proc.wait(timeout=(75 if degree else 12 if shape=='notch' and v=='main' else 28))
  except subprocess.TimeoutExpired:timed=True;proc.kill();proc.wait()
 (out/'host.json').write_text(json.dumps(dict(wall=time.perf_counter()-tic,returncode=proc.returncode,timeout=timed))+'\n');print(label,'timed' if timed else (out/'stdout').read_text().strip()[-220:],flush=True)
