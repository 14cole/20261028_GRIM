"""Independently verify every completed cross-platform comparison on the pinned code."""
import json, sys
from pathlib import Path
import numpy as np
root=Path(sys.argv[1])
output=Path(sys.argv[2])
records=[]
for path in sorted(root.rglob('comparison.json')):
    case=path.parent.name.split('-')[-1]
    if case not in ('funded','tight','certified'):
        continue
    pair=json.loads(path.read_text())
    raw={tag:json.loads((path.parent/tag/'record.json').read_text()) for tag in ('stock','candidate')}
    assert raw['candidate']['commit']=='941574740877c50c6314144db2352accbba6fc2c'
    assert raw['stock']['commit']=='b541b71c123facdc9b9462f5c527c8d6d955cf3b'
    lhs,rhs=(pair[k] for k in ('stock','candidate'))
    for run in (lhs,rhs):
        assert run['width']==2 and run['pass_quality'] and run['published_by_worker']==[True]*3
        assert not run['memory_deferrals'] and not run['scratch_deferrals']
    assert lhs['panels']==rhs['panels'] and lhs['certified']==rhs['certified']
    if case=='certified':
        assert all(rhs['certified'])
    if case=='tight':
        assert lhs['worker_gib']==rhs['worker_gib'] and lhs['operators']==rhs['operators']
    else:
        assert all(new < old for old,new in zip(lhs['operators'],rhs['operators']))
    errors=[]
    with np.load(path.parent/'stock'/'fields.npz') as a, np.load(path.parent/'candidate'/'fields.npz') as b:
        assert len(a.files)==6 and set(a)==set(b)
        for k in a.files:
            assert a[k].shape==b[k].shape==(180,)
            err=float(np.max(abs(a[k]-b[k]))/np.max(abs(a[k])))
            assert err < 1e-8 and (case!='tight' or np.array_equal(a[k],b[k]))
            errors.append(err)
    records.append(dict(run=path.parent.parent.name,job=path.parent.name,seconds=[lhs['seconds'],rhs['seconds']],
                        first=[lhs['first_field'],rhs['first_field']],rss_gib=[lhs['peak_tree_rss_gib'],rhs['peak_tree_rss_gib']],
                        calls=[lhs['operators'],rhs['operators']],max_error=max(errors)))
output.write_text(json.dumps(records,indent=2)+'\n')
for r in records:print(r['run'],r['job'],*(round(t,2) for t in r['seconds']),*(round(t,3) for t in r['rss_gib']), r['max_error'])
