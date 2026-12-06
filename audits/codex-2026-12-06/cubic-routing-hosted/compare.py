"""Compare fresh stock and candidate jobs on the same VM, keeping the attempted backend order."""
import json
from pathlib import Path
import numpy as np
r=Path('results')
def read(tree, name):
    return json.loads((r/tree/name).read_text())
def attempts(case):
    return [dict(degree=s.get('polynomial_degree'), coarsening=s.get('coarsening'), panels=s.get('panels'), backend=s.get('backend'),
                 failed=s.get('failed_backends'), status=s.get('status'), override=s.get('backend_order_override'), dense_retry=s.get('dense_retry')) for s in case.get('full_steps',[])]
summary={}
for t in ('stock','candidate'):
    case=read(t,'case.json')
    summary[t]=dict(read(t,'summary.json'), attempts=attempts(case))
    summary[t]['memory_private_peak_GiB']=(read(t,'case.external.json').get('peak_private_bytes') or 0)/2**30 or None
s,c=summary['stock'],summary['candidate']
if s['outcome']==c['outcome']=='published':
    assert c['panel_count']==s['panel_count']
    with np.load(r/'stock/case.npz') as a, np.load(r/'candidate/case.npz') as b:
        assert all(a[k].shape==b[k].shape==(180,) for k in ('TE','TM'))
        summary['candidate_vs_stock']={k:dict(max_norm=float(np.max(np.abs(a[k]-b[k]))/np.max(np.abs(a[k]))),identical=bool(np.array_equal(a[k],b[k]))) for k in ('TE','TM')}
    summary['percent_time_saved']=100*(1-c['seconds']/s['seconds'])
(r/'comparison.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary))
