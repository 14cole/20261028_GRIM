"""Observe elapsed time, stage-independent RSS and CPU for the predeclared P1 ratio control."""
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import psutil

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('checkout');p.add_argument('--cpu',type=int,default=4);p.add_argument('--budget',type=float,default=15.)
a=p.parse_args()
root=Path(__file__).resolve().parent
saved=[]
for angle in (35,85,135):
    cmd=[sys.executable,str(root/'study.py'),a.checkout,str(angle),'1','stall_audit','--ratio','.25','--layers','2']
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    t=time.monotonic()
    worker=subprocess.Popen(['taskset','-c',str(a.cpu),*cmd],cwd=root,env=env,stdout=subprocess.DEVNULL)
    proc=psutil.Process(worker.pid);peak=0;cpu=0;timedout=False
    while worker.poll() is None:
        try:
            peak=max(peak,proc.memory_info().rss);tms=proc.cpu_times();cpu=tms.user+tms.system
        except psutil.NoSuchProcess:break
        if time.monotonic()-t>a.budget:
            worker.terminate();timedout=True;break
        time.sleep(.05)
    worker.wait()
    saved.append(dict(angle=angle,wall=time.monotonic()-t,max_sampled_rss_mib=peak/2**20,
                      last_sample_cpu_seconds=cpu,timeout=timedout,exit=worker.returncode,
                      sample_period_s=.05,wall_budget=a.budget))
    (root/'stall_monitor.json').write_text(json.dumps(saved,indent=2)+'\n')
    print(saved[-1],flush=True)
