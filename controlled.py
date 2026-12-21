"""Counterbalance the fresh-process time measurements for re-interpolation."""
import json,sys,subprocess,time
from pathlib import Path
base=Path(__file__).resolve().parent
lane=int(sys.argv[1]);cpu=int(sys.argv[2])
pairs=[['fin','magnet','insert35'],['backed','loose','contrast40']][lane]
for rep in (0,1):
    for i,key in enumerate(pairs):
        for label in (['energy','stock'] if (lane+i+rep)%2 else ['stock','energy']):
            folder=(base/'enhanced') if label=='energy' else base
            src=folder/'data'/key
            dest=folder/'local'/'controlled'/key
            dest.mkdir(exist_ok=True,parents=True)
            name=f'timeC{rep}{label}'
            start=time.perf_counter()
            subprocess.run(['taskset','-c',str(cpu),sys.executable,'-B','trial.py',key,label,'0',str(dest),name],cwd=folder,
                           stdout=subprocess.DEVNULL,check=True)
            finish=time.perf_counter()
            obs=json.loads((dest/(name+'.json')).read_bytes())
            audited=json.loads((src/(label+'0.json')).read_bytes())
            for k in ('scene','fields','parts','backend','seeds','quality','rhs','correction'):
                assert obs[k]==audited[k],(key,k)
            print(key,rep,label,cpu,round(finish-start,5),round(obs['seconds'],5),obs['peak'],flush=True)
