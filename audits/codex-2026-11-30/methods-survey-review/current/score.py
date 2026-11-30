from pathlib import Path
import numpy as np
import json
root=Path(__file__).resolve().parent
rows=[]
for path in sorted((root/'results').glob('*.json')):
    rec=json.loads(path.read_text())
    row={k:rec[k] for k in ('source','GHz','input_ppw','route','returned')}
    if rec['returned']:
        name=f"twin-0.3-{rec['GHz']:g}"
        with np.load(root.parent/'agreement/prior'/name/'fields.npz') as ref, np.load(path.with_suffix('.npz')) as f:
            row['field_error']={p:float(np.max(abs(f[p]-ref['R_'+p]))/np.max(abs(ref['R_'+p]))) for p in ('TE','TM')}
        if rec['source']=='current_src':
            with np.load(path.with_suffix('.npz')) as a,np.load(root/'results'/path.with_suffix('.npz').name.replace('current_src-','baseline-')) as b:
                row['baseline_max_difference']={p:float(np.max(abs(a[p]-b[p]))/np.max(abs(b[p]))) for p in ('TE','TM')}
    else:
        row['message']=rec['message']
    rows.append(row)
(root/'summary.json').write_text(json.dumps(rows,indent=2)+'\n')
for row in rows:
    if row['source']=='current_src':print(row['route'],row['GHz'],row['returned'],row.get('field_error',''),row.get('baseline_max_difference',''))
