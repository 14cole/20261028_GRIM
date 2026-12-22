import csv,json,sys,hashlib
from pathlib import Path
import numpy as np
from sweep import cases
out=[]
group='repeat' if 'repeat' in sys.argv else 'sweep'
for k in cases:
    for i in range(3):
        for a in ['stock','rc']:
            path=Path('data',group,k,a+str(i))
            if not path.with_suffix('.cost').exists() and 'partial' in sys.argv:continue
            doc=json.loads(path.with_suffix('.json').read_bytes())
            y=np.load(path.with_suffix('.npy'),allow_pickle=False)
            assert doc['fields']==hashlib.sha256(y.tobytes()).hexdigest()
            assert y.shape==(3,361,2) and np.isfinite(y).all()
            for f in [1,2,3]:
                folder=Path('data/wide',f'test_{k}_{f}')
                if not (folder/'ref.json').exists() and 'partial' in sys.argv:continue
                meta=json.loads((folder/'ref.json').read_bytes())
                ref=np.load(folder/'ref.npy',allow_pickle=False)
                assert meta['mesh'] in doc['meshes'] and meta['fields']==hashlib.sha256(ref.tobytes()).hexdigest()
                err=abs(y[f-1]-ref)/abs(ref).max(axis=0)
                doc[f'err{f}']=err.max()
                doc[f'miss{f}']=int((err>1e-10).sum())
            doc['meshes']=' '.join(dict.fromkeys(doc['meshes']))
            doc.update(repeat=i,**json.loads(path.with_suffix('.cost').read_bytes()))
            out.append(doc)
if 'partial' not in sys.argv:
    with open('q/results/'+group+'s.csv','w') as h:
        w=csv.DictWriter(h,fieldnames=out[0].keys(),lineterminator='\n')
        w.writeheader()
        w.writerows(out)
for k in cases:
    for a in ['stock','rc']:
        rows=[d for d in out if d['case']==k and d['arm']==a]
        if not rows:continue
        print(k,a,len(rows),np.median([d['wall'] for d in rows]),np.median([d['peak'] for d in rows]),
              max((d.get('err'+str(f),0)for d in rows for f in range(1,4))),len(set(d['fields']for d in rows)))
