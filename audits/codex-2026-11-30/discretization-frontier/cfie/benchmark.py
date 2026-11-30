"""Measure fresh processes including startup, geometry, assembly, both channels, and export."""
import argparse,json,os,sys,subprocess,time
from pathlib import Path

here=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__);p.add_argument('repo',type=Path);p.add_argument('--out',type=Path,default=here/'timed');args=p.parse_args()
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
records=[]
for repeat in (1,2,3):
    pairs=[
        ('root_cfie',['job.py','square-core','160','2','--laplace'],'--results'),
        ('root_stock',['ship.py',str(args.repo),'square-core'],'--out'),
        ('notch_cfie',['withheld.py','notch','cfie','40','--laplace'],'--out'),
        ('notch_stock',['withheld.py','notch','standard','0','--repo',str(args.repo)],'--out'),
    ]
    if repeat%2==0:pairs.reverse()
    for name,cmd,flag in pairs:
        out=args.out/f'r{repeat}-{name}';out.mkdir(exist_ok=True,parents=True)
        start=time.monotonic()
        with (out/'console.log').open('w') as stream:
            rc=subprocess.run([sys.executable,*cmd,flag,str(out)],cwd=here,stdout=stream,stderr=subprocess.STDOUT,env=env).returncode
        elapsed=time.monotonic()-start
        if rc!=0:raise RuntimeError(out)
        result=json.loads(next(out.glob('*.json')).read_text())
        records.append(dict(repeat=repeat,name=name,process_start_to_exit_s=elapsed,peak_mib=result.get('peak_mib',result.get('peak_process_mib')),measurement_file=next(out.glob('*.json')).name))
        print(name,repeat,round(elapsed,3),flush=True)
(args.out/'summary.json').write_text(json.dumps(records,indent=2)+'\n')
