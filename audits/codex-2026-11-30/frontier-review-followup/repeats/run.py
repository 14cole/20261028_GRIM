"""External process-tree monitor of the fresh job, including all interpreter startup and output."""
import argparse, fcntl, hashlib, json, os, sys, time, subprocess, tempfile
from pathlib import Path
import psutil
p=argparse.ArgumentParser();p.add_argument('case');p.add_argument('method');p.add_argument('label');p.add_argument('--cpu',type=int,default=None)
a=p.parse_args();root=Path(__file__).resolve().parent
dest=root/'results'/('-'.join((a.case,a.method,a.label)))
if a.method.startswith('ref'):
    lock_path=Path(tempfile.gettempdir())/('ghost-map-ref-'+hashlib.sha256(str(dest).encode()).hexdigest()+'.lock')
    lock=lock_path.open('a')
    fcntl.flock(lock,fcntl.LOCK_EX)
if a.method.startswith('ref') and dest.with_suffix('.host.json').is_file() and dest.with_suffix('.npz').is_file():
    print('using completed reference',dest,flush=True)
    sys.exit()
env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1','NUMEXPR_NUM_THREADS':'1'}
env.setdefault('GRIM_ROOT',str(root.parent/'main'))
env.setdefault('CLAUDE_REVIEW',str(root.parent/'claude/audits/claude-2026-11-30/frontier-review'))
cpu=a.cpu
if cpu is not None:os.sched_setaffinity(0,{cpu})
cmd=[sys.executable,str(root/'job.py'),a.case,a.method,str(dest)]
start=time.perf_counter();proc=subprocess.Popen(cmd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
obj=psutil.Process(proc.pid);peak=0;interval=.005
while proc.poll() is None:
    try:
        nodes=[obj,*obj.children(recursive=True)]
        peak=max(peak,sum(j.memory_info().rss for j in nodes if j.is_running()))
    except (ProcessLookupError,psutil.NoSuchProcess,psutil.ZombieProcess):pass
    time.sleep(interval)
wall=time.perf_counter()-start
log=proc.communicate()[0]
host={'launch_to_exit':wall,'process_tree_peak_MiB':peak/2**20,'sample_interval_s':interval,'exit':proc.returncode,'worker_output':log,'affinity':sorted(os.sched_getaffinity(0))}
dest.with_suffix('.host.json').write_text(json.dumps(host,indent=2)+'\n')
print(a.case,a.method,a.label,wall,peak/2**20,log[-500:],flush=True)
