"""Archive compact observations. Recheck the full-field hashes before discarding raw vectors."""
from pathlib import Path
import hashlib,json,sys
import numpy as np
import run
from run import trial
d=Path(__file__).resolve().parent
out=d/'results'
def keep(name,data):
    (out/name).write_text(json.dumps(data,allow_nan=False,separators=(',',':'))+'\n')
records=[]
for path in sorted((d/'work').glob('*/*.json')):
    r=json.loads(path.read_bytes())
    if r.get('tag')!=path.stem:continue
    assert r['key']==path.parent.name
    if not r['tag'].startswith('time'):
        x=np.load(path.with_suffix('.npy'),allow_pickle=False)
        assert list(x.shape)==[361,2] and np.isfinite(x).all() and r['fields']==trial.sha(x)
        for tag,cmp in r.get('comparisons',{}).items():
            y=np.load(path.with_name(tag+'.npy'),allow_pickle=False)
            assert trial.compare(y,x)==cmp
    records.append(r)
keep('runs.json',records)
