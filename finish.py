"""Allocate matched reruns and null checks to available cores on this research host."""
import subprocess as sp,os,sys,time
from pathlib import Path
src=Path(__file__).resolve().parent
os.chdir(src)
jobs=[('repeat2',[sys.executable,'-B','repeat.py','2']),
      ('repeat1',[sys.executable,'-B','repeat.py','1']),
      ('repeat0',[sys.executable,'-B','repeat.py','0']),
      ('darka',['bash','dark.sh','metal','magnet']),
      ('darkb',['bash','dark.sh','pair','coat'])]
allowed=set(range(4));active={};deadline=time.monotonic()+1800
while jobs or active:
    if time.monotonic()>deadline:raise TimeoutError('review queue')
    for i,p in list(active.items()):
        if p.poll() is not None:
            if p.returncode:print('failure',p.args,flush=True)
            del active[i]
    assigned={int(k):s for k,s,*_ in (line.split() for line in Path('logs/more').read_text().splitlines()) if k.isdigit()}
    for i in sorted(allowed):
        if i in active or not jobs or 'done '+str(i) not in Path('logs/follow'+str(i)).read_text():continue
        if i in assigned:
            if len(list((src/'work'/assigned[i]).glob('time*.wall')))!=6:continue
        elif len(assigned)<3:continue
        key,cmd=jobs.pop(0)
        with open('logs/'+key,'x') as f:
            print(i,key,time.asctime(time.gmtime()),flush=True)
            active[i]=sp.Popen(['taskset','-c',str(i),*cmd],stdout=f,stderr=sp.STDOUT)
    time.sleep(3)
