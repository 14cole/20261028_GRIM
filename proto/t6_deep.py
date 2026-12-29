import t6_compare as t
from pathlib import Path
import numpy as np,json
baseline=json.loads(Path('out/t6_comparison.json').read_text())
for test in baseline:
    row=t.D['samples'][test['sample']]
    repeat=t.compare(row,test['rule'])
    assert np.max(abs(np.array(test['db'])-repeat['db']))<1e-9
print('baseline repeated',len(baseline))
for depth,db in json.loads(Path('cases/t6_deep.json').read_text()).items():
    t.d=float(depth)
    for rule in t.c.MIX_RULES:
        candidates=[]
        nmiss=0
        for i in range(12):
            group=[t.compare(dict(t.D['samples'][q],db=db[q]),rule) for q in (i,12+i,24+i)]
            err=np.array([a['err'] for a in group])
            nmiss+=int(np.count_nonzero(abs(err[2])>3))
            if any(a['warning'] for a in group):continue
            j=np.argmax(np.min(abs(err),axis=0))
            candidates.append((np.min(abs(err[:,j])),i,t.f[j],err[:,j].round(2),group[-1]['db'][j],db[24+i][j]))
        print(depth,rule,nmiss,max(candidates,key=lambda a:a[0]) if candidates else None)
