"""Complete-job wall time with a fresh child, charged from before imports through exit."""
from pathlib import Path
import json,subprocess,time,sys,os
root=Path(__file__).resolve().parent
jobs=[('twin',4.,0,0,'1e-4','B'),('twin',4.,12,6,'1e-4','B'),('twin',4.4,0,0,'1e-3','B'),('twin',4.,0,0,'1e-4','S'),('twin',4.4,0,0,'1e-3','S')]
rows=[]
for i in range(2):
 for kind,ghz,h,l,t,route in (jobs if i==0 else jobs[::-1]):
    out=root/'clocks'/f'r{i}_f{ghz}_h{h}_{route}';out.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,GAP_OBSERVE='0',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1');cmd=['taskset','-c',env.get('CPU','3'),sys.executable,str(root/'native.py'),sys.argv[1],kind,'.3',str(ghz),'20',str(h),str(l),route,t,str(out)]
    t0=time.monotonic()
    with (out/'log.txt').open('w') as log:subprocess.run(cmd,env=env,check=True,stdout=log,stderr=subprocess.STDOUT)
    wall=time.monotonic()-t0; record=json.loads((out/'record.json').read_text());row=dict(complete_wall=wall,peak_mib=record['peak_mib'],route=route,ghz=ghz,mesh_h=h,mesh_l=l,target=t,published=record['published']);rows.append(row)
    (out/'host.json').write_text(json.dumps(row,indent=1)+'\n');print(row,flush=True)
