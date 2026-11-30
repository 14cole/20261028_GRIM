"""Sensitivity to order and ordinary-grid density, after the degree-15 transfer."""
from pathlib import Path
import subprocess,os,json,time,sys
root=Path(__file__).resolve().parent
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
for k in (32,64,128):
    todo=[('ordinary-short','nystrom',1.45,1.5,8,0),('ordinary-medium','nystrom',1.65,2,16,0),
          ('ordinary-long','nystrom',1.8,2.5,24,0),('higher','hna',2,3.5,140,19)]
    if k==128:todo.extend([('ordinary-extra','nystrom',1.8,3.25,38,0),('reference','nystrom',2.,4,180,0),('checkref','nystrom',1.8,3.5,144,0),('hna','hna',2.,3.5,140,15)])
    for label,method,g,f,m,d in todo:
        key=f'rectangle-k{k}-{label}'
        s=dict(k=k,vertices=[[-1.,-.4],[1.,-.4],[1.,.4],[-1.,.4]],method=method,grade=g,qfactor=f,margin=m,degree=d)
        cfg=root/'cases'/(key+'.json');cfg.write_text(json.dumps(s,indent=2)+'\n')
        out=root/'results'/key
        tic=time.perf_counter()
        subprocess.run([sys.executable,str(root/'rectangle.py'),str(cfg),str(out)],env=env,check=True)
        elapsed=time.perf_counter()-tic
        j=out.with_suffix('.json');rec=json.loads(j.read_text());rec['process_launch_to_exit_s']=elapsed;j.write_text(json.dumps(rec,indent=2)+'\n')
        print(key,rec['dofs'],flush=True)
