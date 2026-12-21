"""Three adjacent fresh-process pairs per panel member. Single fixed core per lane."""
from pathlib import Path
import json,sys,subprocess,os,time
from shapes import CASES
root=Path(__file__).resolve().parent
cpu=int(sys.argv[1]); lane=int(sys.argv[2])
cases=CASES[lane::2]
for rep in range(3):
    for j in range(len(cases)):
        key=cases[(j+3*rep)%len(cases)]
        labels=['stock','local']
        if (j+rep+lane)%2:labels.reverse()
        where=root/'data'/key
        for method in labels:
            name=f'time{rep}{method}'
            if (where/(name+'.json')).exists():raise ValueError(name)
            start=time.perf_counter()
            proc=subprocess.run(['taskset','-c',str(cpu),sys.executable,'-B','trial.py',key,method,'0',str(where),name],cwd=root,check=True,capture_output=True,text=True)
            finish=time.perf_counter()
            obs=json.loads((where/(name+'.json')).read_bytes())
            audited=json.loads((where/(method+'0.json')).read_bytes())
            for k in ('scene','fields','parts','backend','seeds','quality','rhs','correction'):
                assert obs[k]==audited[k],(key,k)
            print(key,rep,method,cpu,round(finish-start,5),round(obs['seconds'],5),obs['peak'],flush=True)
