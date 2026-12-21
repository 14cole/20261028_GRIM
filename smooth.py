"""Validate the skew geometry against two independent source grids."""
from pathlib import Path
import json,numpy as np
import trial
target=Path('work/check/skew750')
data={}
grids=[]
for i in range(2):
    loc=Path('local')/('source'+str(i))
    s=json.loads((loc/'stats.json').read_bytes())
    y=np.load(loc/'fields.npy',allow_pickle=False)
    assert trial.hashlib.sha256(y.tobytes()).hexdigest()==s['fields']
    grids.append(y)
    data['set'+str(i)]={k:s[k] for k in ('settings','checks','fields')}
data['change']=trial.compare(grids[0],grids[1])
for name in ('referencebase','autobase','autoradial','stock0','compressedradial'):
    data[name]=trial.compare(np.load(target/(name+'.npy'),allow_pickle=False),grids[-1])
print([data[k]['peak'] for k in list(data)[2:]])
Path('results/smooth.json').write_text(json.dumps(data,indent=2)+'\n')
