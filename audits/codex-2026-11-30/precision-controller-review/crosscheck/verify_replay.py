"""Read three independent public .grim exports and compare to both refined codes."""
import json
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent; refs=root.parent/'gap'/'witness'
with np.load(refs/'N12a/fields.npz') as n, np.load(refs/'G26/fields.npz') as g:
    rows=[]; first=None
    for policy in ['original','max80','all80']:
        md=json.loads((root/'witness'/f'{policy}.json').read_text());assert md['status']=='published'; assert md['strategy']['strategy']=='submitted_p2_p3'
        with np.load(root/'witness'/f'{policy}.grim') as z:
            angles=z['azimuths']; assert np.array_equal(angles,n['angles']) and np.array_equal(angles,g['angles']); arr=z['rcs_complex'][:,0,0,:2]
            if first is None:first=arr.copy()
            assert np.array_equal(arr,first);row={}
            for j,p in enumerate(['TE','TM']):
                e=np.max(np.abs(arr[:,j]-n[p]))/np.max(np.abs(n[p]));ee=np.max(np.abs(arr[:,j]-g[p]))/np.max(np.abs(g[p]));row[p]=[float(e),float(ee)]
            assert min(row['TE'])>1.27e-3 and max(row['TM'])<2.2e-5
            rows.append(dict(policy=policy,reference_errors_by_channel=row,panels=[d['panels'] for d in md['strategy']['steps']],wall_s=md['wall_s'],peak_mib=md['peak_mib']))
print(json.dumps(rows,indent=2))
