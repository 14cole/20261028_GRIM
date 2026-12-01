"""Matched fresh costs for the three nearby tolerances with all shipping gates kept."""
from pathlib import Path
import subprocess,sys,time,json
root=Path(__file__).resolve().parent
# Reverse the second complete sequence. Both runs of each setting remain separated by startup.
for index,(tag,tol) in enumerate([('stock','1e-12'),('c3','3e-12'),('c11','1e-11'),('c11','1e-11'),('c3','3e-12'),('stock','1e-12')]):
    name=f'pair-{index}-{tag}'
    out=root/'results'/(name+'.host.json')
    if out.exists():continue
    start=time.perf_counter()
    subprocess.run([sys.executable,str(root/'job.py'),name,'fixed',tol,'1e-11','48'],check=True)
    out.write_text(json.dumps(dict(wall_s=time.perf_counter()-start))+'\n')
