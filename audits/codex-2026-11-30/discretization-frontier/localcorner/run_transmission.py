from pathlib import Path
from time import perf_counter
import argparse,json,os,sys,subprocess

p=argparse.ArgumentParser()
p.add_argument('checkout',type=Path)
a=p.parse_args()
here=Path(__file__).resolve().parent
os.chdir(here)
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
runs=[
 ('rcip',3,0,8,14), ('rcip',3,5,8,14), ('full',3,5,8,14),
 ('rcip',3,9,8,14), ('full',3,9,8,14), ('rcip',3,13,8,14),
 ('rcip',4,15,10,17), ('rcip',5,15,12,18),
 ('ghost',22,0,0,0), ('ghost',40,0,0,0), ('ghost',64,0,0,0), ('stock',1,0,0,0),
 ('rcip',4,10,8,14,'transparent')
]
for m,s,d,q,n,*extra in runs:
    tag=f'die-{m}-s{s}-d{d}-q{q}-n{n}'
    if extra: tag+='-'+extra[0]
    stem=here/'results'/tag
    if stem.with_suffix('.time.json').exists():continue
    print(tag,flush=True)
    cmd=[sys.executable,'transmission.py',m,str(s),str(d),str(q),str(stem),'--near',str(n),'--checkout',str(a.checkout.resolve())]
    if extra: cmd+=['--transparent']
    t=perf_counter()
    r=subprocess.run(cmd,capture_output=True,text=True,env=env)
    stem.with_suffix('.time.json').write_text(json.dumps({'process_wall_s':perf_counter()-t,'returncode':r.returncode})+'\n')
    stem.with_suffix('.log').write_text(r.stdout+r.stderr)
