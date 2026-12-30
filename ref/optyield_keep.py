"""A saved verification belongs to designs, never to a changed shortlist position."""
from pathlib import Path
import json
j=next(q for q in json.load(open('cases/optyield.json'))['plans'] if q['name']=='tm')
q=next(q for q in json.load(open('cases/optyield_trials.json')) if q['plan']=='tm' and q['n']==64 and q['seed']==81107)
order=sorted(range(len(q['fail'])),key=lambda i:q['fail'][i])
points=[(j['rows'][i]['r'],j['rows'][i]['t']) for i in order]
out=dict(study='tm',n=64,seed=81107,before=points[:3],after=points[:1],expected='Verify results should clear, selection should be refused, or the requested design should be selected exactly. A different selection must not be indicated as successful.')
Path('cases/optyield_keep.json').write_text(json.dumps(out,indent=1))
print(out)
