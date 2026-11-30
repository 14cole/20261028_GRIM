"""Complete research pair, including two Python launches and a complex-field comparison."""
import argparse,json,os,subprocess,sys,time
from pathlib import Path
import numpy as np
base=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--case',choices=['root','notch','gap']);p.add_argument('--out',type=Path,default=base/'paired');args=p.parse_args()
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
profiles=dict(root=[('job.py',['square-core',str(m),'2','--laplace'],'--results') for m in (96,160)],
              notch=[('withheld.py',['notch','cfie',str(m),'--laplace'],'--out') for m in (24,40)],
              gap=[('withheld.py',['gap','cfie',str(m),'--laplace','--cross',str(q)],'--out') for m,q in [(24,96),(40,56)]])
entries=[]
for i in ((1,) if args.case else (1,2,3)):
    for row in ([args.case] if args.case else (['root','notch','gap'] if i==1 else (['notch','root'] if i==2 else ['root','notch']))):
        target=args.out/f'{row}-{i}';target.mkdir(parents=True,exist_ok=True)
        start=time.monotonic()
        fields=[];peaks=[]
        for step,(script,arguments,flag) in enumerate(profiles[row]):
            stage=target/str(step);stage.mkdir(exist_ok=True)
            with (stage/'console.log').open('w') as f:
                subprocess.run([sys.executable,script,*arguments,flag,str(stage)],cwd=base,stdout=f,stderr=subprocess.STDOUT,env=env,check=True)
            stats=json.loads(next(stage.glob('*.json')).read_text())
            peaks.append(stats.get('peak_mib',stats.get('peak_process_mib')))
            with np.load(next(stage.glob('*.npz'))) as z:fields.append(np.stack([z[k] for k in ('TE','TM')]))
        change=np.max(abs(fields[0]-fields[1]),axis=1)/np.max(abs(fields[1]),axis=1)
        result=dict(case=row,run=i,peak_worker_mib=max(peaks),sequential_worker_wall_s=time.monotonic()-start,
                    two_grid_change=dict(zip(('TE','TM'),change.tolist())),both_changes_within_1e3=bool(max(change)<=1e-3))
        entries.append(result);print(result,flush=True)
(args.out/'summary.json').write_text(json.dumps(entries,indent=2)+'\n')
