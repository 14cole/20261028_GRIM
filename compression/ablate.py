"""Separate calibration, allowance and their interaction on a previously audited mesh."""
from pathlib import Path
import csv, json, subprocess, os, sys
import numpy as np
from gates import outputs
import compare
driver=Path(__file__).resolve().parent
tree=Path(sys.argv[1]).resolve()
dest=Path(sys.argv[2]).resolve()
source=Path(sys.argv[3]).resolve()
os.chdir(source)
rd,ref=compare.read('mid-lu')
labels={'original':'mid-base'}
dest.mkdir()
os.chdir(dest)
rows=[]
for key,balance,allow in [('original','0','1'),('shift','2','1'),('quarter','0','.25'),('guard','2','.25')]:
    tag='factorial-'+key
    env=dict(os.environ,OFFSET_TEST='1',SLIM='0',BALANCE=balance,ALLOW=allow,TRACES='{}')
    if key in labels:
        os.chdir(source)
        m,v=compare.read(labels[key])
        os.chdir(dest)
    else:
        subprocess.run([sys.executable,str(driver/'run.py'),str(tree),'circle_400_2304','weighted',tag,'rhs=auto','variant=x2_1','nested_flux=1','fitseed=28'],env=env,check=True)
        m,v=compare.read(tag)
    assert rd['snapshot']==m['snapshot'] and m['gate']
    metrics,_=outputs(v,ref)
    rows.append(dict(factor=key,name=m['tag'],coverage=balance,allow=allow,vv=metrics['vv'],hh=metrics['hh'],HH_misses=int(np.sum(abs(v[:,1]-ref[:,1])>1e-10*max(abs(ref[:,1])))),queries=m['operators'][0]['geometry_coefficients'],rank=max(op['max_rank'] for op in m['operators']),rss=m['rss'],sha256=m['digest']))
    print(rows[-1],flush=True)
with open('factorial.csv','x',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
