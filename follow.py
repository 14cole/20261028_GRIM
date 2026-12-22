"""Use an idle lane only after that lane's paired campaign completes."""
from pathlib import Path
import time,os,sys,subprocess
from panel import CASES,here
members=[[0,7,8,15],[1,6,9,14],[2,5,10,13],[3,4,11,12]]
def run(cpu):
    # Delayed launch preserves each timed pair on the same CPU, without a fifth load.
    end=time.monotonic()+1200
    while not all(len(list((here/'work'/CASES[i]).glob('*.wall')))==12 for i in members[cpu]):
        if time.monotonic()>end:raise RuntimeError('check paired campaign')
        time.sleep(4)
    os.sched_setaffinity(0,{cpu})
    def work(label,args):
        print(label,time.asctime(time.gmtime()),flush=True)
        with (here/'logs'/label).open('x') as log:
            subprocess.run([sys.executable,'-B',*args.split()],stdout=log,stderr=subprocess.STDOUT,check=True)
    if cpu==0:
        work('transfer-2','extras.py transfer 2')
        work('transfer-3','extras.py transfer 3')
        work('control-3','extras.py control 3')
        work('bistatic','physical59.py bistatic')
    if cpu==3:
        work('transfer-0','extras.py transfer 0')
        work('transfer-1','extras.py transfer 1')
        work('control-0','extras.py control 0')
        work('control-1','extras.py control 1')
        work('series','physical59.py series')
    if cpu==2:
        work('control-2','extras.py control 2')
        work('suite-joint','regression.py joint')
    if cpu==1:
        work('suite-stock','regression.py stock')
    print('done',cpu,flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
