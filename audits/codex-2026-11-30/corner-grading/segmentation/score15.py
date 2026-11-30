from pathlib import Path
import json
import numpy as np
root=Path(__file__).resolve().parent/'high'
out={}
with np.load(next((root/'ref144').glob('*.npz'))) as ref:
    for p in sorted(root.glob('*/*.json')):
        with np.load(p.with_suffix('.npz')) as x:
            r=json.loads(p.read_text())
            out[p.parent.name]={'panels':r['actual_panels'],'unknowns':r['unknowns'],'seconds':r['wall'],'peak_mib':r['peak_mib'],'errors':{pol:float(np.max(abs(x[pol]-ref[pol]))/np.max(abs(ref[pol]))) for pol in ('TE','TM')}}
print(json.dumps(out,indent=2))
