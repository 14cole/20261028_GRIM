"""Time and cap each supplemental research worker through its complete process lifetime."""
from pathlib import Path
import json,os,subprocess,sys,time
import psutil
out=Path(sys.argv[1])
cmd=[sys.executable,'solve.py',*sys.argv[2:]]
rss_limit_gib=float(os.environ.get('FEM_PILOT_RSS_GIB','4'))
start=time.perf_counter()
with Path(str(out)+'.log').open('w') as log:
    process=subprocess.Popen(cmd,stdout=log,stderr=log)
    worker=psutil.Process(process.pid);peak=0;reason=''
    while process.poll() is None:
        try:rss=sum(p.memory_info().rss for p in [worker,*worker.children(recursive=True)] if p.is_running())
        except psutil.Error:continue
        peak=max(peak,rss)
        if rss>rss_limit_gib*1024**3:
            process.kill();reason=f'pilot RSS exceeded {rss_limit_gib:g} GiB';break
        time.sleep(.05)
    code=process.wait()
rec=dict(rss_limit_gib=rss_limit_gib,command=cmd[1:],wall_s=time.perf_counter()-start,peak_mib=peak/2**20,reason=reason,return_code=code)
Path(str(out)+'.host.json').write_text(json.dumps(rec,indent=2)+'\n')
print(rec,flush=True)
