"""Compare two concrete decisions on the same physical geometries, angle sets and input densities."""
from pathlib import Path
import json
import numpy as np
from analyze import build,compare

root=Path(__file__).resolve().parent
rows=build(); results={}
for path in sorted((root/'results').glob('*-globalP2-six-w*')):
    if not (path/'record.json').exists(): continue
    name=path.name.replace('-globalP2',''); base=rows[name]; p2=rows[path.name]
    a=base['history'][-1]; b=p2['history'][-1]
    assert a['panels']==b['panels'] and a['p']==[1,1] and b['p']==[2,2]
    with np.load(root/'results'/name/'fields.npz') as src,np.load(path/'fields.npz') as second:
        p2f={p:second['0_fine_'+p] for p in ('TE','TM')}
        confirmation=compare(src,p2f)
    target=json.loads((path/'record.json').read_text())['policy']['complex_max_limit']
    results[name]=dict(target=target,P1_reported=base['reported_drift'],P1_estimated=base['reported_estimate'],estimated_error_screen_pass=base['reported_estimate']<=target,
                       P1_P2_change=confirmation,P1_confirmation_pass=max(confirmation.values())<=target,P2_pair_pass=p2['accepted'],P2_pair_change=b['change'],
                       P2_field_errors=b['field_errors'],P1_elapsed=base['time'],P2_elapsed=p2['time'],P1_peak_mib=base['rss_mib'],P2_peak_mib=p2['rss_mib'])
print(json.dumps(results,indent=2))
