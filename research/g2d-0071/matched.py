"""Optional 1 and 3 GHz checks. Provide the G2D-0068 archived local direct arrays or regenerate them."""
import sys
from pathlib import Path
import csv,json,hashlib
import numpy as np
from runner import one
records=[]
pinned={int(float(r['ghz'])):r['reference'] for r in csv.DictReader(open('frozen/results/vs_dense.csv')) if r['group']=='range' and r['case']=='airfoil'}
for i in (1,3):
    if len(sys.argv)==1:one('direct','airfoil',i,'stock',policy='dense',gb=7.)
    base=Path(sys.argv[1] if len(sys.argv)>1 else 'data')/'direct/airfoil'/str(i)
    z=np.load(base/'stock0.npy',allow_pickle=False)
    ref=json.loads((base/'stock0.json').read_bytes())
    assert ref['quality'] and ref['fields']==pinned[i]==hashlib.sha256(z.tobytes()).hexdigest()
    for arm in ['shared','guard']:
        path=Path('data/meshcheck/airfoil')/str(i)
        y=np.load(path/(arm+'0.npy'),allow_pickle=False)
        j=json.loads((path/(arm+'0.json')).read_bytes())
        assert j['quality'] and j['n']==ref['n'] and set(j['mesh'])==set(ref['mesh']) and j['scene']==ref['scene']
        assert j['fields']==hashlib.sha256(y.tobytes()).hexdigest()
        diff=abs(z-y)/abs(z).max(axis=0)
        wall=json.loads((path/(arm+'0.cost')).read_bytes())['wall']
        records.append(dict(ghz=i,arm=arm,n=j['n'],wall=wall,rss=j['peak'],backend=j['backend'],peak=diff.max(),misses=(diff>1e-10).sum(),
            vv=diff[:,0].max(),hh=diff[:,1].max(),fields=j['fields'],reference=ref['fields']))
with open('q/results/airfoil_spots.csv','w')as f:
    w=csv.DictWriter(f,list(records[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(records)
