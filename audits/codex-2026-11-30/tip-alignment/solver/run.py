"""Launch fresh bounded workers; no repeated solves are reused between jobs."""
from pathlib import Path
import argparse,json,os,subprocess,sys,time
p=argparse.ArgumentParser(description=__doc__);p.add_argument('stock',type=Path);p.add_argument('research',type=Path);p.add_argument('phase',choices=['frozen','detector','targeted','fixedmesh','endtoend','matched']);p.add_argument('--cpu',default='1');p.add_argument('--limit',type=float,default=120);a=p.parse_args();root=Path(__file__).resolve().parent;env=dict(os.environ,OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
jobs=[]
if a.phase=='frozen':
 for mesh,freq in [('frozen4',4.4),('frozen4',4.),('plain',4.4),('plain',4.)]:
  for route in ('research','stock'):
   for target in (1e-4,1e-3):jobs.append((mesh,freq,route,target))
if a.phase=='detector':
 for freq in (4.4,4.):
  for mode in ('auto','no_projection','shift','uniform'):
   mesh=f'{mode}_{freq:g}';
   for route in ('research','P3'):
    for target in ([1e-4,1e-3] if route=='research' else [1e-4]):jobs.append((mesh,freq,route,target))
  for r,t in [('stock',1e-4),('stock',1e-3)]: jobs.append((f'auto_{freq:g}',freq,r,t))
if a.phase=='fixedmesh':
 for m in ('auto','shift','uniform','no_projection'):
  jobs.append((f'{m}_4.4',4.4,'P3nograde',1e-4))
if a.phase=='targeted':
 for route in ['research','P3']:
  jobs.append(('auto_fine_4.4',4.4,route,1e-4))
if a.phase=='matched':
 for r,t in [('research',1e-3),('research',1e-4),('P3',1e-4)]:jobs.append(('matched_4.4',4.4,r,t))
if a.phase=='endtoend':
 for rep in [1,2,3]:
  for method in ['plain','detected']:
   jobs.append((f'{method}-e2e{rep}',4.4,'research',1e-3))
for mesh,freq,route,t in jobs:
 name=f'{mesh}_f{freq:g}_{route}_{t:g}';folder=root/'fields'/name;folder.mkdir(exist_ok=True,parents=True)
 if (folder/'host.json').exists():continue
 cmd=['taskset','-c',a.cpu,sys.executable,str(root/'case.py'),str((a.research if route=='research' else a.stock).resolve()),str(root/'inputs'/(('plain' if a.phase=='endtoend' else mesh)+'.geo')),str(freq),route,str(t),str(folder)]
 if a.phase=='endtoend' and mesh.startswith('detected-'):cmd.append('--detect')
 ts=time.monotonic(); peak=0;timedout=False
 with (folder/'log').open('w') as log:
  proc=subprocess.Popen(cmd,env=env,stdout=log,stderr=subprocess.STDOUT)
  while proc.poll() is None:
   try:peak=max([peak]+[int(x.split()[1]) for x in Path(f'/proc/{proc.pid}/status').read_text().splitlines() if x.startswith(('VmHWM:','VmRSS:'))])
   except (ProcessLookupError,FileNotFoundError):pass
   if time.monotonic()-ts>a.limit:proc.kill();proc.wait();timedout=True;break
   time.sleep(.05)
 rec=dict(parent_s=time.monotonic()-ts,peak_mib_sample=peak/1024,exitcode=proc.returncode,timeout=timedout,limit_s=a.limit);(folder/'host.json').write_text(json.dumps(rec)+'\n');print(name,round(rec['parent_s'],3),rec['exitcode'],flush=True)
