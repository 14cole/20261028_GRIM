"""One thread per fresh solver, charged through final output on an available pinned CPU."""
import os,subprocess,sys,time,json
from pathlib import Path
root=Path(__file__).resolve().parent
first=[
 ('p1-stock','fixed',1e-12,1e-11,48),('p1-dense','dense',1e-12,1e-11,48),
 ('p1-b8','fixed',1e-8,1e-7,48),('p1-a8','fixed',1e-8,1e-11,48),
 ('p1-b10','fixed',1e-10,1e-9,48),('p1-a10','fixed',1e-10,1e-11,48),
 ('p1-b6','fixed',1e-6,1e-5,48),
 ('ref18','ref',1e-12,1e-11,18),('ref24','ref',1e-12,1e-11,24),
 ('auto-stock','auto',1e-12,1e-11,48),('auto-b8','auto',1e-8,1e-7,48)]
indices={j[0]:j for j in first}
runs=first+[(first[i][0]+f'-r{j}',*first[i][1:]) for j,order in enumerate(([2,4,0,6],[6,0,4,2]),2) for i in order]
runs +=[(first[i][0]+'-audit',*first[i][1:],'--audit') for i in (0,2,3,4,6,9,10)]
if len(sys.argv)>1:runs=[row for row in runs if row[0] in sys.argv[1:]]
for row in runs:
    receipt=root/'results'/(row[0]+'.host.json')
    if receipt.exists():continue
    st=time.perf_counter()
    ret=subprocess.run([sys.executable,str(root/'job.py'),*map(str,row)],check=True)
    receipt.write_text(json.dumps(dict(wall_s=time.perf_counter()-st))+'\n')
