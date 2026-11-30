"""Recompute the fields and timing contrasts for the primitive-invariance control."""
import json
from pathlib import Path
from statistics import median
import numpy as np
root=Path(__file__).resolve().parent/'results'
def e(a,b):return float(np.max(abs(a-b))/np.max(abs(b)))
out={}
for p in sorted(root.glob('*-r1.json')):
    mode=p.stem.split('-')[0]
    ref='bendref' if mode.startswith('bend') else 'ref2'
    records=[json.loads(r.read_text()) for r in sorted(root.glob(mode+'-r*.json'))]
    with np.load(p.with_suffix('.npz')) as data,np.load(root/(ref+'-r1.npz')) as truth:
        out[mode]=dict(panels=records[0]['actual_panels'],unknowns=records[0]['unknowns'],wall=[d['wall'] for d in records],rss=[d['peak_mib'] for d in records],TE=e(data['TE'],truth['TE']),TM=e(data['TM'],truth['TM']))
out['pairs']={}
for a,b in [('one','eight'),('corners1','corners8'),('bendref','ref2')]:
    with np.load(root/(a+'-r1.npz')) as x,np.load(root/(b+'-r1.npz')) as y:
        out['pairs'][a+'/'+b]={p:e(x[p],y[p]) for p in ('TE','TM')}
print(json.dumps(out,indent=2))
