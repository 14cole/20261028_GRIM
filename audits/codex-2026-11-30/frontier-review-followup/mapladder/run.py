"""Time one complete worker process, including loading code and export."""
import argparse,json,os,resource,subprocess,sys,time
from pathlib import Path
import psutil
here=Path(__file__).resolve().parent
def run(claude,main,case,f,t):
    out=here/'results'/f'{case}_{f:g}_{t:g}';out.mkdir(parents=True,exist_ok=True)
    cmd=[sys.executable,str(here/'candidate.py'),str(claude),case,str(f),str(t),str(out)]
    env={**os.environ,'GRIM_ROOT':str(main),'OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1','OMP_NUM_THREADS':'1'}
    start=time.perf_counter()
    peak=0
    with (out/'job.log').open('w') as stream:
        proc=subprocess.Popen(cmd,stdout=stream,stderr=subprocess.STDOUT,env=env)
        p=psutil.Process(proc.pid)
        while proc.poll() is None:
            try: peak=max(peak,sum(pro.memory_info().rss for pro in [p,*p.children(recursive=True)]))
            except (psutil.NoSuchProcess,psutil.AccessDenied):pass
            time.sleep(.01)
    record={'wall_s':time.perf_counter()-start,'sampled_process_tree_MiB':peak/1048576,'returncode':proc.returncode}
    (out/'tree.json').write_text(json.dumps(record,indent=2)+'\n');print(out.name,record,flush=True)
    if proc.returncode: raise SystemExit(proc.returncode)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('claude',type=Path);p.add_argument('main',type=Path);p.add_argument('--case');p.add_argument('--target',type=float);args=p.parse_args()
    for t in ((args.target,) if args.target else (.001,.0001)):
        for c,f in [('overlap',5.),('rep3',5.),('near',5.),('uniq3',5.),('mix5',5.),('cluster7',5.),('cluster7',10.)]:
            if not args.case or c==args.case:run(args.claude.resolve(),args.main.resolve(),c,f,t)
