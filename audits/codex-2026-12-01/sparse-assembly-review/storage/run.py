"""Alternating single-CPU full jobs with parent-side wall time and process-tree sampling."""
from pathlib import Path
import os,sys,time,json,subprocess
import psutil
base=Path(__file__).resolve().parent
seq=[('mixed','stock'),('mixed','cross'),('foil','cross'),('foil','stock'),('foil','stock'),('foil','cross'),('mixed','cross'),('mixed','stock')]
for i,(case,mode) in enumerate(seq):
    if len(sys.argv)>1 and i not in {int(x) for x in sys.argv[1:]}:continue
    tag=f'{i}-{case}-{mode}';dest=base/'results'/tag
    if Path(str(dest)+'.timing.json').exists():continue
    start=time.perf_counter();rss=0
    with open(str(dest)+'.log','w') as f:
        proc=subprocess.Popen([sys.executable,str(base/'job.py'),case,mode,tag],stdout=f,stderr=subprocess.STDOUT)
        watch=psutil.Process(proc.pid)
        while proc.poll() is None:
            try:rss=max(rss,sum(p.memory_info().rss for p in [watch,*watch.children(recursive=True)]))
            except psutil.NoSuchProcess:pass
            time.sleep(.02)
    data=dict(wall=time.perf_counter()-start,peak_tree_mib=rss/2**20,status=proc.returncode)
    Path(str(dest)+'.timing.json').write_text(json.dumps(data)+'\n');print(tag,data,flush=True)
    if proc.returncode:sys.exit(proc.returncode)
