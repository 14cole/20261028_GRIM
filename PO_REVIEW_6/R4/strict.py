"""Preserve all acceptance failures and reject invalid controls or an incomplete run."""
import json,sys,resource,time
from survey import HERE,origin
import run

sys.argv=[sys.argv[0],'--write',str(HERE/'strict')]
cpu,wall=time.process_time(),time.perf_counter()
rc=run.main()
(HERE/'strict'/'cost.json').write_text(json.dumps(dict(cpu_s=time.process_time()-cpu,
    wall_s=time.perf_counter()-wall,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024),indent=2)+'\n')
origin()
assert rc in (0,1)
