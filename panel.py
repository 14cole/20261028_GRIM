"""Frozen 16-member breadth panel. Every comparison runs in a clean interpreter."""
from pathlib import Path
import os,subprocess,time,sys,json
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'pilot'))
from shapes import CASES
os.chdir(here)
def solve(key,mode,arm,tag,threads=1,seed=0):
    p=here/'work'/key/(tag+'.json')
    if p.exists():raise FileExistsError(p)
    start=time.monotonic()
    subprocess.run([sys.executable,'-B','job.py',key,mode,arm,tag,str(threads),str(seed)],check=True)
    seconds=time.monotonic()-start
    if tag.startswith('time'):p.with_suffix('.wall').write_text(str(seconds))
def ref(key,name):
    solve(key,'ref','stock',name)
    p=here/'work'/key/(name+'.json')
    a=json.loads(p.read_bytes())
    for tag,cp in a['comparisons'].items():
        q=[b['audit'][tag] for b in a['batches']]
        print(key,tag,'peak',cp['peak'],'misses',sum(b[2] for b in q),sum(b[3] for b in q),cp['misses'],flush=True)
    subprocess.run([sys.executable,'-B','release.py',key,name],check=True)
def audit(key):
    for m in ('auto','compressed'):
        for a in ('stock','joint'):solve(key,m,a,m+a)
    ref(key,'ref')
def rate(case,j,mode):
    for i in range(2):
        arm=('stock','joint')[(j+i+CASES.index(case))%2]
        solve(case,mode,arm,'time'+mode+arm+str(j))
if __name__=='__main__':
    lane=int(sys.argv[1])
    os.sched_setaffinity(0,{lane})
    members=[[0,7,8,15],[1,6,9,14],[2,5,10,13],[3,4,11,12]][lane]
    for task in sys.argv[2:]:
        if task=='audit':
            for k in members:audit(CASES[k])
        elif task in ('auto','compressed'):
            for j in range(3):
                for k in members[j:]+members[:j]:rate(CASES[k],j,task)
        else:raise ValueError(task)
