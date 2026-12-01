"""Driver for sequential fresh workers. Run under taskset on one otherwise available CPU."""
import json,os,subprocess,sys,time
from pathlib import Path
root=Path(__file__).resolve().parent
cases={n:(f,g) for n,f,g in json.loads((root/'inputs/sweep.json').read_text())}
vol=Path(os.environ['VOLUME']).resolve()
for mode in sys.argv[1:]:
 for n in ('star','trans','plus10','plus5','plus2','off','near','minus1','minus3','plus1'):
  freq,geom=cases[n]
  out=root/'results'/f'{n}-{mode}'
  if out.with_suffix('.json').exists():continue
  if mode.startswith('fem'):
   a,d={'fem8':(8,8),'fem12':(12,10),'fem16':(16,12)}[mode]
   cmd=[os.environ['FEMPY'],str(vol/'solve.py'),str(root/'inputs'/(geom+'.geo')),str(freq),'4',str(a),str(d),str(out)]
   env={**os.environ,'PYTHONPATH':os.environ['FEMPATH']}
  else:
   cmd=[sys.executable,str(root/'native.py'),n,mode]
   env=os.environ
  start=time.perf_counter()
  with out.with_suffix('.log').open('w') as log:
   code=subprocess.call(cmd,env=env,stdout=log,stderr=log)
  out.with_suffix('.host.json').write_text(json.dumps(dict(wall_s=time.perf_counter()-start,exit=code),indent=2)+'\n')
  print(n,mode,code,round(time.perf_counter()-start,2),flush=True)
  if code:raise RuntimeError(out)
