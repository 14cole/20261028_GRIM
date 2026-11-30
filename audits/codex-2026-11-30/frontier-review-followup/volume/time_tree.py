import json,os,subprocess,sys,time
from pathlib import Path
import psutil
root=Path(__file__).resolve().parent
for case in ('held','twin'):
    case_dir=root/'paired'/case;case_dir.mkdir(parents=True,exist_ok=True)
    start=time.perf_counter();peak=0
    with (case_dir/'time.log').open('w') as log:
        child=subprocess.Popen([sys.executable,str(root/'time_pair.py'),case],stdout=log,stderr=log)
        proc=psutil.Process(child.pid)
        while child.poll() is None:
            try:peak=max(peak,sum(p.memory_info().rss for p in [proc,*proc.children(recursive=True)]))
            except psutil.Error:pass
            time.sleep(.005)
        if child.wait()!=0:raise SystemExit('failed '+case)
    (case_dir/'cost.json').write_text(json.dumps({'wall_s':time.perf_counter()-start,'rss_tree_mib':peak/2**20,
        'sampling_sec':.005,'affinity':sorted(os.sched_getaffinity(0))},indent=2)+'\n')
