"""Tabulate null and compatibility observations."""
from report74 import read,save,Path,peak,fields,detail,np
rows=[]
for name in ['metal','pair','magnet','coat']:
    a,b=[read(Path('data/deep')/('null-'+name+'-'+k+'-compressed.json')) for k in ['stock','rc']]
    assert a['reference']==b['reference']
    assert a['digest']==b['digest']
    rows.append(b)
save('null',rows)
print(sum(x['dark']for x in rows),'below -80 dB, peak normalized max',max(x['max_dark'] for x in rows))
for group in ('dense','controlled'):
    rows=[]
    for d in sorted(Path('data',group).glob('*/0')):
        if not (d/'stock0.json').exists():continue
        a=read(d/'stock0.json')
        base=fields(d/'stock0.npy',a)
        for p in sorted(d.glob('*.cost')):
            met=read(p)
            doc=read(p.with_suffix('.json'))
            assert doc['quality'] and doc['scene']==a['scene'] and doc['mesh']==a['mesh']
            x=fields(p.with_suffix('.npy'),doc)
            rows.append(dict(case=d.parent.name,arm=doc['arm'],rep=int(p.stem[-1]),vs_RC1=peak(x,base),
                             **met,operators=doc['stages'].get('operators',0),**detail(doc)))
    save(group,rows)
    if rows:
        print(len(rows),group,'runs',max(r['vs_RC1']for r in rows))
        assert max(r['vs_RC1']for r in rows)<=1e-10
from pathlib import Path
import json,csv,numpy as np
with open('q/results/threads.csv','w',newline='') as f:
 w=csv.writer(f,lineterminator='\n')
 w.writerow(['case','arm','peak_difference_4v1'])
 for d in sorted(Path('data/threads').glob('*')):
    for arm in ['rc','main']:
        x,y=[np.load(Path('data',g,d.name,arm+'.npy'),allow_pickle=False) for g in ['audit','threads']]
        w.writerow([d.name,'rc' if arm=='rc' else 'stock',float(np.max(abs(x-y)/abs(x).max(axis=0)))])
