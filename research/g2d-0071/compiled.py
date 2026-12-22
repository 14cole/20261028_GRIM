"""Compare integrated and research kernels. Repeat two controls with a missing binary."""
import csv,subprocess,sys,json,shutil
from pathlib import Path
from statistics import median
from run_audit import panel
import numpy as np
missing=Path('absent')
if not missing.exists():
    shutil.copytree('built',missing,ignore=shutil.ignore_patterns('libmoments.so','libpanels.so'))
assert all(not list(missing.rglob(name)) for name in ('libmoments.so','libpanels.so'))
rows=[]
for root,arm,keys in [('built','native',panel),('absent','stock',['prism','bridge'])]:
    for k in keys:
        d=Path('data/installed')/k
        d.mkdir(parents=True,exist_ok=True)
        if not (d/(root+'.json')).exists():
            cmd=[sys.executable,'challenge/run.py',root,k,'stock','0',str(d),root,'1','compressed']
            subprocess.run(cmd,check=True)
        j=json.loads((d/(root+'.json')).read_bytes())
        comp=Path('data/compressed')/k/'0'
        x=np.load(d/(root+'.npy'))
        ref=np.load(comp/(arm+'0.npy'))
        assert np.array_equal(x,ref) and j['quality']
        for i in range(4):
            (d/(root+'-x'+str(i)+'.npy')).unlink(missing_ok=True)
        rows.append(dict(root=root,arm=arm,case=k,digest=j['fields'],backend=j['backend'],n=j['n'],identical=True))
        print(k,root,flush=True)
with open('q/results/installed.csv','w') as f:
    out=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
    out.writeheader()
    out.writerows(rows)
