import json,os
import subprocess,sys,time
from pathlib import Path
root=Path(__file__).resolve().parent
cases=root/'cases';out=root/'results'
cases.mkdir(exist_ok=True);out.mkdir(exist_ok=True)
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
shapes={'collinear':[[[-1,0],[1,0]],[[1.15,0],[2.35,0]]],
        'parallel':[[[-1,0],[1,0]],[[-.31,.23],[.89,.23]]]}
for name,seg in shapes.items():
    for k in (32,96,192):
        for key,factor,margin in [('reference',2.3,140),('checkref',2.,100),('n110',1.1,2),('hna',2.,100)]:
            record=dict(k=k,segments=seg,qfactor=factor,margin=margin,method=key)
            base=f'{name}-k{k}-{key}'
            cfg=cases/(base+'.json')
            cfg.write_text(json.dumps(record,indent=2)+'\n')
            start=time.perf_counter()
            subprocess.run([sys.executable,str(root/'multiface.py'),str(cfg),str(out/base)],env=env,check=True)
            sec=time.perf_counter()-start
            j=out/(base+'.json')
            rec=json.loads(j.read_text());rec['process_launch_to_exit_s']=sec;j.write_text(json.dumps(rec,indent=2)+'\n')
            print(base,rec['dofs'],flush=True)
