"""Start on the next vacant CPU of the same four-lane host."""
from pathlib import Path
import os,subprocess,sys,time
here=Path(__file__).resolve().parent
os.chdir(here)
pending=['sails','pebbles','talon']
available=[0,1,2,3]
dispatch=[]
deadline=time.monotonic()+1500
while pending:
    if time.monotonic()>deadline:raise TimeoutError('check preceding trials')
    for i in list(available):
        if not pending:break
        path=here/'logs'/('follow'+str(i))
        if not path.exists() or 'done '+str(i) not in path.read_text():continue
        available.remove(i)
        name=pending.pop()
        with open('logs/'+name,'x') as fp:
            print(i,name,time.asctime(time.gmtime()),flush=True)
            dispatch.append(subprocess.Popen(['taskset','-c',str(i),sys.executable,'-B','scale.py',name],
                                  stdout=fp,stderr=subprocess.STDOUT))
    if pending:time.sleep(3)
assert [a.wait() for a in dispatch]==[0,0,0]
