"""Alternate methods in fresh complete jobs, pinned to one CPU by the caller."""
import json,os,resource,subprocess,sys,time
from pathlib import Path
base=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve()
for case in sys.argv[2:] or ('held','dielectric','poly','cambered'):
    for i,mode in enumerate(('original','trial','trial','original','original','trial','trial','original')):
        dest=base/'results'/f'{case}-{i}-{mode}'
        if dest.with_suffix('.host.json').exists():continue
        tic=time.perf_counter()
        cmd=[sys.executable,str(base/'job.py'),str(root),case,mode,str(dest)]
        with dest.with_suffix('.log').open('w') as f: code=subprocess.call(cmd,stdout=f,stderr=f)
        host=dict(wall=time.perf_counter()-tic,returncode=code)
        dest.with_suffix('.host.json').write_text(json.dumps(host))
        print(dest.name,host,flush=True)
        if code:break
