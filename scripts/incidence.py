"""Compare actual 8 GHz draw outcomes with the local census. No solver patch."""
from pathlib import Path
from types import SimpleNamespace
import json,math,sys,numpy as np
from ghost_backend.compressed import hmatrix as hm
root=Path(sys.argv[1])
d=json.loads((root/'paired-census.json').read_text())
ev=d['events'][0]
obs=json.loads((root/'screen8.json').read_text())
# Tree bisection of this one mesh, on which there are exactly 128 leaves.
ranges=[(0,d['n'])]
for _ in range(7):
    ranges=[pair for a,b in ranges for pair in ((a,a+(b-a)//2),(a+(b-a)//2,b))]
starts,stops=np.array(ranges).T
tree=SimpleNamespace(left=np.full(128,-1),start=starts,stop=stops)
assert obs['samples']==128 and min(stops-starts)>0
bad={k:set(x['before']['positions']) for k,x in ev['audit']['channels'].items()}
assert bad['TE']<bad['TM']
leaf,=[(a,b) for a,b in ranges if a<=min(bad['TM']) and max(bad['TM'])<b]
assert ev['start']<=leaf[0] and ev['stop']>=leaf[1]
def run(seed):
    r=hm._validation_rows(tree,128,np.random.default_rng(seed))
    assert len(r)==len(ranges)
    return [bool(bad[p].intersection(r)) for p in ('TE','TM')]
match=0
for t in obs['tests']:
    measured=[t[p][2] for p in ('TE','TM')]
    assert run(t['seed'])==measured
    match+=1
prob={k:len(v)/float(leaf[1]-leaf[0])for k,v in bad.items()}
p=prob['TM']
audit=np.array([run(s) for s in range(4000)])
result=dict(leaf=list(map(int,leaf)),probability=prob,simulation=audit.mean(axis=0).tolist(),
            draw_comparisons=match,model_seeds=len(audit),
            chance_at_least_8_of_16=sum(math.comb(16,j)*p**j*(1-p)**(16-j) for j in range(8,17)),
            draws_for_95pct=math.ceil(math.log(.05)/math.log(1-p)))
print(result)
(root/'incidence.json').write_text(json.dumps(result,indent=1)+'\n')
