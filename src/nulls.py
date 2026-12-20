"""Compare to the original pinned monostatic null study, using all exact directions."""
import os,sys,json
from pathlib import Path
from mono import mono
from score import scores
import numpy as np
case=sys.argv[1]
path=Path(os.environ['NULLS'])/'mono'
def load(tag):return np.load(path/f'{case}-{tag}.npz',allow_pickle=False)
rec=json.loads((path/f'{case}-s.json').read_text())
d=load('lu')
angles=d['angles']
fields,r=mono(case,rec['n'],rec['ghz'],angles,'standard','auto',1)
assert r['digest']==rec['digest'] and r['gate'] and fields.tobytes()==load('s')['fields'].tobytes()
r['checks']=scores(fields[None],d['fields'][None])
print(case,r['checks'])
with open('mono/null-'+case+'.json','x') as f:json.dump(r,f)
