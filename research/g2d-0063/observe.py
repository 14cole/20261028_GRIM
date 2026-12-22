"""Final physics & workspace checks on completed audit files."""
import json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,'base')
import series as theory
out=Path(sys.argv[1])
theory.eps[2]=400.
theory.k=2*np.pi*1e9/299792458.*np.sqrt(theory.eps)
exact=theory.series(28)
assert abs(exact-theory.series(36)).max()<1e-13
rows=[]
for n in (192,384,768,1024):
    d=Path('refine400')/('cyl'+str(n)) if n!=768 else Path('audits/extreme')
    r=json.loads((d/'ref.json').read_bytes())
    v=r['comparisons']['new']
    b=r['batches']
    new=np.load(d/'new.npy',allow_pickle=False)
    ref=np.load(d/'ref.npy',allow_pickle=False)
    rows.append(dict(panels_per_interface=n,n=r['n'],condition=r['condition'],
        candidate_vs_series=np.max(abs(new/exact-1),axis=0).tolist(),
        dense_vs_series=np.max(abs(ref/exact-1),axis=0).tolist(),
        candidate_vs_dense=v,physical=max(z['audit']['new'][0] for z in b),eq=max(z['audit']['new'][1] for z in b),
        physical_misses=sum(z['audit']['new'][2] for z in b),eq_misses=sum(z['audit']['new'][3] for z in b)))
(out/'contrast400.json').write_text(json.dumps(rows,allow_nan=False,indent=2)+'\n')
