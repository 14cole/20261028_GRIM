"""Launch one fresh child and persist its process wall time including interpreter startup."""
import json, subprocess, sys, time
from pathlib import Path
start=time.perf_counter()
subprocess.run([sys.executable,*sys.argv[1:]],check=True)
p=Path(sys.argv[-1]).with_suffix('.json')
data=json.loads(p.read_text()); data['process_wall_s']=time.perf_counter()-start
p.write_text(json.dumps(data,indent=2)+'\n')
