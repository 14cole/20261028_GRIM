"""Bound current sweeps against previous dense LU with retained control fields on an identical snapshot."""
from pathlib import Path
import json,os,hashlib
import numpy as np
from validate import compare
from report import table
prior=Path(os.environ['PREV'])
base=json.loads((prior/'raw/air-main.json').read_bytes())
ref=np.load(prior/'raw/air-main.npy')
assert hashlib.sha256(ref.tobytes()).hexdigest()==base['digest']
data=[]
for p in sorted(Path('raw').glob('air-*.json')):
    d=json.loads(p.read_bytes())
    assert d['snapshot']==base['snapshot'] and d['f']==base['f']
    v=np.load(p.with_suffix('.npy'))
    for f in range(1,5):
        dense=json.loads((prior/f'tables/air-lu-{f}.json').read_bytes())
        assert dense['n']==next(j['n'] for j in d['finished'] if j['f']==f)
        e=np.array(dense['metrics']['main']['field'])
        r=np.array(compare(v[f-1],ref[f-1])['field'])
        bound=e+r*(1+e)
        for j,channel in enumerate(['VV','HH']):
            data.append(dict(tag=p.stem,ghz=f,channel=channel,control_digest=base['digest'],
                        current_vs_control=r[j],control_vs_lu=e[j],upper_bound=bound[j]))
table('air_bound',data)
print('max bound',max(v['upper_bound'] for v in data))
