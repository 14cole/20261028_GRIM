"""Reuse independent air-spacer scores to test constrained minimization."""
import json
from pathlib import Path
requests=json.load(open('cases/optrequests.json'))
mean=next(x for x in requests if x['name']=='mean')
peak=next(x for x in requests if x['name']=='peak')
assert all(mean[k]==peak[k] for k in mean if k not in ('name','objective'))
ref=json.load(open('cases/optexpect.json'))
worst={tuple(row['x']): row['score_dB'] for row in ref['peak']}
plans=[];expected={}
for i,(limit,target) in enumerate([(-5,-10),(-6,-10),(-6.5,-10),(-7,-10),(-10,-10),(-6,-16)]):
    name='constrained-'+str(i)
    plans.append(dict(mean,name=name,peak_limit_db=limit,target_db=target))
    valid=[r for r in ref['mean'] if worst[tuple(r['x'])]<=limit]
    expected[name]=dict(eligible=len(valid),top=[v['x'] for v in valid[:mean['keep']]],
                        qualifying=[v['x'] for v in valid if v['score_dB']<=target])
    print(name,expected[name])
Path('cases/optlimits.json').write_text(json.dumps(plans,indent=2)+'\n')
Path('cases/optlimits_expected.json').write_text(json.dumps(expected,indent=2)+'\n')
