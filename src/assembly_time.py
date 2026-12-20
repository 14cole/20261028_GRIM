"""Run isolated assembly controls, one fresh interpreter at a time."""
import os,sys,json,tempfile,subprocess,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
roots=dict(zip(('main','numpy','native'),sys.argv[1:],strict=True))
cases=[('metal',2.15,'automatic'),('pair',1.45,'compressed'),('magnet',1.56,'automatic')]
for rep,order in enumerate(['main numpy native','native main numpy','numpy native main'],1):
    for case,f,method in cases:
        for arm in order.split():
            ofile=Path('bench')/f'time-{case}-{rep}-{arm}.json'
            with tempfile.TemporaryDirectory() as d:
                out=Path(d)/'result.json'
                subprocess.run([sys.executable,'-IB',str(here/'worker.py'),roots[arm],case,str(f),method,'1',str(out)],check=True)
                r=json.loads(out.read_bytes())
            r.pop('values')
            r.update(arm=arm,rep=rep)
            with ofile.open('x') as stream:json.dump(r,stream)
            print(case,rep,arm,round(r['seconds'],3),r['backend'],r['field_sha'][:12],r['gate'],flush=True)
