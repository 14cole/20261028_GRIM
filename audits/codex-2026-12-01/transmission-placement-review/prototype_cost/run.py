"""Alternate fresh workers and include startup, import, full ladder and stored fields."""
import argparse,json,os,subprocess,sys,time
from pathlib import Path
import psutil
p=argparse.ArgumentParser();p.add_argument('survey',type=Path);p.add_argument('--reps',type=int,default=2,choices=[1,2]);args=p.parse_args()
root=Path(__file__).resolve().parent
dest=root/'results';dest.mkdir(exist_ok=True)
time_map=['native_auto','native_reference','exact','omit']
if args.reps==2:time_map+=['omit','exact','native_reference','native_auto']
for i,method in enumerate(time_map):
    tag=dest/f'{i}-{method}'
    if tag.with_suffix('.host.json').exists():continue
    cmd=[sys.executable,str(root/'worker.py'),str(args.survey.resolve()),method,str(tag)]
    start=time.perf_counter()
    with tag.with_suffix('.log').open('w') as log:
        proc=subprocess.Popen(cmd,stdout=log,stderr=log)
        observed=psutil.Process(proc.pid);peak=0
        while proc.poll() is None:
            try:peak=max(peak,sum(q.memory_info().rss for q in [observed,*observed.children(recursive=True)] if q.is_running()))
            except psutil.Error:pass
            time.sleep(.01)
    cost=dict(method=method,wall_s=time.perf_counter()-start,peak_tree_mib=peak/2**20,returncode=proc.returncode,affinity=sorted(os.sched_getaffinity(0)),threads=os.getenv('OPENBLAS_NUM_THREADS'))
    tag.with_suffix('.host.json').write_text(json.dumps(cost,indent=2)+'\n')
    print(tag.name,cost,flush=True)
    assert proc.returncode==0
