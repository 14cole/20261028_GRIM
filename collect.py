"""Reduce the research runs locally. Recheck field digests, dense comparisons and branch identity."""
import json,sys,hashlib
from pathlib import Path
from trial57 import trial,np,D
out=D/'results'

def load(path):return json.loads(path.read_bytes())
def fields(p):
    x=np.load(p.with_suffix('.npy'),allow_pickle=False)
    assert np.isfinite(x).all() and trial.sha(x)==load(p)['fields']
    return x
rows=[]
for p in sorted((D/'work').glob('*/*.json')):
    x=load(p)
    assert x['tag']==p.stem and x['key']==p.parent.name
    if not p.stem.startswith('time'):
        f=fields(p)
        for k,cp in x.get('comparisons',{}).items():
            assert trial.compare(fields(p.with_name(k+'.json')),f)==cp
    rows.append(x)
(out/'runs.json').write_text(json.dumps(rows,separators=(',',':'),allow_nan=False)+'\n')
kit=[]
for p in sorted((D.parent/'auditKit'/'workers1').glob('*/*.json')):
    x=load(p)
    if not p.stem.startswith('time'):fields(p)
    kit.append(x)
(out/'portable.json').write_text(json.dumps(kit,separators=(',',':'),allow_nan=False)+'\n')
earlier=[r for r in load(D.parent/'exp'/'results'/'runs.json') if r['key']=='skew3750' and r['tag'] in ('cached','base')]
assert len(earlier)==2
(out/'previous.json').write_text(json.dumps(dict(runs=earlier,**{c:load(D.parent/'exp'/'results'/('full-skew3750-'+c+'.json')) for c in ('TE','TM')}),separators=(',',':'),allow_nan=False)+'\n')
print(len(rows),'H and dense runs,',len(kit),'portable')
