"""Whole-solve comparison of the selective prefit and stock weighting, two orders."""
from pathlib import Path
import subprocess,sys,time,json
cpu=int(sys.argv[1])
base=Path(__file__).resolve().parent
cases=['shift','insert35','contrast100','contrast40','skew750','backed35'][cpu::3]
for rep in range(2):
    for i,key in enumerate(cases):
        source=base/'data'/key
        dest=base/'local'/'fitbench'/key
        dest.mkdir(exist_ok=True,parents=True)
        for label in (['select','weighted'] if (i+rep+cpu)%2 else ['weighted','select']):
            name=f'timeW{rep}{label}'
            script=['prefit.py',key] if label=='select' else ['trial.py',key,label]
            start=time.perf_counter()
            subprocess.run(['taskset','-c',str(cpu),sys.executable,'-B',*script,'0',str(dest),name],cwd=base,
                           stdout=subprocess.DEVNULL,check=True)
            finish=time.perf_counter()
            z=json.loads((dest/(name+'.json')).read_bytes())
            ref=json.loads((source/(label+'0.json')).read_bytes())
            for k in ('fields','scene','seeds','quality','rhs','parts','correction'):assert z[k]==ref[k],(key,k)
            print(key,rep,label,cpu,round(finish-start,5),round(z['seconds'],5),z['peak'],flush=True)
