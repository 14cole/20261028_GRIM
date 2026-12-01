"""Run single CPU, fresh processes, measuring CPU time and full wall time outside the worker."""
import argparse, json, os, resource, subprocess, sys, time
from pathlib import Path

folder=Path(__file__).resolve().parent
ap=argparse.ArgumentParser()
ap.add_argument('--cpu',type=int,required=True)
ap.add_argument('--output',type=Path,default=folder/'results')
args=ap.parse_args()
args.output.mkdir(parents=True,exist_ok=True)
os.sched_setaffinity(0,{args.cpu})
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',NESTED_G_ANC='256',NESTED_DELTA='0.05',NESTED_G_LEAF='40',NESTED_VERIFY='4',PYTHONDONTWRITEBYTECODE='1')
def start(method,mode,num):
    name=f'{num}-{method}-{mode}'
    path=args.output/name
    logname=path.with_suffix('.log')
    if path.with_suffix('.tree.json').exists(): return
    before=time.monotonic()
    with logname.open('wb') as log:
        p=subprocess.Popen([sys.executable,str(folder/'job.py'),method,mode,str(path)],env=env,stdout=log,stderr=subprocess.STDOUT)
        pid,status,r=os.wait4(p.pid,0)
        p.returncode=os.waitstatus_to_exitcode(status)
    costs=dict(wall_s=time.monotonic()-before,cpu_s=r.ru_utime+r.ru_stime,user_s=r.ru_utime,sys_s=r.ru_stime,
        rss_mib=r.ru_maxrss/1024,exit=p.returncode,affinity=sorted(os.sched_getaffinity(0)))
    print(name,costs,flush=True)
    if p.returncode:
        print(logname.read_text()[-3500:],flush=True)
        sys.exit(p.returncode)
    assert json.loads(path.with_suffix('.json').read_text())['ok']
    path.with_suffix('.tree.json').write_text(json.dumps(costs,indent=2)+'\n')
for i,(method,mode) in enumerate([('shipping','off'),('nested','off'),('shipping','on'),('nested','on'),('nested','off'),('shipping','off')],1):
    start(method,mode,i)
