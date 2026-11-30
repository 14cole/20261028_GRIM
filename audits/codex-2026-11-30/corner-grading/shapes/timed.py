"""Record a bounded baseline trial plus peak resident memory if it exceeds its wall limit."""
from pathlib import Path
import os,sys,time,subprocess,resource,json
root=Path(__file__).resolve().parent
run_name='notch_graded6_p1_l4_r0.18_dense_q0'
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
cmd=['taskset','-c',env.get('CPU','1'),sys.executable,str(root/'case.py'),sys.argv[1],'notch','graded','6','1','--layers','4','--ratio','.18']
start=time.monotonic()
proc=subprocess.Popen(cmd,env=env)
try:
    code=proc.wait(timeout=15.)
except subprocess.TimeoutExpired:
    proc.kill();proc.wait()
    json.dump(dict(case='notch',treatment='graded',resolution=6,order=1,fac='dense',layers=4,ratio=.18,
                   status='timeout',message='No complete output within 15 seconds',outer_s=time.monotonic()-start,
                   peak_mib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss/1024,
                   previous_time_limit_s=30),open(root/'results'/(run_name+'.json'),'w'),indent=2)
else:
    if code:raise SystemExit(code)
