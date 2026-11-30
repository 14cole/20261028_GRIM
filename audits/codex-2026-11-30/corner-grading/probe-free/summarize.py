"""Compute reference and refinement comparisons directly from archived arrays."""
import argparse,json
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--results',type=Path,default=here/'results');a=p.parse_args()
def diff(u,v): return float(np.max(abs(u-v))/np.max(abs(v)))
tab=[]
for f in sorted(a.results.glob('*.json')):
    row=json.loads(f.read_text())
    shape,material,mode,ratio,n,q=f.stem.split('_')
    ref=here/'reference'/f'{shape}_{material}_{mode}_{ratio}.npz'
    prev=a.results/f'{shape}_{material}_{mode}_{ratio}_n{int(n[1:])//2}_{q}.npz'
    with np.load(f.with_suffix('.npz')) as z,np.load(ref) as r:
        assert np.array_equal(z['angles_deg'],r['angles_deg'])
        row['error']={p:diff(z[p],r[p]) for p in ('TE','TM')}
        if prev.exists():
            with np.load(prev) as initial: row['last_change']={p:diff(initial[p],z[p]) for p in ('TE','TM')}
    tab.append(row)
print(json.dumps(tab,indent=2,allow_nan=False))
