"""Additional paired trials for all four Automatic cases in the replacement round."""
import sys,os,time,subprocess
from pathlib import Path
from statistics import median
from score import CASES,pairs,save,trial,metrics
def run(lane):
    assert lane in range(4)
    os.sched_setaffinity(0,{lane})
    key=CASES[lane]
    for j in (4,5):
        for i in range(2):
            arm=('base','radial')[(lane+i+j)%2]
            tag='timeauto'+str(j)+arm
            dest=Path('work/run')/key/(tag+'.wall')
            tick=time.perf_counter()
            subprocess.run([sys.executable,'-B','run.py',key,'auto',arm,tag],check=True)
            dest.write_text(str(time.perf_counter()-tick))
def summarize():
    old=pairs('auto')
    rows=[]
    for i,k in enumerate(CASES[:4]):
        for j in (4,5):
            row=dict(mode='auto',family=next(r['family'] for r in old if r['key']==k),key=k,rep=j,
                     include=1,first=('base','radial')[(i+j)%2])
            for arm in ('base','radial'):
                row.update({arm+'_'+m:v for m,v in trial(k,'auto',j,arm).items()})
            for m in metrics:
                row[m]=100*(row['radial_'+m]/row['base_'+m]-1.)
            rows.append(row)
        allrows=[x for x in old+rows if x['key']==k and x['include']]
        print(k,len(allrows),*[round(median(x[m] for x in allrows),3) for m in metrics])
    save('additional',rows)
if __name__=='__main__':
    if len(sys.argv)>1:run(int(sys.argv[1]))
    else:summarize()
