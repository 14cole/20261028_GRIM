"""Read fields from disk and compare phase-preserving relative peak errors and panel-count changes."""
import json
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent/'results'
def rel(a,b):
    return float(np.max(abs(a-b))/np.max(abs(b)))
summary={}
store={}
for p in sorted(root.glob('*.npz')):
    with np.load(p) as v:
        data={k:v[k] for k in v}
    assert np.array_equal(data['angles'],np.arange(0,360,2))
    scores={pol:rel(data[pol],data[pol+'_ref']) for pol in ['TE','TM']}
    rec=json.loads(p.with_suffix('.json').read_text())
    assert all(abs(scores[k]-rec['metrics'][k]['peak_relative_error'])<2e-15 for k in scores)
    summary[p.stem]=scores;store[p.stem]=data
pairs={}
for low,high in [('u-n256-g2-k0.0','u-n512-g2-k0.0'),('square-n768-g2-k0.0','square-n1280-g2-k0.0')]:
    if high in store and low in store:
        pairs[low+' -> '+high]={p:rel(store[low][p],store[high][p]) for p in ['TE','TM']}
(root/'scores.json').write_text(json.dumps(dict(scores=summary,changes=pairs),indent=2)+'\n')
print(json.dumps(dict(scores=summary,changes=pairs),indent=1))
